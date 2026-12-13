from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domains.research.models import BacktestRun, BacktestTrade


class ResearchRepository:
    """Data-access layer for backtest runs and simulated trades."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_backtest_run(
        self, run: BacktestRun, trades: list[BacktestTrade]
    ) -> BacktestRun:
        self.db.add(run)
        await self.db.flush()
        for trade in trades:
            trade.backtest_run_id = run.id
            self.db.add(trade)
        await self.db.flush()
        return run

    async def get_by_id(self, backtest_id: UUID) -> BacktestRun | None:
        stmt = (
            select(BacktestRun)
            .options(selectinload(BacktestRun.trades))
            .where(BacktestRun.id == backtest_id)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_runs(
        self,
        *,
        page: int,
        page_size: int,
        algorithm_version_id: UUID | None = None,
    ) -> tuple[list[BacktestRun], int]:
        filters = []
        if algorithm_version_id:
            filters.append(BacktestRun.algorithm_version_id == algorithm_version_id)

        total = int(
            (await self.db.execute(select(func.count(BacktestRun.id)).where(*filters))).scalar_one()
        )
        stmt = (
            select(BacktestRun)
            .where(*filters)
            .order_by(BacktestRun.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total
