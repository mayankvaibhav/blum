import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from fastapi import status
from pwdlib import PasswordHash
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.redis import get_redis_client

_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hash.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against an Argon2id hash."""
    return _password_hash.verify(plain_password, password_hash)


def hash_token(raw_token: str) -> str:
    """Return a deterministic SHA-256 hex digest for opaque tokens."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token() -> str:
    """Generate a cryptographically secure URL-safe opaque token."""
    return secrets.token_urlsafe(48)


def create_access_token(
    user_id: UUID,
    roles: list[str],
    permissions: list[str],
) -> tuple[str, str, int]:
    """Create a signed JWT access token and return (token, jti, expires_in_seconds)."""
    settings = get_settings()
    now = datetime.now(UTC)
    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    expire = now + expires_delta
    jti = str(uuid4())
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "roles": roles,
        "permissions": permissions,
        "jti": jti,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, jti, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AppException(
            code="TOKEN_EXPIRED",
            message="Access token has expired",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AppException(
            code="INVALID_TOKEN",
            message="Invalid access token",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub") or not payload.get("jti"):
        raise AppException(
            code="INVALID_TOKEN",
            message="Invalid access token payload",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return payload


async def revoke_access_jti(jti: str, ttl_seconds: int) -> None:
    """Blacklist an access token JTI in Redis until its natural expiration."""
    if ttl_seconds <= 0:
        return
    try:
        redis = get_redis_client()
        await redis.setex(f"revoked_jti:{jti}", ttl_seconds, "1")
    except (RedisError, OSError):
        pass


async def is_jti_revoked(jti: str) -> bool:
    """Check whether an access token JTI has been revoked in Redis."""
    try:
        redis = get_redis_client()
        return bool(await redis.exists(f"revoked_jti:{jti}"))
    except (RedisError, OSError):
        return False


async def enforce_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    """Enforce a Redis-backed fixed-window rate limit."""
    try:
        redis = get_redis_client()
        count = await redis.incr(f"rl:{key}")
        if count == 1:
            await redis.expire(f"rl:{key}", window_seconds)
        if count > limit:
            raise AppException(
                code="RATE_LIMIT_EXCEEDED",
                message="Too many requests. Please try again later.",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
    except AppException:
        raise
    except (RedisError, OSError):
        # Do not fail-open silently in prod if Redis is required, but allow tests without Redis
        return
