from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.domains.brokers.dhan_broker import DhanBrokerAdapter
from app.domains.brokers.encryption import decrypt_secret, encrypt_secret


def test_broker_credential_encryption_round_trip() -> None:
    raw = "dhan-secret-jwt-token-value"
    encrypted = encrypt_secret(raw)
    assert encrypted != raw
    assert decrypt_secret(encrypted) == raw


@pytest.mark.asyncio
async def test_dhan_broker_adapter_verify_and_place_order() -> None:
    mock_client = MagicMock()
    mock_client.BUY = "BUY"
    mock_client.SELL = "SELL"
    mock_client.MARKET = "MARKET"
    mock_client.LIMIT = "LIMIT"
    mock_client.INTRA = "INTRA"
    mock_client.get_fund_limits.return_value = {"status": "success", "data": {"availabelBalance": 100000}}
    mock_client.place_order.return_value = {
        "status": "success",
        "data": {"orderId": "DHAN-ORD-9988"},
    }

    with patch("app.domains.brokers.dhan_broker.dhanhq", return_value=mock_client):
        adapter = DhanBrokerAdapter(client_id="100001", access_token="tok-abc")
        assert await adapter.verify_connection() is True
        res = await adapter.submit_order(
            user_id=uuid4(),
            exchange="NSE",
            security_id="1333",
            side="BUY",
            quantity=5,
            order_type="MARKET",
            limit_price=None,
            idempotency_key="idem-123",
        )
    assert res.accepted is True
    assert res.broker_order_id == "DHAN-ORD-9988"


@pytest.mark.asyncio
async def test_broker_connect_verify_authorize_and_isolation(client: AsyncClient) -> None:
    email = f"brk-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Broker User"},
    )
    assert reg.status_code == 201
    verify_token = reg.json()["verification_token"]

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Other user for isolation test
    other_email = f"brk-other-{uuid4().hex[:10]}@example.com"
    await client.post(
        "/api/v1/auth/register",
        json={"email": other_email, "password": password, "full_name": "Other User"},
    )
    other_login = await client.post(
        "/api/v1/auth/login",
        json={"email": other_email, "password": password},
    )
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}

    # 1. Connect Dhan account
    conn = await client.post(
        "/api/v1/brokers/connect",
        headers=headers,
        json={
            "broker_name": "dhan",
            "client_id": "1100998877",
            "access_token": "super-secret-dhan-token",
        },
    )
    assert conn.status_code == 201
    acct = conn.json()
    acct_id = acct["id"]
    assert acct["client_id_masked"] == "******8877"
    assert acct["is_live_authorized"] is False
    assert "access_token" not in acct

    # 2. Cannot authorize live before email verification & consent
    auth_fail = await client.post(
        f"/api/v1/brokers/accounts/{acct_id}/authorize-live",
        headers=headers,
        json={"enable_live": True},
    )
    assert auth_fail.status_code == 403
    assert auth_fail.json()["code"] == "EMAIL_NOT_VERIFIED"

    # 3. Verify email + record execution_authorization consent
    assert (
        await client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    ).status_code == 200
    assert (
        await client.post(
            "/api/v1/customers/me/consents",
            headers=headers,
            json={"consent_type": "execution_authorization", "version": "1.0"},
        )
    ).status_code == 201

    # 4. Verify Dhan connection (mocked dhanhq)
    mock_client = MagicMock()
    mock_client.get_fund_limits.return_value = {"status": "success"}
    with patch("app.domains.brokers.dhan_broker.dhanhq", return_value=mock_client):
        ver_res = await client.post(
            f"/api/v1/brokers/accounts/{acct_id}/verify",
            headers=headers,
        )
    assert ver_res.status_code == 200
    assert ver_res.json()["connected"] is True
    assert ver_res.json()["connection_status"] == "verified"

    # 5. Now authorize live execution succeeds
    auth_ok = await client.post(
        f"/api/v1/brokers/accounts/{acct_id}/authorize-live",
        headers=headers,
        json={"enable_live": True},
    )
    assert auth_ok.status_code == 200
    assert auth_ok.json()["is_live_authorized"] is True
    assert auth_ok.json()["consent_verified"] is True

    # 6. Other user cannot access or delete this account
    assert (
        await client.delete(
            f"/api/v1/brokers/accounts/{acct_id}",
            headers=other_headers,
        )
    ).status_code == 404

    # 7. Owner disconnects account
    assert (
        await client.delete(f"/api/v1/brokers/accounts/{acct_id}", headers=headers)
    ).status_code == 204


