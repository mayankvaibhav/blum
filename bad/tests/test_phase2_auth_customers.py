from uuid import uuid4

import pytest
from fastapi import Depends
from httpx import AsyncClient

from app.domains.auth.dependencies import AuthContext, require_roles
from app.main import create_app


@pytest.mark.asyncio
async def test_live_docker_readiness(client: AsyncClient) -> None:
    response = await client.get("/api/v1/ready")
    assert response.status_code == 200
    assert response.json()["checks"] == {"postgres": "ok", "redis": "ok"}


@pytest.mark.asyncio
async def test_register_verify_login_refresh_logout_flow(client: AsyncClient) -> None:
    email = f"trader-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"

    # 1. Register
    reg_res = await client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": "Aarav Mehta",
            "phone": "+919876543210",
        },
    )
    assert reg_res.status_code == 201
    reg_body = reg_res.json()
    assert reg_body["email"] == email
    assert reg_body["is_verified"] is False
    verify_token = reg_body["verification_token"]
    assert verify_token

    # 2. Duplicate registration rejected
    dup_res = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Duplicate User"},
    )
    assert dup_res.status_code == 409
    assert dup_res.json()["code"] == "EMAIL_ALREADY_EXISTS"

    # 3. Verify email
    verify_res = await client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert verify_res.status_code == 200

    # Reusing verification token fails
    reuse_verify = await client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert reuse_verify.status_code == 400

    # 4. Wrong password rejected
    bad_login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # 5. Login succeeds
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # 6. /auth/me returns verified user with customer role
    me_res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_res.status_code == 200
    me_body = me_res.json()
    assert me_body["is_verified"] is True
    assert me_body["account_status"] == "active"
    assert "customer" in me_body["roles"]

    # 7. Refresh token rotation
    ref_res = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert ref_res.status_code == 200
    new_tokens = ref_res.json()
    assert new_tokens["refresh_token"] != refresh_token

    # 8. Reuse of old refresh token is detected and revokes family
    reuse_ref = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert reuse_ref.status_code == 401
    assert reuse_ref.json()["code"] == "TOKEN_REUSE_DETECTED"

    # 9. Logout revokes access token JTI in Redis
    logout_res = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_res.status_code == 200

    revoked_me = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert revoked_me.status_code == 401
    assert revoked_me.json()["code"] == "TOKEN_REVOKED"


@pytest.mark.asyncio
async def test_customer_profile_consents_and_security(client: AsyncClient) -> None:
    email = f"cust-{uuid4().hex[:10]}@example.com"
    password = "StrongPassword123!"

    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "full_name": "Priya Nair"},
    )
    login_res = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    profile_res = await client.get("/api/v1/customers/me/profile", headers=headers)
    assert profile_res.status_code == 200
    assert profile_res.json()["full_name"] == "Priya Nair"

    patch_res = await client.patch(
        "/api/v1/customers/me/profile",
        headers=headers,
        json={"full_name": "Priya R. Nair", "phone": "+919999999999"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["full_name"] == "Priya R. Nair"
    assert patch_res.json()["phone"] == "+919999999999"

    consent_res = await client.post(
        "/api/v1/customers/me/consents",
        headers=headers,
        json={"consent_type": "risk_disclosure", "version": "1.0"},
    )
    assert consent_res.status_code == 201
    assert consent_res.json()["consent_type"] == "risk_disclosure"

    list_consents = await client.get("/api/v1/customers/me/consents", headers=headers)
    assert list_consents.status_code == 200
    assert len(list_consents.json()) == 1

    sec_res = await client.get("/api/v1/customers/me/security", headers=headers)
    assert sec_res.status_code == 200
    assert sec_res.json()["email"] == email


@pytest.mark.asyncio
async def test_rbac_blocks_customer_from_admin_route() -> None:
    from httpx import ASGITransport

    app = create_app()

    @app.get("/api/v1/_test-admin-only")
    async def admin_only(_ctx: AuthContext = Depends(require_roles("admin"))):
        return {"ok": True}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        email = f"rbac-{uuid4().hex[:10]}@example.com"
        password = "StrongPassword123!"
        await ac.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": "RBAC User"},
        )
        login_res = await ac.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        token = login_res.json()["access_token"]

        res = await ac.get(
            "/api/v1/_test-admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert res.status_code == 403
        assert res.json()["code"] == "FORBIDDEN"
