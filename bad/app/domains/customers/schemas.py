from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CustomerProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    phone: str | None
    kyc_status: str
    created_at: datetime
    updated_at: datetime


class CustomerProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)


class ConsentCreateRequest(BaseModel):
    consent_type: str = Field(min_length=2, max_length=64)
    version: str = Field(min_length=1, max_length=32)


class ConsentRecordResponse(BaseModel):
    id: UUID
    consent_type: str
    version: str
    accepted_at: datetime


class CustomerSecurityResponse(BaseModel):
    email: str
    is_active: bool
    is_verified: bool
    account_status: str
    last_login_at: datetime | None
