from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.execution.models import ExecutionLog, Order, Position, Trade, TradingSignal


class ExecutionRepository:
    """Data-access layer for signals, orders, positions, trades, and execution logs."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_signal(self, signal: TradingSignal) -> TradingSignal:
        self.db.add(signal)
        await self.db.flush()
        return signal

    async def get_order_by_id(self, order_id: UUID) -> Order | None:
        stmt = select(Order).where(Order.id == order_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_order_by_broker_order_id(self, broker_order_id: str) -> Order | None:
        stmt = select(Order).where(Order.broker_order_id == broker_order_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_order_by_idempotency_key(self, idempotency_key: str) -> Order | None:
        stmt = select(Order).where(Order.idempotency_key == idempotency_key)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_order(self, order: Order) -> Order:
        self.db.add(order)
        await self.db.flush()
        return order

    async def count_open_positions(self, user_id: UUID) -> int:
        stmt = select(func.count(Position.id)).where(
            Position.user_id == user_id,
            Position.status == "open",
        )
        return int((await self.db.execute(stmt)).scalar_one())

    async def get_open_position(
        self,
        *,
        user_id: UUID,
        algorithm_version_id: UUID,
        instrument_id: UUID,
        execution_mode: str,
    ) -> Position | None:
        stmt = select(Position).where(
            Position.user_id == user_id,
            Position.algorithm_version_id == algorithm_version_id,
            Position.instrument_id == instrument_id,
            Position.execution_mode == execution_mode,
            Position.status == "open",
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_orders_for_user(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> tuple[list[Order], int]:
        total = int(
            (
                await self.db.execute(select(func.count(Order.id)).where(Order.user_id == user_id))
            ).scalar_one()
        )
        stmt = (
            select(Order)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def list_positions_for_user(
        self, *, user_id: UUID, page: int, page_size: int, status_filter: str | None = None
    ) -> tuple[list[Position], int]:
        filters = [Position.user_id == user_id]
        if status_filter:
            filters.append(Position.status == status_filter)
        total = int(
            (await self.db.execute(select(func.count(Position.id)).where(*filters))).scalar_one()
        )
        stmt = (
            select(Position)
            .where(*filters)
            .order_by(Position.updated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def add_trade(self, trade: Trade) -> Trade:
        self.db.add(trade)
        await self.db.flush()
        return trade

    async def add_execution_log(
        self, order_id: UUID, event_type: str, details: dict | None = None
    ) -> ExecutionLog:
        log = ExecutionLog(order_id=order_id, event_type=event_type, details_json=details)
        self.db.add(log)
        await self.db.flush()
        return log
