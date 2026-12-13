from datetime import UTC, datetime, time
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.schemas import PaginatedResponse
from app.domains.algorithms.repository import AlgorithmRepository
from app.domains.compliance.service import record_audit_event
from app.domains.market_data.repository import MarketDataRepository
from app.domains.research.cost_model import IndianCostConfig
from app.domains.research.engine import run_sma_crossover_backtest
from app.domains.research.models import BacktestRun, BacktestTrade
from app.domains.research.repository import ResearchRepository
from app.domains.research.schemas import (
    BacktestCreateRequest,
    BacktestDetailResponse,
    BacktestRunResponse,
    BacktestTradeResponse,
)


class ResearchService:
    """Service layer for executing and retrieving strategy backtests."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ResearchRepository(db)
        self.algo_repo = AlgorithmRepository(db)
        self.md_repo = MarketDataRepository(db)

    async def run_backtest(
        self,
        payload: BacktestCreateRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> BacktestDetailResponse:
        if payload.fast_period >= payload.slow_period:
            raise AppException(
                code="INVALID_BACKTEST_PARAMS",
                message="fast_period must be strictly less than slow_period",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        ver = await self.algo_repo.get_version_by_id(payload.algorithm_version_id)
        if ver is None:
            raise AppException(
                code="ALGORITHM_VERSION_NOT_FOUND",
                message="Algorithm version not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        inst = await self.md_repo.get_instrument_by_id(payload.instrument_id)
        if inst is None:
            raise AppException(
                code="INSTRUMENT_NOT_FOUND",
                message="Instrument not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        start_dt = datetime.combine(payload.start_date, time.min, tzinfo=UTC)
        end_dt = datetime.combine(payload.end_date, time.max, tzinfo=UTC)
        bars = await self.md_repo.get_ohlc_range(
            instrument_id=payload.instrument_id,
            timeframe=payload.timeframe,
            start_dt=start_dt,
            end_dt=end_dt,
        )
        if not bars:
            raise AppException(
                code="INSUFFICIENT_MARKET_DATA",
                message="No validated OHLC bars found for the requested instrument and date range",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        summary = run_sma_crossover_backtest(
            bars=bars,
            initial_capital=payload.initial_capital,
            quantity=payload.quantity,
            fast_period=payload.fast_period,
            slow_period=payload.slow_period,
            cost_config=IndianCostConfig(slippage_bps=payload.slippage_bps),
        )

        run = BacktestRun(
            algorithm_version_id=payload.algorithm_version_id,
            instrument_id=payload.instrument_id,
            timeframe=payload.timeframe,
            start_date=payload.start_date,
            end_date=payload.end_date,
            initial_capital=payload.initial_capital,
            is_out_of_sample=payload.is_out_of_sample,
            status="completed",
            parameters_snapshot={
                "quantity": payload.quantity,
                "fast_period": payload.fast_period,
                "slow_period": payload.slow_period,
                "slippage_bps": str(payload.slippage_bps),
            },
            total_trades=summary.total_trades,
            win_rate_pct=summary.win_rate_pct,
            net_return_pct=summary.net_return_pct,
            net_pnl=summary.net_pnl,
            max_drawdown_pct=summary.max_drawdown_pct,
            avg_pnl=summary.avg_pnl,
            risk_reward_ratio=summary.risk_reward_ratio,
            total_charges=summary.total_charges,
            total_slippage=summary.total_slippage,
            created_by=actor_user_id,
        )
        trade_models = [
            BacktestTrade(
                side=t.side,
                quantity=t.quantity,
                entry_time=t.entry_time,
                exit_time=t.exit_time,
                entry_price=t.entry_price,
                exit_price=t.exit_price,
                gross_pnl=t.gross_pnl,
                total_charges=t.total_charges,
                slippage_cost=t.slippage_cost,
                net_pnl=t.net_pnl,
            )
            for t in summary.trades
        ]
        await self.repo.create_backtest_run(run, trade_models)
        await record_audit_event(
            self.db,
            action="research.backtest_completed",
            resource_type="backtest_run",
            actor_user_id=actor_user_id,
            resource_id=str(run.id),
            ip_address=ip_address,
            metadata={"total_trades": summary.total_trades, "net_pnl": str(summary.net_pnl)},
        )
        await self.db.commit()

        saved = await self.repo.get_by_id(run.id)
        assert saved is not None
        return self._to_detail_response(saved)

    async def list_backtests(
        self,
        *,
        page: int,
        page_size: int,
        algorithm_version_id: UUID | None = None,
    ) -> PaginatedResponse[BacktestRunResponse]:
        items, total = await self.repo.list_runs(
            page=page,
            page_size=page_size,
            algorithm_version_id=algorithm_version_id,
        )
        return PaginatedResponse[BacktestRunResponse](
            items=[self._to_run_response(r) for r in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_backtest(self, backtest_id: UUID) -> BacktestDetailResponse:
        run = await self.repo.get_by_id(backtest_id)
        if run is None:
            raise AppException(
                code="BACKTEST_NOT_FOUND",
                message="Backtest run not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._to_detail_response(run)

    @staticmethod
    def _to_run_response(run: BacktestRun) -> BacktestRunResponse:
        return BacktestRunResponse(
            id=run.id,
            algorithm_version_id=run.algorithm_version_id,
            instrument_id=run.instrument_id,
            timeframe=run.timeframe,
            start_date=run.start_date,
            end_date=run.end_date,
            initial_capital=run.initial_capital,
            is_out_of_sample=run.is_out_of_sample,
            status=run.status,
            parameters_snapshot=run.parameters_snapshot,
            total_trades=run.total_trades,
            win_rate_pct=run.win_rate_pct,
            net_return_pct=run.net_return_pct,
            net_pnl=run.net_pnl,
            max_drawdown_pct=run.max_drawdown_pct,
            avg_pnl=run.avg_pnl,
            risk_reward_ratio=run.risk_reward_ratio,
            total_charges=run.total_charges,
            total_slippage=run.total_slippage,
            created_at=run.created_at,
        )

    @classmethod
    def _to_detail_response(cls, run: BacktestRun) -> BacktestDetailResponse:
        base = cls._to_run_response(run)
        return BacktestDetailResponse(
            **base.model_dump(),
            trades=[
                BacktestTradeResponse(
                    id=t.id,
                    side=t.side,
                    quantity=t.quantity,
                    entry_time=t.entry_time,
                    exit_time=t.exit_time,
                    entry_price=t.entry_price,
                    exit_price=t.exit_price,
                    gross_pnl=t.gross_pnl,
                    total_charges=t.total_charges,
                    slippage_cost=t.slippage_cost,
                    net_pnl=t.net_pnl,
                )
                for t in run.trades
            ],
        )
