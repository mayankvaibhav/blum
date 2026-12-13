from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domains.auth.dependencies import AuthContext, get_auth_context
from app.domains.customers.schemas import (
    ConsentCreateRequest,
    ConsentRecordResponse,
    CustomerProfileResponse,
    CustomerProfileUpdateRequest,
    CustomerSecurityResponse,
)
from app.domains.customers.service import CustomerService

router = APIRouter()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/me/profile", response_model=CustomerProfileResponse)
async def get_my_profile(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CustomerProfileResponse:
    return await CustomerService(db).get_profile(ctx.user)


@router.patch("/me/profile", response_model=CustomerProfileResponse)
async def update_my_profile(
    payload: CustomerProfileUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CustomerProfileResponse:
    return await CustomerService(db).update_profile(
        ctx.user,
        payload,
        ip_address=_client_ip(request),
    )


@router.post(
    "/me/consents",
    response_model=ConsentRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_consent(
    payload: ConsentCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> ConsentRecordResponse:
    return await CustomerService(db).record_consent(
        ctx.user,
        payload,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )


@router.get("/me/consents", response_model=list[ConsentRecordResponse])
async def list_consents(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[ConsentRecordResponse]:
    return await CustomerService(db).list_consents(ctx.user)


@router.get("/me/security", response_model=CustomerSecurityResponse)
async def get_security_status(
    ctx: AuthContext = Depends(get_auth_context),
) -> CustomerSecurityResponse:
    return CustomerService.get_security_status(ctx.user)
