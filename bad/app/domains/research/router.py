from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.schemas import PaginatedResponse
from app.domains.auth.dependencies import AuthContext, require_roles
from app.domains.research.schemas import (
    BacktestCreateRequest,
    BacktestDetailResponse,
    BacktestRunResponse,
)
from app.domains.research.service import ResearchService

router = APIRouter()
RESEARCH_ROLES = ("analyst", "risk_officer", "admin", "super_admin")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/", response_model=BacktestDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_backtest(
    payload: BacktestCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*RESEARCH_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> BacktestDetailResponse:
    return await ResearchService(db).run_backtest(
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@router.get("/", response_model=PaginatedResponse[BacktestRunResponse])
async def list_backtests(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    algorithm_version_id: UUID | None = Query(default=None),
    _ctx: AuthContext = Depends(require_roles(*RESEARCH_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[BacktestRunResponse]:
    return await ResearchService(db).list_backtests(
        page=page,
        page_size=page_size,
        algorithm_version_id=algorithm_version_id,
    )


@router.get("/{backtest_id}", response_model=BacktestDetailResponse)
async def get_backtest(
    backtest_id: UUID,
    _ctx: AuthContext = Depends(require_roles(*RESEARCH_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> BacktestDetailResponse:
    return await ResearchService(db).get_backtest(backtest_id)