@pytest.mark.asyncio
async def test_dhan_postback_reconciles_order_and_validates_client(
    client: AsyncClient,
) -> None:
    from uuid import UUID

    from app.core.database import AsyncSessionLocal
    from app.domains.auth.repository import AuthRepository
    from app.domains.execution.service import ExecutionEngine

    email = f"pb-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Postback User"},
    )
    user_id = UUID(reg.json()["user_id"])

    async with AsyncSessionLocal() as session:
        repo = AuthRepository(session)
        role = await repo.get_or_create_role("admin")
        await repo.assign_role(user_id, role.id)
        await session.commit()

    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    dhan_cid = f"DHAN-{uuid4().hex[:6]}"
    await client.post(
        "/api/v1/brokers/connect",
        headers=headers,
        json={"broker_name": "dhan", "client_id": dhan_cid, "access_token": "tok-secret-123"},
    )

    await client.post(
        "/api/v1/admin/risk/limits",
        headers=headers,
        json={
            "scope_type": "global",
            "max_capital_allocation": "200000.00",
            "max_order_quantity": 50,
            "max_open_positions": 5,
            "max_daily_loss": "10000.00",
            "max_drawdown_pct": "15.0",
        },
    )
    algo = await client.post(
        "/api/v1/algorithms/",
        headers=headers,
        json={
            "code": f"PB-{uuid4().hex[:6].upper()}",
            "name": "Postback Algo",
            "description": "Tests Dhan postback order reconciliation.",
            "instrument_category": "equity",
            "exchange": "NSE",
            "trading_style": "intraday",
            "risk_classification": "low",
            "capital_requirement": "50000.00",
            "supported_timeframe": "5m",
        },
    )
    ver = await client.post(
        f"/api/v1/algorithms/{algo.json()['id']}/versions",
        headers=headers,
        json={
            "version": "1.0.0",
            "entry_conditions": "Entry rule",
            "exit_conditions": "Exit rule",
            "stop_loss_rules": "1% SL",
            "target_rules": "2% TP",
            "position_sizing_rules": "5 shares",
            "strategy_module_ref": "app.strategies.pb:Pb",
        },
    )
    inst = await client.post(
        "/api/v1/market-data/instruments",
        headers=headers,
        json={
            "exchange": "NSE",
            "security_id": f"PB-{uuid4().hex[:6].upper()}",
            "symbol": "TCS",
            "instrument_type": "equity",
        },
    )

    async with AsyncSessionLocal() as session:
        order = await ExecutionEngine(session).process_signal_for_subscriber(
            user_id=user_id,
            algorithm_version_id=UUID(ver.json()["id"]),
            instrument_id=UUID(inst.json()["id"]),
            side="BUY",
            quantity=5,
            reference_price=Decimal("3500.00"),
            idempotency_key=f"pb-{uuid4().hex}",
            execution_mode="paper",
        )
        broker_oid = order.broker_order_id
        await session.commit()

    # Mismatched client ID is rejected
    bad_pb = await client.post(
        "/api/v1/brokers/dhan/postback",
        json={
            "dhanClientId": "WRONG-CLIENT",
            "orderId": broker_oid,
            "orderStatus": "TRADED",
            "filledQty": 5,
            "averageTradedPrice": 3505.5,
        },
    )
    assert bad_pb.status_code == 403

    # Valid postback reconciles order to filled and opens position
    ok_pb = await client.post(
        "/api/v1/brokers/dhan/postback",
        json={
            "dhanClientId": dhan_cid,
            "orderId": broker_oid,
            "orderStatus": "TRADED",
            "filledQty": 5,
            "averageTradedPrice": 3505.5,
            "exchangeOrderId": "EXCH-1001",
        },
    )
    assert ok_pb.status_code == 200
    assert ok_pb.json()["reconciled_status"] == "filled"

    ord_res = await client.get(f"/api/v1/orders/{order.id}", headers=headers)
    assert ord_res.status_code == 200
    assert ord_res.json()["status"] == "filled"
    assert ord_res.json()["filled_quantity"] == 5


@pytest.mark.asyncio
async def test_dhan_oauth_start_and_callback_flow(client: AsyncClient) -> None:
    from pydantic import SecretStr

    from app.core.config import get_settings

    email = f"oauth-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "OAuth User"},
    )
    login = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    mock_settings = get_settings().model_copy(
        update={
            "DHAN_API_KEY": SecretStr("test-app-id"),
            "DHAN_API_SECRET": SecretStr("test-app-secret"),
        }
    )

    mock_start_resp = MagicMock(
        status_code=200,
        content=b"1",
        json=MagicMock(return_value={"consentAppId": "consent-xyz-123"}),
    )
    mock_cb_resp = MagicMock(
        status_code=200,
        content=b"1",
        json=MagicMock(
            return_value={
                "dhanClientId": "1100556677",
                "accessToken": "dhan-oauth-jwt-token",
            }
        ),
    )

    class FakeDhanHttpClient:
        def __init__(self, **_kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return False

        async def post(self, url, **_kwargs):
            if "generate-consent" in url:
                return mock_start_resp
            return mock_cb_resp

    with (
        patch("app.domains.brokers.service.get_settings", return_value=mock_settings),
        patch("app.domains.brokers.service.httpx.AsyncClient", FakeDhanHttpClient),
    ):
        start_res = await client.post(
            "/api/v1/brokers/dhan/oauth/start",
            headers=headers,
            json={"client_id": "1100556677"},
        )
        assert start_res.status_code == 200
        assert (
            start_res.json()["login_url"]
            == "https://auth.dhan.co/login/consentApp-login?consentAppId=consent-xyz-123"
        )

        cb_res = await client.post(
            "/api/v1/brokers/dhan/oauth/callback",
            headers=headers,
            json={"token_id": "tok-id-999"},
        )
        assert cb_res.status_code == 200
        acct = cb_res.json()
        assert acct["client_id_masked"] == "******6677"
        assert acct["connection_status"] == "verified"
        assert "access_token" not in acct
