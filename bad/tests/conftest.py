from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.redis import get_redis_client
from app.main import create_app


@pytest.fixture(autouse=True, scope="session")
def _require_non_production_env() -> None:
    """Prevent pytest from ever running against a production environment."""
    env = get_settings().APP_ENV.lower()
    if env == "production":
        raise RuntimeError("Refusing to run test suite when APP_ENV=production")


@pytest.fixture(autouse=True, scope="function")
async def _clear_rate_limit_keys() -> None:
    """Clear Redis rate-limit keys before each test function."""
    try:
        redis = get_redis_client()
        keys = await redis.keys("rl:*")
        if keys:
            await redis.delete(*keys)
    except (RedisError, OSError):
        pass


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an async HTTP test client against the FastAPI app."""
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
