from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.schemas import PaginatedResponse
from app.domains.auth.dependencies import AuthContext, get_auth_context
from app.domains.execution.schemas import OrderResponse, PositionResponse
from app.domains.execution.service import ExecutionQueryService

orders_router = APIRouter()
positions_router = APIRouter()


@orders_router.get("/", response_model=PaginatedResponse[OrderResponse])
async def list_my_orders(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[OrderResponse]:
    return await ExecutionQueryService(db).list_my_orders(
        user_id=ctx.user.id, page=page, page_size=page_size
    )


@orders_router.get("/{order_id}", response_model=OrderResponse)
async def get_my_order(
    order_id: UUID,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> OrderResponse:
    return await ExecutionQueryService(db).get_my_order(
        user_id=ctx.user.id, order_id=order_id
    )


@positions_router.get("/", response_model=PaginatedResponse[PositionResponse])
async def list_my_positions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: str | None = Query(default=None),
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[PositionResponse]:
    return await ExecutionQueryService(db).list_my_positions(
        user_id=ctx.user.id,
        page=page,
        page_size=page_size,
        status_filter=status_filter,
    )
