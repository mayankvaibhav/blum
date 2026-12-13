from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    revoke_access_jti,
    verify_password,
)
from app.domains.auth.models import User
from app.domains.auth.repository import AuthRepository
from app.domains.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserMeResponse,
)
from app.domains.compliance.service import record_audit_event
from app.domains.customers.models import CustomerProfile


def _extract_roles_and_permissions(user: User) -> tuple[list[str], list[str]]:
    roles = sorted({role.name for role in user.roles})
    permissions = sorted(
        {perm.code for role in user.roles for perm in role.permissions}
    )
    return roles, permissions


class AuthService:
    """Business logic for registration, authentication, token rotation, and verification."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AuthRepository(db)
        self.settings = get_settings()

    async def register(
        self, payload: RegisterRequest, *, ip_address: str | None = None
    ) -> RegisterResponse:
        existing = await self.repo.get_user_by_email(payload.email)
        if existing is not None:
            raise AppException(
                code="EMAIL_ALREADY_EXISTS",
                message="An account with this email already exists",
                status_code=status.HTTP_409_CONFLICT,
            )

        user = await self.repo.create_user(
            email=payload.email,
            password_hash=hash_password(payload.password),
        )
        customer_role = await self.repo.get_or_create_role(
            "customer", description="Standard platform customer"
        )
        await self.repo.assign_role(user.id, customer_role.id)

        profile = CustomerProfile(
            user_id=user.id,
            full_name=payload.full_name,
            phone=payload.phone,
        )
        self.db.add(profile)

        raw_verify_token = generate_opaque_token()
        await self.repo.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_token(raw_verify_token),
            expires_at=datetime.now(UTC)
            + timedelta(hours=self.settings.EMAIL_VERIFICATION_EXPIRE_HOURS),
        )

        await record_audit_event(
            self.db,
            action="auth.register",
            resource_type="user",
            actor_user_id=user.id,
            resource_id=str(user.id),
            ip_address=ip_address,
        )
        await self.db.commit()

        expose_token = self.settings.APP_ENV in {"development", "testing"}
        return RegisterResponse(
            user_id=user.id,
            email=user.email,
            is_verified=user.is_verified,
            account_status=user.account_status,
            verification_token=raw_verify_token if expose_token else None,
        )

    async def login(
        self, payload: LoginRequest, *, ip_address: str | None = None
    ) -> TokenResponse:
        user = await self.repo.get_user_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.password_hash):
            await record_audit_event(
                self.db,
                action="auth.login_failed",
                resource_type="user",
                actor_user_id=user.id if user else None,
                ip_address=ip_address,
            )
            await self.db.commit()
            raise AppException(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            raise AppException(
                code="ACCOUNT_DISABLED",
                message="Account is disabled",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        roles, permissions = _extract_roles_and_permissions(user)
        access_token, _, expires_in = create_access_token(user.id, roles, permissions)
        raw_refresh = generate_opaque_token()
        await self.repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(UTC)
            + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )

        user.last_login_at = datetime.now(UTC)
        await record_audit_event(
            self.db,
            action="auth.login_success",
            resource_type="user",
            actor_user_id=user.id,
            resource_id=str(user.id),
            ip_address=ip_address,
        )
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh,
            expires_in=expires_in,
        )

    async def refresh(
        self, raw_refresh_token: str, *, ip_address: str | None = None
    ) -> TokenResponse:
        rt = await self.repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
        now = datetime.now(UTC)
        if rt is None:
            raise AppException(
                code="INVALID_REFRESH_TOKEN",
                message="Invalid refresh token",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if rt.revoked_at is not None:
            # Reuse detected: revoke all active refresh tokens for this user
            await self.repo.revoke_all_user_refresh_tokens(rt.user_id)
            await record_audit_event(
                self.db,
                action="auth.refresh_reuse_detected",
                resource_type="user",
                actor_user_id=rt.user_id,
                resource_id=str(rt.user_id),
                ip_address=ip_address,
            )
            await self.db.commit()
            raise AppException(
                code="TOKEN_REUSE_DETECTED",
                message="Refresh token has already been revoked",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        if rt.expires_at <= now:
            raise AppException(
                code="REFRESH_TOKEN_EXPIRED",
                message="Refresh token has expired",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        user = await self.repo.get_user_by_id(rt.user_id)
        if user is None or not user.is_active:
            raise AppException(
                code="ACCOUNT_DISABLED",
                message="Account is unavailable",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        rt.revoked_at = now
        roles, permissions = _extract_roles_and_permissions(user)
        access_token, _, expires_in = create_access_token(user.id, roles, permissions)
        new_raw_refresh = generate_opaque_token()
        await self.repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_token(new_raw_refresh),
            expires_at=now + timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_raw_refresh,
            expires_in=expires_in,
        )

    async def logout(
        self,
        *,
        user_id: UUID,
        jti: str,
        token_exp: int,
        raw_refresh_token: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        ttl = max(0, token_exp - int(datetime.now(UTC).timestamp()))
        await revoke_access_jti(jti, ttl)

        if raw_refresh_token:
            rt = await self.repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
            if rt is not None and rt.user_id == user_id and rt.revoked_at is None:
                rt.revoked_at = datetime.now(UTC)

        await record_audit_event(
            self.db,
            action="auth.logout",
            resource_type="user",
            actor_user_id=user_id,
            resource_id=str(user_id),
            ip_address=ip_address,
        )
        await self.db.commit()

    async def verify_email(
        self, raw_token: str, *, ip_address: str | None = None
    ) -> None:
        evt = await self.repo.get_email_verification_token(hash_token(raw_token))
        now = datetime.now(UTC)
        if evt is None or evt.used_at is not None or evt.expires_at <= now:
            raise AppException(
                code="INVALID_VERIFICATION_TOKEN",
                message="Email verification token is invalid or expired",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        user = await self.repo.get_user_by_id(evt.user_id)
        if user is None:
            raise AppException(
                code="USER_NOT_FOUND",
                message="User not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        evt.used_at = now
        user.is_verified = True
        if user.account_status == "pending_verification":
            user.account_status = "active"

        await record_audit_event(
            self.db,
            action="auth.email_verified",
            resource_type="user",
            actor_user_id=user.id,
            resource_id=str(user.id),
            ip_address=ip_address,
        )
        await self.db.commit()

    @staticmethod
    def to_me_response(user: User) -> UserMeResponse:
        roles, permissions = _extract_roles_and_permissions(user)
        return UserMeResponse(
            id=user.id,
            email=user.email,
            is_active=user.is_active,
            is_verified=user.is_verified,
            account_status=user.account_status,
            roles=roles,
            permissions=permissions,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
        )
