from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import status
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.redis import get_redis_client
from app.core.schemas import PaginatedResponse
from app.domains.compliance.service import record_audit_event
from app.domains.risk.models import KillSwitchState, RiskEvaluationLog, RiskLimitConfig
from app.domains.risk.repository import RiskRepository
from app.domains.risk.schemas import (
    KillSwitchRequest,
    KillSwitchResponse,
    RiskEvaluationResponse,
    RiskLimitCreateRequest,
    RiskLimitResponse,
)


def _kill_switch_redis_key(scope_type: str, scope_id: UUID | None) -> str:
    return f"kill_switch:{scope_type}:{scope_id or 'all'}"


@dataclass(frozen=True, slots=True)
class OrderRiskContext:
    """Inputs evaluated by the centralized RiskEngine before any order is sent."""

    user_id: UUID
    algorithm_id: UUID
    algorithm_version_id: UUID
    instrument_id: UUID
    exchange: str
    instrument_category: str
    signal_id: str
    idempotency_key: str
    quantity: int
    order_capital: Decimal
    current_open_positions: int = 0
    current_daily_loss: Decimal = Decimal(0)
    current_drawdown_pct: Decimal = Decimal(0)
    is_market_data_valid: bool = True
    is_session_open: bool = True
    is_closing_order: bool = False


@dataclass(frozen=True, slots=True)
class RiskDecision:
    approved: bool
    reason: str | None = None


