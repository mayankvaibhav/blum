from dataclasses import replace
from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.domains.auth.repository import AuthRepository
from app.domains.risk.service import OrderRiskContext, RiskEngine


async def _register_and_login(
    client: AsyncClient,
    *,
    role_name: str | None = None,
) -> tuple[UUID, dict[str, str]]:
    email = f"risk-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Risk Test User"},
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
async def test_risk_limits_kill_switch_and_centralized_checks(
    client: AsyncClient,
) -> None:
    _officer_id, officer_headers = await _register_and_login(client, role_name="risk_officer")
    cust_id, customer_headers = await _register_and_login(client)

    # 1. Customer cannot configure risk limits or kill switch
    assert (
        await client.post(
            "/api/v1/admin/risk/limits",
            headers=customer_headers,
            json={
                "scope_type": "global",
                "max_capital_allocation": "100000.00",
                "max_order_quantity": 50,
                "max_open_positions": 3,
                "max_daily_loss": "5000.00",
                "max_drawdown_pct": "10.0",
            },
        )
    ).status_code == 403

    # 2. Risk officer sets global risk limits
    limit_res = await client.post(
        "/api/v1/admin/risk/limits",
        headers=officer_headers,
        json={
            "scope_type": "global",
            "max_capital_allocation": "100000.00",
            "max_order_quantity": 50,
            "max_open_positions": 3,
            "max_daily_loss": "5000.00",
            "max_drawdown_pct": "10.0",
            "allowed_exchanges": ["NSE"],
            "allowed_instrument_categories": ["equity", "index_options"],
        },
    )
    assert limit_res.status_code == 201

    # Create a real algorithm version + instrument for FK integrity in evaluation logs
    algo_res = await client.post(
        "/api/v1/algorithms/",
        headers=officer_headers,
        json={
            "code": f"RSK-{uuid4().hex[:6].upper()}",
            "name": "Risk Test Algo",
            "description": "Algorithm for centralized risk evaluation tests.",
            "instrument_category": "equity",
            "exchange": "NSE",
            "trading_style": "swing",
            "risk_classification": "low",
            "capital_requirement": "50000.00",
            "supported_timeframe": "1d",
        },
    )
    assert algo_res.status_code == 201
    algo_id = UUID(algo_res.json()["id"])

    ver_res = await client.post(
        f"/api/v1/algorithms/{algo_id}/versions",
        headers=officer_headers,
        json={
            "version": "1.0.0",
            "entry_conditions": "Rule A",
            "exit_conditions": "Rule B",
            "stop_loss_rules": "Rule C",
            "target_rules": "Rule D",
            "position_sizing_rules": "Rule E",
            "strategy_module_ref": "app.strategies.test:Test",
        },
    )
    assert ver_res.status_code == 201
    ver_id = UUID(ver_res.json()["id"])

    inst_res = await client.post(
        "/api/v1/market-data/instruments",
        headers=officer_headers,
        json={
            "exchange": "NSE",
            "security_id": f"RSK-{uuid4().hex[:6].upper()}",
            "symbol": "TCS",
            "instrument_type": "equity",
        },
    )
    assert inst_res.status_code == 201
    inst_id = UUID(inst_res.json()["id"])

    idem = f"sig-{uuid4().hex}"
    base_ctx = OrderRiskContext(
        user_id=cust_id,
        algorithm_id=algo_id,
        algorithm_version_id=ver_id,
        instrument_id=inst_id,
        exchange="NSE",
        instrument_category="equity",
        signal_id="sig-1",
        idempotency_key=idem,
        quantity=10,
        order_capital=Decimal("35000.00"),
    )

    async with AsyncSessionLocal() as session:
        engine = RiskEngine(session)

        # 3. Valid order passes
        d1 = await engine.evaluate_order_intent(base_ctx)
        assert d1.approved is True

        # 4. Duplicate idempotency_key is blocked by Redis SETNX
        d_dup = await engine.evaluate_order_intent(base_ctx)
        assert d_dup.approved is False
        assert "Duplicate order" in (d_dup.reason or "")

        # 5. Limit breaches are rejected
        d_qty = await engine.evaluate_order_intent(
            replace(base_ctx, idempotency_key=f"sig-{uuid4().hex}", quantity=100)
        )
        assert d_qty.approved is False
        assert "max_order_quantity" in (d_qty.reason or "")

        d_loss = await engine.evaluate_order_intent(
            replace(
                base_ctx,
                idempotency_key=f"sig-{uuid4().hex}",
                current_daily_loss=Decimal("5000.00"),
            )
        )
        assert d_loss.approved is False
        assert "max_daily_loss" in (d_loss.reason or "")

        d_exch = await engine.evaluate_order_intent(
            replace(base_ctx, idempotency_key=f"sig-{uuid4().hex}", exchange="BSE")
        )
        assert d_exch.approved is False
        assert "Exchange 'BSE'" in (d_exch.reason or "")

        await session.commit()

    # 6. Global kill switch halts orders immediately, then clearing resumes
    ks_on = await client.post(
        "/api/v1/admin/risk/kill-switch",
        headers=officer_headers,
        json={"scope_type": "global", "is_halted": True, "reason": "Market volatility halt"},
    )
    assert ks_on.status_code == 200
    assert ks_on.json()["is_halted"] is True

    async with AsyncSessionLocal() as session:
        d_halted = await RiskEngine(session).evaluate_order_intent(
            replace(base_ctx, idempotency_key=f"sig-{uuid4().hex}")
        )
        assert d_halted.approved is False
        assert "kill switch" in (d_halted.reason or "").lower()
        await session.commit()

    ks_off = await client.post(
        "/api/v1/admin/risk/kill-switch",
        headers=officer_headers,
        json={"scope_type": "global", "is_halted": False, "reason": "Volatility stabilized"},
    )
    assert ks_off.status_code == 200
    assert ks_off.json()["is_halted"] is False

    async with AsyncSessionLocal() as session:
        d_resumed = await RiskEngine(session).evaluate_order_intent(
            replace(base_ctx, idempotency_key=f"sig-{uuid4().hex}")
        )
        assert d_resumed.approved is True
        await session.commit()

    # 7. Evaluations audit log is populated
    evals = await client.get("/api/v1/admin/risk/evaluations", headers=officer_headers)
    assert evals.status_code == 200
    assert evals.json()["total"] >= 6
