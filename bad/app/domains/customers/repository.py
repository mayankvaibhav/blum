from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.customers.models import ConsentRecord, CustomerProfile


class CustomerRepository:
    """Data-access layer for customer profiles and consent records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_profile_by_user_id(self, user_id: UUID) -> CustomerProfile | None:
        stmt = select(CustomerProfile).where(CustomerProfile.user_id == user_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_consents_by_user_id(self, user_id: UUID) -> list[ConsentRecord]:
        stmt = (
            select(ConsentRecord)
            .where(ConsentRecord.user_id == user_id)
            .order_by(ConsentRecord.accepted_at.desc())
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def add_consent(
        self,
        *,
        user_id: UUID,
        consent_type: str,
        version: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> ConsentRecord:
        record = ConsentRecord(
            user_id=user_id,
            consent_type=consent_type,
            version=version,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.add(record)
        await self.db.flush()
        return record
