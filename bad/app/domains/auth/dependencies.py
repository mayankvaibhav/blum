from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AppException
from app.core.security import decode_access_token, is_jti_revoked
from app.domains.auth.models import User
from app.domains.auth.repository import AuthRepository

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(slots=True)
class AuthContext:
    """Authenticated user and decoded JWT claims."""

    user: User
    jti: str
    exp: int
    roles: set[str]
    permissions: set[str]


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    """Validate Bearer JWT, check Redis JTI revocation, and load active user."""
    if credentials is None or not credentials.credentials:
        raise AppException(
            code="NOT_AUTHENTICATED",
            message="Authentication credentials were not provided",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    payload: dict[str, Any] = decode_access_token(credentials.credentials)
    jti = str(payload["jti"])
    if await is_jti_revoked(jti):
        raise AppException(
            code="TOKEN_REVOKED",
            message="Access token has been revoked",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    user_id = UUID(str(payload["sub"]))
    user = await AuthRepository(db).get_user_by_id(user_id)
    if user is None or not user.is_active:
        raise AppException(
            code="ACCOUNT_DISABLED",
            message="User account is inactive or does not exist",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )

    roles = {role.name for role in user.roles}
    permissions = {perm.code for role in user.roles for perm in role.permissions}
    return AuthContext(
        user=user,
        jti=jti,
        exp=int(payload["exp"]),
        roles=roles,
        permissions=permissions,
    )


async def get_current_user(ctx: AuthContext = Depends(get_auth_context)) -> User:
    """Return the authenticated User ORM entity."""
    return ctx.user


def require_roles(*allowed_roles: str):
    """Dependency enforcing that the authenticated user holds at least one required role."""

    async def _checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not ctx.roles.intersection(allowed_roles):
            raise AppException(
                code="FORBIDDEN",
                message="Insufficient role privileges",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return ctx

    return _checker


def require_permissions(*required_permissions: str):
    """Dependency enforcing that the authenticated user holds all required permissions."""

    async def _checker(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not set(required_permissions).issubset(ctx.permissions):
            raise AppException(
                code="FORBIDDEN",
                message="Missing required permissions",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        return ctx

    return _checker
