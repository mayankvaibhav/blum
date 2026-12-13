from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.redis import get_redis_client
from app.core.schemas import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
async def liveness() -> HealthResponse:
    """Basic liveness probe."""
    settings = get_settings()
    return HealthResponse(status="ok", environment=settings.APP_ENV)


@router.get("/ready", response_model=HealthResponse)
async def readiness() -> JSONResponse:
    """Readiness probe verifying PostgreSQL and Redis connectivity."""
    settings = get_settings()
    checks: dict[str, str] = {}
    all_ok = True

    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["postgres"] = "ok"
    except (SQLAlchemyError, OSError, RuntimeError):
        checks["postgres"] = "unavailable"
        all_ok = False

    try:
        redis = get_redis_client()
        await redis.ping()
        checks["redis"] = "ok"
    except (RedisError, OSError, RuntimeError):
        checks["redis"] = "unavailable"
        all_ok = False

    payload = HealthResponse(
        status="ok" if all_ok else "degraded",
        environment=settings.APP_ENV,
        checks=checks,
    )
    http_status = status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=http_status, content=payload.model_dump())
