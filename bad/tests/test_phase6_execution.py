from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.core.exceptions import AppException
from app.domains.auth.repository import AuthRepository
from app.domains.execution.service import ExecutionEngine


async def _register_and_login(
    client: AsyncClient,
    *,
    role_name: str | None = None,
) -> tuple[UUID, dict[str, str]]:
    email = f"exec-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Exec Test User"},
    )
    assert reg.status_code == 201
    user_id = UUID(reg.json()["user_id"])

    if role_name:
        async with AsyncSessionLocal() as session:
            repo = AuthRepository(session)
            role = await repo.get_or_create_role(role_name)
            await repo.assign_role(user_id, role.id)
            await session.commit()

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    return user_id, {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_execution_signal_to_reconciliation_and_isolation(
    client: AsyncClient,
) -> None:
    _, admin_headers = await _register_and_login(client, role_name="admin")
    cust_id, cust_headers = await _register_and_login(client)
    _, other_cust_headers = await _register_and_login(client)

    # Ensure global risk limit is configured
    limit_res = await client.post(
        "/api/v1/admin/risk/limits",
        headers=admin_headers,
        json={
            "scope_type": "global",
            "max_capital_allocation": "200000.00",
            "max_order_quantity": 50,
            "max_open_positions": 5,
            "max_daily_loss": "10000.00",
            "max_drawdown_pct": "15.0",
        },
    )
    assert limit_res.status_code == 201

    algo_res = await client.post(
        "/api/v1/algorithms/",
        headers=admin_headers,
        json={
            "code": f"EXC-{uuid4().hex[:6].upper()}",
            "name": "Execution Test Algo",
            "description": "Execution engine integration test strategy.",
            "instrument_category": "equity",
            "exchange": "NSE",
            "trading_style": "intraday",
            "risk_classification": "medium",
            "capital_requirement": "50000.00",
            "supported_timeframe": "5m",
        },
    )
    assert algo_res.status_code == 201
    ver_res = await client.post(
        f"/api/v1/algorithms/{algo_res.json()['id']}/versions",
        headers=admin_headers,
        json={
            "version": "1.0.0",
            "entry_conditions": "Breakout",
            "exit_conditions": "Target or SL",
            "stop_loss_rules": "1% SL",
            "target_rules": "2% TP",
            "position_sizing_rules": "10 shares",
            "strategy_module_ref": "app.strategies.exec_test:ExecTest",
        },
    )
    assert ver_res.status_code == 201
    ver_id = UUID(ver_res.json()["id"])

    inst_res = await client.post(
        "/api/v1/market-data/instruments",
        headers=admin_headers,
        json={
            "exchange": "NSE",
            "security_id": f"EXC-{uuid4().hex[:6].upper()}",
            "symbol": "INFY",
            "instrument_type": "equity",
        },
    )
    assert inst_res.status_code == 201
    inst_id = UUID(inst_res.json()["id"])

    buy_idem = f"buy-{uuid4().hex}"
    sell_idem = f"sell-{uuid4().hex}"
    rej_idem = f"rej-{uuid4().hex}"

    async with AsyncSessionLocal() as session:
        engine = ExecutionEngine(session)

        # 1. Live execution without authorization is blocked
        with pytest.raises(AppException) as exc_info:
            await engine.process_signal_for_subscriber(
                user_id=cust_id,
                algorithm_version_id=ver_id,
                instrument_id=inst_id,
                side="BUY",
                quantity=10,
                reference_price=Decimal("1500.00"),
                idempotency_key=f"live-{uuid4().hex}",
                execution_mode="live",
                is_live_authorized=False,
            )
        assert exc_info.value.code == "LIVE_EXECUTION_UNAUTHORIZED"

        # 2. Paper BUY signal passes risk and submits
        buy_order = await engine.process_signal_for_subscriber(
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=10,
            reference_price=Decimal("1500.00"),
            idempotency_key=buy_idem,
            execution_mode="paper",
        )
        assert buy_order.status == "submitted"

        # 3. Idempotent replay returns the exact same order
        replay_order = await engine.process_signal_for_subscriber(
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=10,
            reference_price=Decimal("1500.00"),
            idempotency_key=buy_idem,
            execution_mode="paper",
        )
        assert replay_order.id == buy_order.id

        # 4. Reconcile BUY fill -> opens position
        await engine.reconcile_order(
            order_id=buy_order.id,
            new_status="filled",
            filled_quantity=10,
            fill_price=Decimal("1500.00"),
            broker_trade_id="TRD-1",
        )

        # 5. Paper SELL signal & reconcile fill -> closes position with +500 PnL
        sell_order = await engine.process_signal_for_subscriber(
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="SELL",
            quantity=10,
            reference_price=Decimal("1550.00"),
            idempotency_key=sell_idem,
            execution_mode="paper",
        )
        assert sell_order.status == "submitted"
        await engine.reconcile_order(
            order_id=sell_order.id,
            new_status="filled",
            filled_quantity=10,
            fill_price=Decimal("1550.00"),
            broker_trade_id="TRD-2",
        )

        # 6. Excessive quantity is risk-rejected and persisted
        rej_order = await engine.process_signal_for_subscriber(
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=999,
            reference_price=Decimal("1500.00"),
            idempotency_key=rej_idem,
            execution_mode="paper",
        )
        assert rej_order.status == "risk_rejected"
        assert "max_order_quantity" in (rej_order.rejection_reason or "")
        await session.commit()

    # 7. Customer can view own orders & closed position; other customer cannot
    orders_res = await client.get("/api/v1/orders/", headers=cust_headers)
    assert orders_res.status_code == 200
    assert orders_res.json()["total"] == 3

    pos_res = await client.get("/api/v1/positions/", headers=cust_headers)
    assert pos_res.status_code == 200
    assert pos_res.json()["total"] == 1
    pos = pos_res.json()["items"][0]
    assert pos["status"] == "closed"
    assert Decimal(pos["realized_pnl"]) == Decimal("500.00")

    other_get = await client.get(f"/api/v1/orders/{buy_order.id}", headers=other_cust_headers)
    assert other_get.status_code == 404
