from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from app.core.config import Settings
from app.core.logging import _redact


@pytest.mark.asyncio
async def test_liveness_health(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


@pytest.mark.asyncio
async def test_readiness_ok_when_dependencies_healthy(client: AsyncClient) -> None:
    mock_session = AsyncMock()
    mock_session.execute = AsyncMock(return_value=1)
    mock_session_cm = MagicMock()
    mock_session_cm.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session_cm.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock(return_value=True)

    with (
        patch("app.api.v1.system.AsyncSessionLocal", return_value=mock_session_cm),
        patch("app.api.v1.system.get_redis_client", return_value=mock_redis),
    ):
        response = await client.get("/api/v1/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"postgres": "ok", "redis": "ok"}


@pytest.mark.asyncio
async def test_readiness_degraded_when_dependencies_unavailable(client: AsyncClient) -> None:
    mock_session_cm = MagicMock()
    mock_session_cm.__aenter__ = AsyncMock(side_effect=RuntimeError("db down"))
    mock_session_cm.__aexit__ = AsyncMock(return_value=False)

    mock_redis = AsyncMock()
    mock_redis.ping = AsyncMock(side_effect=RuntimeError("redis down"))

    with (
        patch("app.api.v1.system.AsyncSessionLocal", return_value=mock_session_cm),
        patch("app.api.v1.system.get_redis_client", return_value=mock_redis),
    ):
        response = await client.get("/api/v1/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"] == {"postgres": "unavailable", "redis": "unavailable"}


@pytest.mark.asyncio
async def test_openapi_schema_exposed(client: AsyncClient) -> None:
    response = await client.get("/api/v1/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "Blum Proprietary Algo Platform"


def test_settings_database_urls() -> None:
    s = Settings(
        POSTGRES_HOST="db",
        POSTGRES_PORT=5432,
        POSTGRES_USER="u",
        POSTGRES_PASSWORD="p",
        POSTGRES_DB="d",
    )
    assert s.DATABASE_URL == "postgresql+asyncpg://u:p@db:5432/d"
    assert s.SYNC_DATABASE_URL == "postgresql+psycopg2://u:p@db:5432/d"


def test_log_redaction() -> None:
    payload = {
        "user": "alice",
        "dhan_access_token": "secret-jwt",
        "nested": {"password": "pw", "safe": "ok"},
    }
    redacted = _redact(payload)
    assert redacted["user"] == "alice"
    assert redacted["dhan_access_token"] == "[REDACTED]"
    assert redacted["nested"]["password"] == "[REDACTED]"
    assert redacted["nested"]["safe"] == "ok"
