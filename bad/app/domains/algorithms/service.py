from datetime import UTC, datetime
from uuid import UUID

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.schemas import PaginatedResponse
from app.domains.algorithms.models import (
    Algorithm,
    AlgorithmConfiguration,
    AlgorithmLifecycleEvent,
    AlgorithmVersion,
)
from app.domains.algorithms.repository import AlgorithmRepository
from app.domains.algorithms.schemas import (
    AlgorithmCreateRequest,
    AlgorithmInternalResponse,
    AlgorithmSubscriptionResponse,
    AlgorithmVersionCreateRequest,
    AlgorithmVersionInternalResponse,
    AlgorithmVersionTransitionRequest,
    AlgorithmVersionUpdateRequest,
    BacktestTradeItemResponse,
    CustomerAlgorithmResponse,
    CustomerBacktestCurveResponse,
    CustomerBacktestSummaryResponse,
    EquityCurvePointResponse,
)
from app.domains.compliance.service import record_audit_event

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "development": {"backtesting"},
    "backtesting": {"validation", "development"},
    "validation": {"paper_trading", "development"},
    "paper_trading": {"internal_approval", "validation"},
    "internal_approval": {"production_deployment", "validation"},
    "production_deployment": {"performance_monitoring", "retired"},
    "performance_monitoring": {"retired"},
    "retired": set(),
}

APPROVAL_ROLES = frozenset({"admin", "super_admin", "risk_officer"})


