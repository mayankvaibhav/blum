from decimal import Decimal
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.domains.auth.repository import AuthRepository
from app.domains.paper_trading.runner import PaperSessionState, submit_paper_signal


async def _register_and_login(
    client: AsyncClient,
    *,
    role_name: str | None = None,
) -> tuple[UUID, dict[str, str]]:
    email = f"tier-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Tier Test User"},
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
async def test_capital_tiers_endpoint_returns_presets(client: AsyncClient) -> None:
    unauth = await client.get("/api/v1/algorithms/capital-tiers")
    assert unauth.status_code == 401

    _, customer_headers = await _register_and_login(client)
    res = await client.get("/api/v1/algorithms/capital-tiers", headers=customer_headers)
    assert res.status_code == 200

    tiers = {item["tier_id"]: item for item in res.json()}
    assert set(tiers.keys()) == {"1L", "2L", "3L"}
    assert tiers["1L"]["eligible_engines"] == ["buying"]
    assert tiers["2L"]["eligible_engines"] == ["buying", "selling"]
    assert tiers["3L"]["eligible_engines"] == ["buying", "selling"]


@pytest.mark.asyncio
async def test_paper_trading_tier_eligibility_and_session_guards(
    client: AsyncClient,
) -> None:
    _, admin_headers = await _register_and_login(client, role_name="admin")
    cust_id, _ = await _register_and_login(client)

    limit_res = await client.post(
        "/api/v1/admin/risk/limits",
        headers=admin_headers,
        json={
            "scope_type": "global",
            "max_capital_allocation": "300000.00",
            "max_order_quantity": 100,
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
            "code": f"PPR-{uuid4().hex[:6].upper()}",
            "name": "NIFTY Paper Test Algo",
            "description": "Paper trading tier test strategy.",
            "instrument_category": "index_options",
            "exchange": "NSE",
            "trading_style": "intraday",
            "risk_classification": "medium",
            "capital_requirement": "100000.00",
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
            "exit_conditions": "SL or EOD",
            "stop_loss_rules": "1.5% SL",
            "target_rules": "3% TP",
            "position_sizing_rules": "1 lot",
            "strategy_module_ref": "app.domains.buying_strategy:engine",
        },
    )
    assert ver_res.status_code == 201
    ver_id = UUID(ver_res.json()["id"])

    inst_res = await client.post(
        "/api/v1/market-data/instruments",
        headers=admin_headers,
        json={
            "exchange": "NSE",
            "security_id": f"NIFTY-{uuid4().hex[:6].upper()}",
            "symbol": "NIFTY-CE-TEST",
            "instrument_type": "index_options",
        },
    )
    assert inst_res.status_code == 201
    inst_id = UUID(inst_res.json()["id"])

    async with AsyncSessionLocal() as session:
        # 1. Selling is rejected on 1L tier
        order_sell_1l, reason_sell_1l = await submit_paper_signal(
            session,
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="SELL",
            quantity=10,
            reference_price=Decimal("120.00"),
            idempotency_key=f"ppr-1l-sell-{uuid4().hex}",
            tier_id="1L",
            engine_type="selling",
            session_state=PaperSessionState(
                trades_today=0,
                consecutive_losses=0,
                daily_realized_loss=Decimal("0.00"),
            ),
        )
        assert order_sell_1l is None
        assert reason_sell_1l is not None and "not eligible" in reason_sell_1l

        # 2. Consecutive-loss protection rejects trade
        order_consec, reason_consec = await submit_paper_signal(
            session,
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=10,
            reference_price=Decimal("120.00"),
            idempotency_key=f"ppr-consec-{uuid4().hex}",
            tier_id="1L",
            engine_type="buying",
            session_state=PaperSessionState(
                trades_today=1,
                consecutive_losses=2,
                daily_realized_loss=Decimal("500.00"),
            ),
        )
        assert order_consec is None
        assert reason_consec is not None and "Consecutive-loss" in reason_consec

        # 3. Max trades per day rejects trade
        order_max_trades, reason_max_trades = await submit_paper_signal(
            session,
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=10,
            reference_price=Decimal("120.00"),
            idempotency_key=f"ppr-max-{uuid4().hex}",
            tier_id="1L",
            engine_type="buying",
            session_state=PaperSessionState(
                trades_today=3,
                consecutive_losses=0,
                daily_realized_loss=Decimal("0.00"),
            ),
        )
        assert order_max_trades is None
        assert reason_max_trades is not None and "Max trades per day" in reason_max_trades

        # 4. Valid buying signal submits strictly in paper mode
        order_ok, reason_ok = await submit_paper_signal(
            session,
            user_id=cust_id,
            algorithm_version_id=ver_id,
            instrument_id=inst_id,
            side="BUY",
            quantity=10,
            reference_price=Decimal("120.00"),
            idempotency_key=f"ppr-ok-{uuid4().hex}",
            tier_id="1L",
            engine_type="buying",
            session_state=PaperSessionState(
                trades_today=0,
                consecutive_losses=0,
                daily_realized_loss=Decimal("0.00"),
            ),
        )
        assert order_ok is not None
        assert order_ok.execution_mode == "paper"
        assert reason_ok is None
        await session.commit()