class RiskEngine:
    """Centralized, non-bypassable risk gate for all trading signals and order intents."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RiskRepository(db)

    async def evaluate_order_intent(self, ctx: OrderRiskContext) -> RiskDecision:
        reason = await self._run_checks(ctx)
        decision = "approved" if reason is None else "rejected"
        await self.repo.record_evaluation(
            RiskEvaluationLog(
                user_id=ctx.user_id,
                algorithm_version_id=ctx.algorithm_version_id,
                instrument_id=ctx.instrument_id,
                signal_id=ctx.signal_id,
                idempotency_key=ctx.idempotency_key,
                decision=decision,
                rejection_reason=reason,
            )
        )
        await self.db.flush()
        return RiskDecision(approved=(reason is None), reason=reason)

    async def _run_checks(self, ctx: OrderRiskContext) -> str | None:
        # 1. Emergency kill switches (global, algorithm, customer)
        for scope_type, scope_id in (
            ("global", None),
            ("algorithm", ctx.algorithm_id),
            ("customer", ctx.user_id),
        ):
            if await self._is_halted(scope_type, scope_id):
                return f"Emergency kill switch active for {scope_type}"

        # 2. Market data & trading session validity
        if not ctx.is_market_data_valid:
            return "Market data validation failed or data is stale"
        if not ctx.is_session_open:
            return "Exchange trading session is closed"

        # 3. Effective risk limit configuration
        limit = await self.repo.get_effective_limit(
            user_id=ctx.user_id,
            algorithm_version_id=ctx.algorithm_version_id,
        )
        if limit is None:
            return "No active centralized risk limit configured"

        # 4. Exchange & instrument restrictions
        if ctx.exchange not in limit.allowed_exchanges:
            return f"Exchange '{ctx.exchange}' is not permitted by risk limits"
        if ctx.instrument_category not in limit.allowed_instrument_categories:
            return f"Instrument category '{ctx.instrument_category}' is not permitted"

        # 5. Order quantity & capital allocation
        if ctx.quantity <= 0 or ctx.quantity > limit.max_order_quantity:
            return (
                f"Order quantity {ctx.quantity} exceeds max_order_quantity "
                f"({limit.max_order_quantity})"
            )
        if ctx.order_capital > limit.max_capital_allocation:
            return (
                f"Order capital {ctx.order_capital} exceeds max_capital_allocation "
                f"({limit.max_capital_allocation})"
            )

        # 6. Open positions, daily loss & drawdown (skip open-position cap on closing exits)
        if not ctx.is_closing_order and ctx.current_open_positions >= limit.max_open_positions:
            return (
                f"Open positions ({ctx.current_open_positions}) reached max_open_positions "
                f"({limit.max_open_positions})"
            )
        if ctx.current_daily_loss >= limit.max_daily_loss and limit.max_daily_loss > 0:
            return (
                f"Daily loss ({ctx.current_daily_loss}) reached max_daily_loss "
                f"({limit.max_daily_loss})"
            )
        if ctx.current_drawdown_pct >= limit.max_drawdown_pct:
            return (
                f"Strategy drawdown ({ctx.current_drawdown_pct}%) reached max_drawdown_pct "
                f"({limit.max_drawdown_pct}%)"
            )

        # 7. Duplicate order protection via Redis atomic SETNX
        if not await self._acquire_idempotency_lock(ctx.idempotency_key):
            return f"Duplicate order blocked for idempotency_key '{ctx.idempotency_key}'"

        return None

    async def _is_halted(self, scope_type: str, scope_id: UUID | None) -> bool:
        key = _kill_switch_redis_key(scope_type, scope_id)
        try:
            redis = get_redis_client()
            cached = await redis.get(key)
            if cached == "1":
                return True
            if cached == "0":
                return False
        except (RedisError, OSError):
            pass
        row = await self.repo.get_active_kill_switch(scope_type, scope_id)
        return row is not None

    @staticmethod
    async def _acquire_idempotency_lock(idempotency_key: str, ttl_seconds: int = 300) -> bool:
        try:
            redis = get_redis_client()
            acquired = await redis.set(
                f"risk:idem:{idempotency_key}",
                "1",
                ex=ttl_seconds,
                nx=True,
            )
            return bool(acquired)
        except (RedisError, OSError):
            return True


class RiskAdminService:
    """Admin/risk-officer service for configuring risk limits and emergency kill switches."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = RiskRepository(db)

    async def create_limit(
        self,
        payload: RiskLimitCreateRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> RiskLimitResponse:
        if payload.scope_type == "global" and payload.scope_id is not None:
            raise AppException(
                code="INVALID_RISK_SCOPE",
                message="Global risk limit must not specify scope_id",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        if payload.scope_type != "global" and payload.scope_id is None:
            raise AppException(
                code="INVALID_RISK_SCOPE",
                message=f"Scope '{payload.scope_type}' requires scope_id",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        await self.repo.deactivate_limits_for_scope(payload.scope_type, payload.scope_id)
        limit = RiskLimitConfig(
            scope_type=payload.scope_type,
            scope_id=payload.scope_id,
            max_capital_allocation=payload.max_capital_allocation,
            max_order_quantity=payload.max_order_quantity,
            max_open_positions=payload.max_open_positions,
            max_daily_loss=payload.max_daily_loss,
            max_drawdown_pct=payload.max_drawdown_pct,
            allowed_exchanges=payload.allowed_exchanges,
            allowed_instrument_categories=payload.allowed_instrument_categories,
            created_by=actor_user_id,
        )
        await self.repo.create_limit(limit)
        await record_audit_event(
            self.db,
            action="risk.limit_configured",
            resource_type="risk_limit",
            actor_user_id=actor_user_id,
            resource_id=str(limit.id),
            ip_address=ip_address,
            metadata={"scope_type": payload.scope_type},
        )
        await self.db.commit()
        await self.db.refresh(limit)
        return self._to_limit_response(limit)

    async def list_limits(self, *, page: int, page_size: int) -> PaginatedResponse[RiskLimitResponse]:
        items, total = await self.repo.list_limits(page=page, page_size=page_size)
        return PaginatedResponse[RiskLimitResponse](
            items=[self._to_limit_response(i) for i in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def set_kill_switch(
        self,
        payload: KillSwitchRequest,
        *,
        actor_user_id: UUID,
        ip_address: str | None = None,
    ) -> KillSwitchResponse:
        if payload.scope_type == "global" and payload.scope_id is not None:
            raise AppException(
                code="INVALID_KILL_SWITCH_SCOPE",
                message="Global kill switch must not specify scope_id",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        if payload.scope_type != "global" and payload.scope_id is None:
            raise AppException(
                code="INVALID_KILL_SWITCH_SCOPE",
                message=f"Scope '{payload.scope_type}' requires scope_id",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        existing = await self.repo.get_active_kill_switch(payload.scope_type, payload.scope_id)
        now = datetime.now(UTC)

        if payload.is_halted:
            if existing is not None:
                existing.reason = payload.reason
                record = existing
            else:
                record = KillSwitchState(
                    scope_type=payload.scope_type,
                    scope_id=payload.scope_id,
                    is_halted=True,
                    reason=payload.reason,
                    triggered_by=actor_user_id,
                )
                self.db.add(record)
                await self.db.flush()
        else:
            if existing is not None:
                existing.is_halted = False
                existing.cleared_at = now
                existing.reason = payload.reason
                record = existing
            else:
                record = KillSwitchState(
                    scope_type=payload.scope_type,
                    scope_id=payload.scope_id,
                    is_halted=False,
                    reason=payload.reason,
                    triggered_by=actor_user_id,
                    cleared_at=now,
                )
                self.db.add(record)
                await self.db.flush()

        # Sync to Redis for sub-millisecond worker checks
        try:
            redis = get_redis_client()
            await redis.set(
                _kill_switch_redis_key(payload.scope_type, payload.scope_id),
                "1" if payload.is_halted else "0",
            )
        except (RedisError, OSError):
            pass

        await record_audit_event(
            self.db,
            action="risk.kill_switch_updated",
            resource_type="kill_switch",
            actor_user_id=actor_user_id,
            resource_id=str(record.id),
            ip_address=ip_address,
            metadata={"scope_type": payload.scope_type, "is_halted": payload.is_halted},
        )
        await self.db.commit()
        await self.db.refresh(record)
        return KillSwitchResponse(
            id=record.id,
            scope_type=record.scope_type,
            scope_id=record.scope_id,
            is_halted=record.is_halted,
            reason=record.reason,
            triggered_by=record.triggered_by,
            triggered_at=record.triggered_at,
            cleared_at=record.cleared_at,
        )

    async def list_kill_switches(self) -> list[KillSwitchResponse]:
        rows = await self.repo.list_kill_switches()
        return [
            KillSwitchResponse(
                id=r.id,
                scope_type=r.scope_type,
                scope_id=r.scope_id,
                is_halted=r.is_halted,
                reason=r.reason,
                triggered_by=r.triggered_by,
                triggered_at=r.triggered_at,
                cleared_at=r.cleared_at,
            )
            for r in rows
        ]

    async def list_evaluations(
        self, *, page: int, page_size: int
    ) -> PaginatedResponse[RiskEvaluationResponse]:
        items, total = await self.repo.list_evaluations(page=page, page_size=page_size)
        return PaginatedResponse[RiskEvaluationResponse](
            items=[
                RiskEvaluationResponse(
                    id=i.id,
                    user_id=i.user_id,
                    algorithm_version_id=i.algorithm_version_id,
                    instrument_id=i.instrument_id,
                    signal_id=i.signal_id,
                    idempotency_key=i.idempotency_key,
                    decision=i.decision,
                    rejection_reason=i.rejection_reason,
                    evaluated_at=i.evaluated_at,
                )
                for i in items
            ],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def _to_limit_response(limit: RiskLimitConfig) -> RiskLimitResponse:
        return RiskLimitResponse(
            id=limit.id,
            scope_type=limit.scope_type,
            scope_id=limit.scope_id,
            max_capital_allocation=limit.max_capital_allocation,
            max_order_quantity=limit.max_order_quantity,
            max_open_positions=limit.max_open_positions,
            max_daily_loss=limit.max_daily_loss,
            max_drawdown_pct=limit.max_drawdown_pct,
            allowed_exchanges=limit.allowed_exchanges,
            allowed_instrument_categories=limit.allowed_instrument_categories,
            is_active=limit.is_active,
            created_at=limit.created_at,
        )