class AlgorithmService:
    """Business logic for proprietary algorithm management and version control."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AlgorithmRepository(db)

    async def list_customer_algorithms(
        self,
        *,
        page: int,
        page_size: int,
        exchange: str | None = None,
        instrument_category: str | None = None,
        risk_classification: str | None = None,
    ) -> PaginatedResponse[CustomerAlgorithmResponse]:
        items, total = await self.repo.list_published(
            page=page,
            page_size=page_size,
            exchange=exchange,
            instrument_category=instrument_category,
            risk_classification=risk_classification,
        )
        return PaginatedResponse[CustomerAlgorithmResponse](
            items=[self._to_customer_response(a) for a in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_customer_algorithm(self, algorithm_id: UUID) -> CustomerAlgorithmResponse:
        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None or not algo.is_published:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._to_customer_response(algo)

    async def get_customer_backtest_summary(
        self, algorithm_id: UUID
    ) -> CustomerBacktestSummaryResponse:
        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmVersion
        from app.domains.research.models import BacktestRun

        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None or not algo.is_published:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        stmt = (
            select(BacktestRun, AlgorithmVersion.version)
            .join(AlgorithmVersion, BacktestRun.algorithm_version_id == AlgorithmVersion.id)
            .where(
                AlgorithmVersion.algorithm_id == algorithm_id,
                BacktestRun.status == "completed",
            )
            .order_by(BacktestRun.created_at.desc())
            .limit(1)
        )
        row = (await self.db.execute(stmt)).first()
        if row is None:
            raise AppException(
                code="BACKTEST_NOT_FOUND",
                message="No verified backtest summary is available for this algorithm yet",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        run, version_tag = row
        return CustomerBacktestSummaryResponse(
            backtest_id=run.id,
            algorithm_id=algorithm_id,
            version=version_tag,
            timeframe=run.timeframe,
            start_date=run.start_date.isoformat(),
            end_date=run.end_date.isoformat(),
            initial_capital=run.initial_capital,
            total_trades=run.total_trades,
            win_rate_pct=run.win_rate_pct,
            net_return_pct=run.net_return_pct,
            net_pnl=run.net_pnl,
            max_drawdown_pct=run.max_drawdown_pct,
            avg_pnl=run.avg_pnl,
            risk_reward_ratio=run.risk_reward_ratio,
            is_out_of_sample=run.is_out_of_sample,
            disclaimer=(
                "Historical simulation only. Past backtested performance does not guarantee "
                "future live trading returns."
            ),
        )

    async def get_customer_backtest_equity_curve(
        self, algorithm_id: UUID
    ) -> CustomerBacktestCurveResponse:
        from collections import defaultdict
        from decimal import ROUND_HALF_UP, Decimal

        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmVersion
        from app.domains.research.models import BacktestRun, BacktestTrade

        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None or not algo.is_published:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        stmt = (
            select(BacktestRun, AlgorithmVersion.version)
            .join(AlgorithmVersion, BacktestRun.algorithm_version_id == AlgorithmVersion.id)
            .where(
                AlgorithmVersion.algorithm_id == algorithm_id,
                BacktestRun.status == "completed",
            )
            .order_by(BacktestRun.created_at.desc())
            .limit(1)
        )
        row = (await self.db.execute(stmt)).first()
        if row is None:
            raise AppException(
                code="BACKTEST_NOT_FOUND",
                message="No verified backtest curve is available for this algorithm yet",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        run, version_tag = row

        trades_stmt = (
            select(BacktestTrade)
            .where(BacktestTrade.backtest_run_id == run.id)
            .order_by(BacktestTrade.exit_time.asc())
        )
        trades = (await self.db.execute(trades_stmt)).scalars().all()

        bucket_pnl_map: dict[int, Decimal] = defaultdict(lambda: Decimal("0.00"))
        for trade in trades:
            for ts_val, pnl_val in (
                (trade.entry_time, Decimal("0.00")),
                (trade.exit_time, trade.net_pnl),
            ):
                floored_min = (ts_val.minute // 5) * 5
                bucket_dt = ts_val.replace(minute=floored_min, second=0, microsecond=0)
                bucket_pnl_map[int(bucket_dt.timestamp())] += pnl_val

        equity = run.initial_capital
        peak = run.initial_capital
        points: list[EquityCurvePointResponse] = []

        start_dt = datetime.combine(run.start_date, datetime.min.time(), tzinfo=UTC)
        start_ts = int(start_dt.timestamp())
        if start_ts not in bucket_pnl_map:
            points.append(
                EquityCurvePointResponse(
                    time=str(start_ts),
                    equity=equity.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                    drawdown_pct=Decimal("0.00"),
                    daily_pnl=Decimal("0.00"),
                )
            )

        for ts_key in sorted(bucket_pnl_map.keys()):
            bar_pnl = bucket_pnl_map[ts_key]
            equity += bar_pnl
            peak = max(peak, equity)
            dd_pct = (
                ((equity - peak) / peak * Decimal(100)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                if peak > 0
                else Decimal("0.00")
            )
            points.append(
                EquityCurvePointResponse(
                    time=str(ts_key),
                    equity=equity.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                    drawdown_pct=dd_pct,
                    daily_pnl=bar_pnl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
                )
            )

        return CustomerBacktestCurveResponse(
            backtest_id=run.id,
            algorithm_id=algorithm_id,
            version=version_tag,
            start_date=run.start_date.isoformat(),
            end_date=run.end_date.isoformat(),
            initial_capital=run.initial_capital,
            points=points,
            disclaimer=(
                "Historical simulation only. Past backtested performance does not guarantee "
                "future live trading returns."
            ),
        )

    async def get_customer_backtest_trades(
        self, algorithm_id: UUID
    ) -> list[BacktestTradeItemResponse]:
        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmVersion
        from app.domains.research.models import BacktestRun, BacktestTrade

        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None or not algo.is_published:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        stmt = (
            select(BacktestRun.id)
            .join(AlgorithmVersion, BacktestRun.algorithm_version_id == AlgorithmVersion.id)
            .where(
                AlgorithmVersion.algorithm_id == algorithm_id,
                BacktestRun.status == "completed",
            )
            .order_by(BacktestRun.created_at.desc())
            .limit(1)
        )
        run_id = (await self.db.execute(stmt)).scalar_one_or_none()
        if run_id is None:
            raise AppException(
                code="BACKTEST_NOT_FOUND",
                message="No verified backtest trades are available for this algorithm yet",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        trades_stmt = (
            select(BacktestTrade)
            .where(BacktestTrade.backtest_run_id == run_id)
            .order_by(BacktestTrade.entry_time.desc())
        )
        trades = (await self.db.execute(trades_stmt)).scalars().all()
        return [
            BacktestTradeItemResponse(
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
            for t in trades
        ]

    async def list_my_subscriptions(self, user_id: UUID) -> list[AlgorithmSubscriptionResponse]:
        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmSubscription

        rows = (
            await self.db.execute(
                select(AlgorithmSubscription).where(
                    AlgorithmSubscription.user_id == user_id,
                    AlgorithmSubscription.is_active.is_(True),
                )
            )
        ).scalars().all()
        return [
            AlgorithmSubscriptionResponse(
                id=r.id,
                user_id=r.user_id,
                algorithm_id=r.algorithm_id,
                is_active=r.is_active,
                lot_multiplier=r.lot_multiplier,
            )
            for r in rows
        ]

    async def subscribe_algorithm(
        self, user_id: UUID, algorithm_id: UUID
    ) -> AlgorithmSubscriptionResponse:
        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmSubscription

        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None or not algo.is_published:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        sub = (
            await self.db.execute(
                select(AlgorithmSubscription).where(
                    AlgorithmSubscription.user_id == user_id,
                    AlgorithmSubscription.algorithm_id == algorithm_id,
                )
            )
        ).scalar_one_or_none()
        if sub is None:
            sub = AlgorithmSubscription(
                user_id=user_id,
                algorithm_id=algorithm_id,
                is_active=True,
                lot_multiplier=1,
            )
            self.db.add(sub)
        else:
            sub.is_active = True
        await self.db.commit()
        await self.db.refresh(sub)
        return AlgorithmSubscriptionResponse(
            id=sub.id,
            user_id=sub.user_id,
            algorithm_id=sub.algorithm_id,
            is_active=sub.is_active,
            lot_multiplier=sub.lot_multiplier,
        )

    async def unsubscribe_algorithm(self, user_id: UUID, algorithm_id: UUID) -> None:
        from sqlalchemy import select

        from app.domains.algorithms.models import AlgorithmSubscription

        sub = (
            await self.db.execute(
                select(AlgorithmSubscription).where(
                    AlgorithmSubscription.user_id == user_id,
                    AlgorithmSubscription.algorithm_id == algorithm_id,
                )
            )
        ).scalar_one_or_none()
        if sub is not None:
            sub.is_active = False
            await self.db.commit()

    async def create_algorithm(
        self,
        payload: AlgorithmCreateRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> AlgorithmInternalResponse:
        code = payload.code.upper()
        if await self.repo.get_by_code(code) is not None:
            raise AppException(
                code="ALGORITHM_CODE_EXISTS",
                message="An algorithm with this code already exists",
                status_code=status.HTTP_409_CONFLICT,
            )

        algo = Algorithm(
            code=code,
            name=payload.name,
            description=payload.description,
            instrument_category=payload.instrument_category,
            exchange=payload.exchange,
            trading_style=payload.trading_style,
            risk_classification=payload.risk_classification,
            capital_requirement=payload.capital_requirement,
            supported_timeframe=payload.supported_timeframe,
            is_published=payload.is_published,
            created_by=actor_user_id,
        )
        await self.repo.create_algorithm(algo)
        await record_audit_event(
            self.db,
            action="algorithm.created",
            resource_type="algorithm",
            actor_user_id=actor_user_id,
            resource_id=str(algo.id),
            ip_address=ip_address,
            metadata={"code": code},
        )
        await self.db.commit()
        await self.db.refresh(algo)
        return self._to_internal_algo_response(algo)

    async def get_internal_algorithm(self, algorithm_id: UUID) -> AlgorithmInternalResponse:
        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._to_internal_algo_response(algo)

    async def create_version(
        self,
        algorithm_id: UUID,
        payload: AlgorithmVersionCreateRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> AlgorithmVersionInternalResponse:
        algo = await self.repo.get_by_id(algorithm_id)
        if algo is None:
            raise AppException(
                code="ALGORITHM_NOT_FOUND",
                message="Algorithm not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if await self.repo.get_version_by_algo_and_tag(algorithm_id, payload.version) is not None:
            raise AppException(
                code="ALGORITHM_VERSION_EXISTS",
                message="This version tag already exists for the algorithm",
                status_code=status.HTTP_409_CONFLICT,
            )

        ver = AlgorithmVersion(
            algorithm_id=algorithm_id,
            version=payload.version,
            entry_conditions=payload.entry_conditions,
            exit_conditions=payload.exit_conditions,
            stop_loss_rules=payload.stop_loss_rules,
            target_rules=payload.target_rules,
            position_sizing_rules=payload.position_sizing_rules,
            strategy_module_ref=payload.strategy_module_ref,
            created_by=actor_user_id,
        )
        config = AlgorithmConfiguration(
            parameters_json=payload.parameters_json,
            notes=payload.notes,
        )
        event = AlgorithmLifecycleEvent(
            from_stage="none",
            to_stage="development",
            actor_user_id=actor_user_id,
            comment="Initial version created",
        )
        await self.repo.create_version(ver, config, event)
        await record_audit_event(
            self.db,
            action="algorithm_version.created",
            resource_type="algorithm_version",
            actor_user_id=actor_user_id,
            resource_id=str(ver.id),
            ip_address=ip_address,
            metadata={"algorithm_id": str(algorithm_id), "version": payload.version},
        )
        await self.db.commit()
        await self.db.refresh(ver)
        return self._to_internal_version_response(ver)

    async def get_internal_version(self, version_id: UUID) -> AlgorithmVersionInternalResponse:
        ver = await self.repo.get_version_by_id(version_id)
        if ver is None:
            raise AppException(
                code="ALGORITHM_VERSION_NOT_FOUND",
                message="Algorithm version not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._to_internal_version_response(ver)

    async def update_version(
        self,
        version_id: UUID,
        payload: AlgorithmVersionUpdateRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> AlgorithmVersionInternalResponse:
        ver = await self.repo.get_version_by_id(version_id)
        if ver is None:
            raise AppException(
                code="ALGORITHM_VERSION_NOT_FOUND",
                message="Algorithm version not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if ver.is_locked:
            raise AppException(
                code="VERSION_LOCKED",
                message="Approved or production algorithm versions are immutable; create a new version instead",
                status_code=status.HTTP_409_CONFLICT,
            )

        for field in (
            "entry_conditions",
            "exit_conditions",
            "stop_loss_rules",
            "target_rules",
            "position_sizing_rules",
        ):
            val = getattr(payload, field)
            if val is not None:
                setattr(ver, field, val)

        if ver.configuration is not None:
            if payload.parameters_json is not None:
                ver.configuration.parameters_json = payload.parameters_json
            if payload.notes is not None:
                ver.configuration.notes = payload.notes

        await record_audit_event(
            self.db,
            action="algorithm_version.updated",
            resource_type="algorithm_version",
            actor_user_id=actor_user_id,
            resource_id=str(ver.id),
            ip_address=ip_address,
        )
        await self.db.commit()
        await self.db.refresh(ver)
        return self._to_internal_version_response(ver)

    async def transition_version(
        self,
        version_id: UUID,
        payload: AlgorithmVersionTransitionRequest,
        *,
        actor_user_id: UUID,
        actor_roles: set[str],
        ip_address: str | None = None,
    ) -> AlgorithmVersionInternalResponse:
        ver = await self.repo.get_version_by_id(version_id)
        if ver is None:
            raise AppException(
                code="ALGORITHM_VERSION_NOT_FOUND",
                message="Algorithm version not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        current = ver.lifecycle_stage
        target = payload.to_stage
        if target not in ALLOWED_TRANSITIONS.get(current, set()):
            raise AppException(
                code="INVALID_LIFECYCLE_TRANSITION",
                message=f"Cannot transition from '{current}' to '{target}'",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        if target in {"internal_approval", "production_deployment"} and not actor_roles.intersection(
            APPROVAL_ROLES
        ):
            raise AppException(
                code="FORBIDDEN",
                message="Approval or production deployment requires risk_officer or admin role",
                status_code=status.HTTP_403_FORBIDDEN,
            )

        ver.lifecycle_stage = target
        self._sync_status_fields(ver, target, actor_user_id)

        self.db.add(
            AlgorithmLifecycleEvent(
                algorithm_version_id=ver.id,
                from_stage=current,
                to_stage=target,
                actor_user_id=actor_user_id,
                comment=payload.comment,
            )
        )
        await record_audit_event(
            self.db,
            action="algorithm_version.lifecycle_transition",
            resource_type="algorithm_version",
            actor_user_id=actor_user_id,
            resource_id=str(ver.id),
            ip_address=ip_address,
            metadata={"from": current, "to": target},
        )
        await self.db.commit()
        await self.db.refresh(ver)
        return self._to_internal_version_response(ver)

    @staticmethod
    def _sync_status_fields(ver: AlgorithmVersion, stage: str, actor_user_id: UUID) -> None:
        if stage in {"backtesting", "validation", "paper_trading"}:
            ver.development_status = "ready"
            ver.testing_status = stage
        elif stage == "internal_approval":
            ver.testing_status = "passed"
            ver.approval_status = "approved"
            ver.is_locked = True
            ver.approved_by = actor_user_id
            ver.approved_at = datetime.now(UTC)
        elif stage in {"production_deployment", "performance_monitoring"}:
            ver.approval_status = "approved"
            ver.production_status = "active"
            ver.is_locked = True
        elif stage == "retired":
            ver.production_status = "retired"
            ver.is_locked = True

    @staticmethod
    def _to_customer_response(algo: Algorithm) -> CustomerAlgorithmResponse:
        return CustomerAlgorithmResponse(
            id=algo.id,
            code=algo.code,
            name=algo.name,
            description=algo.description,
            instrument_category=algo.instrument_category,
            exchange=algo.exchange,
            trading_style=algo.trading_style,
            risk_classification=algo.risk_classification,
            capital_requirement=algo.capital_requirement,
            supported_timeframe=algo.supported_timeframe,
        )

    @staticmethod
    def _to_internal_algo_response(algo: Algorithm) -> AlgorithmInternalResponse:
        return AlgorithmInternalResponse(
            id=algo.id,
            code=algo.code,
            name=algo.name,
            description=algo.description,
            instrument_category=algo.instrument_category,
            exchange=algo.exchange,
            trading_style=algo.trading_style,
            risk_classification=algo.risk_classification,
            capital_requirement=algo.capital_requirement,
            supported_timeframe=algo.supported_timeframe,
            is_published=algo.is_published,
            created_by=algo.created_by,
            created_at=algo.created_at,
            updated_at=algo.updated_at,
        )

    @staticmethod
    def _to_internal_version_response(ver: AlgorithmVersion) -> AlgorithmVersionInternalResponse:
        return AlgorithmVersionInternalResponse(
            id=ver.id,
            algorithm_id=ver.algorithm_id,
            version=ver.version,
            entry_conditions=ver.entry_conditions,
            exit_conditions=ver.exit_conditions,
            stop_loss_rules=ver.stop_loss_rules,
            target_rules=ver.target_rules,
            position_sizing_rules=ver.position_sizing_rules,
            development_status=ver.development_status,
            testing_status=ver.testing_status,
            approval_status=ver.approval_status,
            production_status=ver.production_status,
            lifecycle_stage=ver.lifecycle_stage,
            strategy_module_ref=ver.strategy_module_ref,
            is_locked=ver.is_locked,
            parameters_json=ver.configuration.parameters_json if ver.configuration else {},
            notes=ver.configuration.notes if ver.configuration else None,
            created_by=ver.created_by,
            approved_by=ver.approved_by,
            approved_at=ver.approved_at,
            created_at=ver.created_at,
            updated_at=ver.updated_at,
        )
