from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.domains.auth.repository import AuthRepository


async def _register_and_login(
    client: AsyncClient,
    *,
    role_name: str | None = None,
) -> tuple[str, dict[str, str]]:
    email = f"algo-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"
    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Algo Test User"},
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
    token = login.json()["access_token"]
    return str(user_id), {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_algorithm_lifecycle_immutability_and_ip_protection(
    client: AsyncClient,
) -> None:
    _, admin_headers = await _register_and_login(client, role_name="admin")
    _, customer_headers = await _register_and_login(client)

    algo_code = f"ALG-{uuid4().hex[:6].upper()}"

    # 1. Customer cannot create an algorithm
    cust_create = await client.post(
        "/api/v1/algorithms/",
        headers=customer_headers,
        json={
            "code": algo_code,
            "name": "Unauthorized Algo",
            "description": "Should be rejected by RBAC",
            "instrument_category": "index_options",
            "exchange": "NSE",
            "trading_style": "momentum",
            "risk_classification": "medium",
            "capital_requirement": "250000.00",
            "supported_timeframe": "5m",
            "is_published": True,
        },
    )
    assert cust_create.status_code == 403

    # 2. Admin creates a published proprietary algorithm
    create_res = await client.post(
        "/api/v1/algorithms/",
        headers=admin_headers,
        json={
            "code": algo_code,
            "name": "Nifty Intraday Momentum",
            "description": "Proprietary NSE index options momentum strategy.",
            "instrument_category": "index_options",
            "exchange": "NSE",
            "trading_style": "intraday_momentum",
            "risk_classification": "medium",
            "capital_requirement": "250000.00",
            "supported_timeframe": "5m",
            "is_published": True,
        },
    )
    assert create_res.status_code == 201
    algo_id = create_res.json()["id"]

    # 3. Admin creates version 1.0.0 with proprietary rules & parameters
    ver_res = await client.post(
        f"/api/v1/algorithms/{algo_id}/versions",
        headers=admin_headers,
        json={
            "version": "1.0.0",
            "entry_conditions": "EMA(9) crosses above EMA(21) with RSI > 55",
            "exit_conditions": "EMA(9) crosses below EMA(21) or 15:15 IST",
            "stop_loss_rules": "1.5% of allocated capital",
            "target_rules": "3.0% trailing target",
            "position_sizing_rules": "Fixed 2 lots per 2.5L capital",
            "strategy_module_ref": "app.strategies.nifty_mom_v1:NiftyMomStrategy",
            "parameters_json": {"ema_fast": 9, "ema_slow": 21, "rsi_min": 55},
            "notes": "Initial research spec",
        },
    )
    assert ver_res.status_code == 201
    ver_id = ver_res.json()["id"]
    assert ver_res.json()["lifecycle_stage"] == "development"
    assert ver_res.json()["is_locked"] is False

    # 4. Customer-safe endpoint returns algorithm without any proprietary fields
    cust_list = await client.get("/api/v1/algorithms/", headers=customer_headers)
    assert cust_list.status_code == 200
    matched = [item for item in cust_list.json()["items"] if item["id"] == algo_id]
    assert len(matched) == 1
    assert "entry_conditions" not in matched[0]
    assert "parameters_json" not in matched[0]
    assert "strategy_module_ref" not in matched[0]

    cust_detail = await client.get(f"/api/v1/algorithms/{algo_id}", headers=customer_headers)
    assert cust_detail.status_code == 200
    assert cust_detail.json()["code"] == algo_code

    # Customer cannot access internal algorithm or version endpoints
    assert (
        await client.get(f"/api/v1/algorithms/{algo_id}/internal", headers=customer_headers)
    ).status_code == 403
    assert (
        await client.get(f"/api/v1/algorithm-versions/{ver_id}", headers=customer_headers)
    ).status_code == 403

    # 5. Update allowed while in development
    patch_dev = await client.patch(
        f"/api/v1/algorithm-versions/{ver_id}",
        headers=admin_headers,
        json={"parameters_json": {"ema_fast": 8, "ema_slow": 21, "rsi_min": 55}},
    )
    assert patch_dev.status_code == 200
    assert patch_dev.json()["parameters_json"]["ema_fast"] == 8

    # 6. Invalid stage jump is rejected
    bad_jump = await client.post(
        f"/api/v1/algorithm-versions/{ver_id}/transition",
        headers=admin_headers,
        json={"to_stage": "production_deployment"},
    )
    assert bad_jump.status_code == 400
    assert bad_jump.json()["code"] == "INVALID_LIFECYCLE_TRANSITION"

    # 7. Walk through valid lifecycle to production_deployment
    for stage in (
        "backtesting",
        "validation",
        "paper_trading",
        "internal_approval",
        "production_deployment",
    ):
        tr = await client.post(
            f"/api/v1/algorithm-versions/{ver_id}/transition",
            headers=admin_headers,
            json={"to_stage": stage, "comment": f"Moving to {stage}"},
        )
        assert tr.status_code == 200
        assert tr.json()["lifecycle_stage"] == stage

    # 8. Approved/production version is locked and cannot be overwritten
    locked_patch = await client.patch(
        f"/api/v1/algorithm-versions/{ver_id}",
        headers=admin_headers,
        json={"stop_loss_rules": "Attempted silent overwrite"},
    )
    assert locked_patch.status_code == 409
    assert locked_patch.json()["code"] == "VERSION_LOCKED"
