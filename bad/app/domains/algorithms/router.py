from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.schemas import PaginatedResponse
from app.domains.algorithms.schemas import (
    AlgorithmCreateRequest,
    AlgorithmInternalResponse,
    AlgorithmSubscriptionResponse,
    AlgorithmVersionCreateRequest,
    AlgorithmVersionInternalResponse,
    AlgorithmVersionTransitionRequest,
    AlgorithmVersionUpdateRequest,
    BacktestTradeItemResponse,
    CapitalTierSummaryResponse,
    CustomerAlgorithmResponse,
    CustomerBacktestCurveResponse,
    CustomerBacktestSummaryResponse,
)
from app.domains.algorithms.service import AlgorithmService
from app.domains.auth.dependencies import AuthContext, get_auth_context, require_roles

algorithms_router = APIRouter()
versions_router = APIRouter()

INTERNAL_ALGO_ROLES = ("analyst", "risk_officer", "admin", "super_admin")


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# --- Customer-safe endpoints ---


@algorithms_router.get("/", response_model=PaginatedResponse[CustomerAlgorithmResponse])
async def list_customer_algorithms(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    exchange: str | None = Query(default=None),
    instrument_category: str | None = Query(default=None),
    risk_classification: str | None = Query(default=None),
    _ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[CustomerAlgorithmResponse]:
    return await AlgorithmService(db).list_customer_algorithms(
        page=page,
        page_size=page_size,
        exchange=exchange,
        instrument_category=instrument_category,
        risk_classification=risk_classification,
    )


@algorithms_router.get("/capital-tiers", response_model=list[CapitalTierSummaryResponse])
async def list_capital_tiers(
    _ctx: AuthContext = Depends(get_auth_context),
) -> list[CapitalTierSummaryResponse]:
    """Return configured ₹1L/₹2L/₹3L capital tier risk budgets for the UI Measure Selector."""
    from app.domains.risk.tiers import CAPITAL_TIER_PRESETS

    return [
        CapitalTierSummaryResponse(
            tier_id=t.tier_id,
            label=t.label,
            capital_inr=t.capital_inr,
            max_risk_per_trade_inr=t.max_risk_per_trade_inr,
            max_daily_loss_inr=t.max_daily_loss_inr,
            max_margin_utilization_pct=t.max_margin_utilization_pct,
            max_open_positions=t.max_open_positions,
            max_trades_per_day=t.max_trades_per_day,
            consecutive_loss_limit=t.consecutive_loss_limit,
            eligible_engines=list(t.eligible_engines),
            eod_square_off_ist=t.eod_square_off_ist,
        )
        for t in CAPITAL_TIER_PRESETS.values()
    ]


@algorithms_router.get(
    "/subscriptions/me",
    response_model=list[AlgorithmSubscriptionResponse],
)
async def list_my_algorithm_subscriptions(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[AlgorithmSubscriptionResponse]:
    return await AlgorithmService(db).list_my_subscriptions(ctx.user.id)


@algorithms_router.post(
    "/{algorithm_id}/subscribe",
    response_model=AlgorithmSubscriptionResponse,
)
async def subscribe_algorithm(
    algorithm_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmSubscriptionResponse:
    return await AlgorithmService(db).subscribe_algorithm(ctx.user.id, algorithm_id)


@algorithms_router.delete(
    "/{algorithm_id}/subscribe",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def unsubscribe_algorithm(
    algorithm_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> None:
    await AlgorithmService(db).unsubscribe_algorithm(ctx.user.id, algorithm_id)


@algorithms_router.get("/{algorithm_id}", response_model=CustomerAlgorithmResponse)
async def get_customer_algorithm(
    algorithm_id: UUID,
    _ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CustomerAlgorithmResponse:
    return await AlgorithmService(db).get_customer_algorithm(algorithm_id)


@algorithms_router.get(
    "/{algorithm_id}/backtest-summary",
    response_model=CustomerBacktestSummaryResponse,
)
async def get_customer_backtest_summary(
    algorithm_id: UUID,
    _ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CustomerBacktestSummaryResponse:
    return await AlgorithmService(db).get_customer_backtest_summary(algorithm_id)


@algorithms_router.get(
    "/{algorithm_id}/equity-curve",
    response_model=CustomerBacktestCurveResponse,
)
async def get_customer_backtest_equity_curve(
    algorithm_id: UUID,
    _ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> CustomerBacktestCurveResponse:
    return await AlgorithmService(db).get_customer_backtest_equity_curve(algorithm_id)


@algorithms_router.get(
    "/{algorithm_id}/backtest-trades",
    response_model=list[BacktestTradeItemResponse],
)
async def get_customer_backtest_trades(
    algorithm_id: UUID,
    _ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[BacktestTradeItemResponse]:
    return await AlgorithmService(db).get_customer_backtest_trades(algorithm_id)


# --- Internal / Admin endpoints ---


@algorithms_router.post(
    "/",
    response_model=AlgorithmInternalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_algorithm(
    payload: AlgorithmCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmInternalResponse:
    return await AlgorithmService(db).create_algorithm(
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@algorithms_router.get("/{algorithm_id}/internal", response_model=AlgorithmInternalResponse)
async def get_internal_algorithm(
    algorithm_id: UUID,
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmInternalResponse:
    return await AlgorithmService(db).get_internal_algorithm(algorithm_id)


@algorithms_router.post(
    "/{algorithm_id}/versions",
    response_model=AlgorithmVersionInternalResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_algorithm_version(
    algorithm_id: UUID,
    payload: AlgorithmVersionCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmVersionInternalResponse:
    return await AlgorithmService(db).create_version(
        algorithm_id,
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@versions_router.get("/{version_id}", response_model=AlgorithmVersionInternalResponse)
async def get_algorithm_version(
    version_id: UUID,
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmVersionInternalResponse:
    return await AlgorithmService(db).get_internal_version(version_id)


@versions_router.patch("/{version_id}", response_model=AlgorithmVersionInternalResponse)
async def update_algorithm_version(
    version_id: UUID,
    payload: AlgorithmVersionUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmVersionInternalResponse:
    return await AlgorithmService(db).update_version(
        version_id,
        payload,
        actor_user_id=ctx.user.id,
        ip_address=_client_ip(request),
    )


@versions_router.post(
    "/{version_id}/transition",
    response_model=AlgorithmVersionInternalResponse,
)
async def transition_algorithm_version(
    version_id: UUID,
    payload: AlgorithmVersionTransitionRequest,
    request: Request,
    ctx: AuthContext = Depends(require_roles(*INTERNAL_ALGO_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AlgorithmVersionInternalResponse:
    return await AlgorithmService(db).transition_version(
        version_id,
        payload,
        actor_user_id=ctx.user.id,
        actor_roles=ctx.roles,
        ip_address=_client_ip(request),
    )
