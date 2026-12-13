from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.schemas import PaginatedResponse
from app.domains.auth.dependencies import AuthContext, require_roles
from app.domains.risk.schemas import (
    KillSwitchRequest,
    KillSwitchResponse,
    RiskEvaluationResponse,
    RiskLimitCreateRequest,
    RiskLimitResponse,
)
from app.domains.risk.service import RiskAdminService

router = APIRouter()
RISK_ADMIN_ROLES = ("risk_officer", "admin", "super_admin")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/limits", response_model=RiskLimitResponse, status_code=status.HTTP_201_CREATED)
async def create_risk_limit(
    payload: RiskLimitCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*RISK_ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> RiskLimitResponse:
    return await RiskAdminService(db).create_limit(
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@router.get("/limits", response_model=PaginatedResponse[RiskLimitResponse])
async def list_risk_limits(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _ctx: AuthContext = Depends(require_roles(*RISK_ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RiskLimitResponse]:
    return await RiskAdminService(db).list_limits(page=page, page_size=page_size)


@router.post("/kill-switch", response_model=KillSwitchResponse)
async def toggle_kill_switch(
    payload: KillSwitchRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*RISK_ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> KillSwitchResponse:
    return await RiskAdminService(db).set_kill_switch(
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@router.get("/kill-switch", response_model=list[KillSwitchResponse])
async def list_kill_switches(
    _ctx: AuthContext = Depends(require_roles(*RISK_ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> list[KillSwitchResponse]:
    return await RiskAdminService(db).list_kill_switches()


@router.get("/evaluations", response_model=PaginatedResponse[RiskEvaluationResponse])
async def list_risk_evaluations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _ctx: AuthContext = Depends(require_roles(*RISK_ADMIN_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[RiskEvaluationResponse]:
    return await RiskAdminService(db).list_evaluations(page=page, page_size=page_size)
