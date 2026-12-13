from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.domains.auth.repository import AuthRepository
from app.domains.market_data.dhan_adapter import DhanMarketDataAdapter
from app.domains.research.cost_model import calculate_round_trip_costs


async def _register_and_login(
    client: AsyncClient,
    *,
    role_name: str | None = None,
) -> dict[str, str]:
    email = f"md-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Research User"},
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
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_indian_cost_model_calculation() -> None:
    costs = calculate_round_trip_costs(
        buy_value=Decimal("100000.00"),
        sell_value=Decimal("105000.00"),
    )
    assert costs.brokerage == Decimal("40.00")
    assert costs.stt > Decimal(0)
    assert costs.gst > Decimal(0)
    assert costs.total_charges > costs.brokerage
    assert costs.slippage_cost > Decimal(0)


def test_dhan_market_data_adapter_normalizes_candles() -> None:
    mock_client = MagicMock()
    mock_client.historical_daily_data.return_value = {
        "status": "success",
        "data": {
            "timestamp": [1735689600, 1735776000],
            "open": [100.0, 102.0],
            "high": [105.0, 106.0],
            "low": [99.0, 101.0],
            "close": [103.0, 104.5],
            "volume": [10000, 12000],
        },
    }
    with patch("app.domains.market_data.dhan_adapter.dhanhq", return_value=mock_client):
        adapter = DhanMarketDataAdapter(client_id="cid", access_token="tok")
        bars = adapter.fetch_daily_ohlc(
            security_id="1333",
            exchange="NSE",
            instrument_type="equity",
            from_date=date(2025, 1, 1),
            to_date=date(2025, 1, 2),
        )
    assert len(bars) == 2
    assert bars[0].close == Decimal("103.0")
    assert bars[1].volume == 12000


@pytest.mark.asyncio
async def test_market_data_validation_and_backtest_flow(client: AsyncClient) -> None:
    analyst_headers = await _register_and_login(client, role_name="analyst")
    customer_headers = await _register_and_login(client)

    sec_id = f"SEC-{uuid4().hex[:6].upper()}"
    algo_code = f"ALG-{uuid4().hex[:6].upper()}"

    # 1. Customer cannot create instruments or run backtests
    assert (
        await client.post(
            "/api/v1/market-data/instruments",
            headers=customer_headers,
            json={
                "exchange": "NSE",
                "security_id": sec_id,
                "symbol": "RELIANCE",
                "instrument_type": "equity",
            },
        )
    ).status_code == 403

    # 2. Analyst creates instrument
    inst_res = await client.post(
        "/api/v1/market-data/instruments",
        headers=analyst_headers,
        json={
            "exchange": "NSE",
            "security_id": sec_id,
            "symbol": "RELIANCE",
            "instrument_type": "equity",
            "lot_size": 1,
            "tick_size": "0.05",
        },
    )
    assert inst_res.status_code == 201
    inst_id = inst_res.json()["id"]

    # 3. Invalid OHLC bar (high < close) is rejected
    bad_ingest = await client.post(
        "/api/v1/market-data/ohlc/ingest",
        headers=analyst_headers,
        json={
            "instrument_id": inst_id,
            "timeframe": "1d",
            "bars": [
                {
                    "timestamp_utc": "2025-01-01T09:15:00Z",
                    "open": "100.00",
                    "high": "101.00",
                    "low": "99.00",
                    "close": "105.00",
                    "volume": 1000,
                }
            ],
        },
    )
    assert bad_ingest.status_code == 422
    assert bad_ingest.json()["code"] == "INVALID_MARKET_DATA"

    # 4. Ingest 12 valid bars forming an up-then-down crossover
    prices = [100, 100, 100, 102, 105, 108, 112, 110, 106, 101, 97, 94]
    bars = [
        {
            "timestamp_utc": f"2025-01-{day:02d}T09:15:00Z",
            "open": str(p),
            "high": str(p + 2),
            "low": str(p - 2),
            "close": str(p),
            "volume": 5000 + day * 100,
        }
        for day, p in enumerate(prices, start=1)
    ]
    ingest_res = await client.post(
        "/api/v1/market-data/ohlc/ingest",
        headers=analyst_headers,
        json={"instrument_id": inst_id, "timeframe": "1d", "bars": bars},
    )
    assert ingest_res.status_code == 200
    assert ingest_res.json()["ingested_count"] == 12
    assert ingest_res.json()["skipped_duplicates"] == 0

    # Re-ingesting same bars skips duplicates cleanly
    dup_ingest = await client.post(
        "/api/v1/market-data/ohlc/ingest",
        headers=analyst_headers,
        json={"instrument_id": inst_id, "timeframe": "1d", "bars": bars},
    )
    assert dup_ingest.status_code == 200
    assert dup_ingest.json()["ingested_count"] == 0
    assert dup_ingest.json()["skipped_duplicates"] == 12

    # 5. Create algorithm & version to backtest
    algo_res = await client.post(
        "/api/v1/algorithms/",
        headers=analyst_headers,
        json={
            "code": algo_code,
            "name": "Reliance SMA Research",
            "description": "Internal equity SMA crossover research strategy.",
            "instrument_category": "equity",
            "exchange": "NSE",
            "trading_style": "trend_following",
            "risk_classification": "low",
            "capital_requirement": "100000.00",
            "supported_timeframe": "1d",
            "is_published": False,
        },
    )
    assert algo_res.status_code == 201
    ver_res = await client.post(
        f"/api/v1/algorithms/{algo_res.json()['id']}/versions",
        headers=analyst_headers,
        json={
            "version": "1.0.0",
            "entry_conditions": "Fast SMA > Slow SMA",
            "exit_conditions": "Fast SMA < Slow SMA",
            "stop_loss_rules": "2% stop",
            "target_rules": "Trailing exit",
            "position_sizing_rules": "100 shares",
            "strategy_module_ref": "app.strategies.sma:SmaStrategy",
        },
    )
    assert ver_res.status_code == 201
    ver_id = ver_res.json()["id"]

    # 6. Run backtest
    bt_res = await client.post(
        "/api/v1/backtests/",
        headers=analyst_headers,
        json={
            "algorithm_version_id": ver_id,
            "instrument_id": inst_id,
            "timeframe": "1d",
            "start_date": "2025-01-01",
            "end_date": "2025-01-31",
            "initial_capital": "100000.00",
            "quantity": 100,
            "fast_period": 2,
            "slow_period": 4,
            "slippage_bps": "5.0",
            "is_out_of_sample": True,
        },
    )
    assert bt_res.status_code == 201
    bt_body = bt_res.json()
    assert bt_body["total_trades"] >= 1
    assert Decimal(bt_body["total_charges"]) > Decimal(0)
    assert Decimal(bt_body["total_slippage"]) > Decimal(0)
    assert len(bt_body["trades"]) == bt_body["total_trades"]

    # Customer cannot view backtests
    assert (
        await client.get(f"/api/v1/backtests/{bt_body['id']}", headers=customer_headers)
    ).status_code == 403
