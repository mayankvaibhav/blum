from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.domains.auth.models import User
from app.domains.compliance.service import record_audit_event
from app.domains.customers.repository import CustomerRepository
from app.domains.customers.schemas import (
    ConsentCreateRequest,
    ConsentRecordResponse,
    CustomerProfileResponse,
    CustomerProfileUpdateRequest,
    CustomerSecurityResponse,
)


class CustomerService:
    """Business logic for customer profile, consents, and security status."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CustomerRepository(db)

    async def get_profile(self, user: User) -> CustomerProfileResponse:
        profile = await self.repo.get_profile_by_user_id(user.id)
        if profile is None:
            raise AppException(
                code="PROFILE_NOT_FOUND",
                message="Customer profile not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return CustomerProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            full_name=profile.full_name,
            phone=profile.phone,
            kyc_status=profile.kyc_status,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    async def update_profile(
        self,
        user: User,
        payload: CustomerProfileUpdateRequest,
        *,
        ip_address: str | None = None,
    ) -> CustomerProfileResponse:
        profile = await self.repo.get_profile_by_user_id(user.id)
        if profile is None:
            raise AppException(
                code="PROFILE_NOT_FOUND",
                message="Customer profile not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if payload.full_name is not None:
            profile.full_name = payload.full_name
        if payload.phone is not None:
            profile.phone = payload.phone

        await record_audit_event(
            self.db,
            action="customer.profile_updated",
            resource_type="customer_profile",
            actor_user_id=user.id,
            resource_id=str(profile.id),
            ip_address=ip_address,
        )
        await self.db.commit()
        await self.db.refresh(profile)

        return CustomerProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            full_name=profile.full_name,
            phone=profile.phone,
            kyc_status=profile.kyc_status,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )

    async def record_consent(
        self,
        user: User,
        payload: ConsentCreateRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> ConsentRecordResponse:
        record = await self.repo.add_consent(
            user_id=user.id,
            consent_type=payload.consent_type,
            version=payload.version,
            ip_address=ip_address,
            user_agent=user_agent[:255] if user_agent else None,
        )
        await record_audit_event(
            self.db,
            action="customer.consent_recorded",
            resource_type="consent_record",
            actor_user_id=user.id,
            resource_id=str(record.id),
            ip_address=ip_address,
            metadata={"consent_type": payload.consent_type, "version": payload.version},
        )
        await self.db.commit()
        return ConsentRecordResponse(
            id=record.id,
            consent_type=record.consent_type,
            version=record.version,
            accepted_at=record.accepted_at,
        )

    async def list_consents(self, user: User) -> list[ConsentRecordResponse]:
        records = await self.repo.list_consents_by_user_id(user.id)
        return [
            ConsentRecordResponse(
                id=r.id,
                consent_type=r.consent_type,
                version=r.version,
                accepted_at=r.accepted_at,
            )
            for r in records
        ]

    @staticmethod
    def get_security_status(user: User) -> CustomerSecurityResponse:
        return CustomerSecurityResponse(
            email=user.email,
            is_active=user.is_active,
            is_verified=user.is_verified,
            account_status=user.account_status,
            last_login_at=user.last_login_at,
        )
