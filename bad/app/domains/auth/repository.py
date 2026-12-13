from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.auth.models import (
    EmailVerificationToken,
    RefreshToken,
    Role,
    User,
    UserRole,
)


class AuthRepository:
    """Data-access layer for authentication and RBAC models."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower())
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: UUID) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create_role(self, name: str, description: str | None = None) -> Role:
        stmt = select(Role).where(Role.name == name)
        role = (await self.db.execute(stmt)).scalar_one_or_none()
        if role is None:
            role = Role(name=name, description=description)
            self.db.add(role)
            await self.db.flush()
        return role

    async def create_user(self, *, email: str, password_hash: str) -> User:
        user = User(email=email.lower(), password_hash=password_hash)
        self.db.add(user)
        await self.db.flush()
        return user

    async def assign_role(self, user_id: UUID, role_id: UUID) -> None:
        self.db.add(UserRole(user_id=user_id, role_id=role_id))
        await self.db.flush()

    async def create_refresh_token(
        self, *, user_id: UUID, token_hash: str, expires_at: datetime
    ) -> RefreshToken:
        rt = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        self.db.add(rt)
        await self.db.flush()
        return rt

    async def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def revoke_all_user_refresh_tokens(self, user_id: UUID) -> None:
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
        tokens = (await self.db.execute(stmt)).scalars().all()
        now = datetime.now(UTC)
        for token in tokens:
            token.revoked_at = now
        await self.db.flush()

    async def create_email_verification_token(
        self, *, user_id: UUID, token_hash: str, expires_at: datetime
    ) -> EmailVerificationToken:
        evt = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(evt)
        await self.db.flush()
        return evt

    async def get_email_verification_token(
        self, token_hash: str
    ) -> EmailVerificationToken | None:
        stmt = select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()
