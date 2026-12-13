from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.risk.models import KillSwitchState, RiskEvaluationLog, RiskLimitConfig


class RiskRepository:
    """Data-access layer for centralized risk limits, kill switches, and evaluations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def deactivate_limits_for_scope(
        self, scope_type: str, scope_id: UUID | None
    ) -> None:
        stmt = select(RiskLimitConfig).where(
            RiskLimitConfig.scope_type == scope_type,
            RiskLimitConfig.scope_id == scope_id,
            RiskLimitConfig.is_active.is_(True),
        )
        rows = (await self.db.execute(stmt)).scalars().all()
        for row in rows:
            row.is_active = False
        await self.db.flush()

    async def create_limit(self, limit: RiskLimitConfig) -> RiskLimitConfig:
        self.db.add(limit)
        await self.db.flush()
        return limit

    async def get_effective_limit(
        self, *, user_id: UUID, algorithm_version_id: UUID
    ) -> RiskLimitConfig | None:
        for scope_type, scope_id in (
            ("customer", user_id),
            ("algorithm_version", algorithm_version_id),
            ("global", None),
        ):
            stmt = (
                select(RiskLimitConfig)
                .where(
                    RiskLimitConfig.scope_type == scope_type,
                    RiskLimitConfig.scope_id == scope_id,
                    RiskLimitConfig.is_active.is_(True),
                )
                .order_by(RiskLimitConfig.created_at.desc())
                .limit(1)
            )
            row = (await self.db.execute(stmt)).scalar_one_or_none()
            if row is not None:
                return row
        return None

    async def list_limits(self, *, page: int, page_size: int) -> tuple[list[RiskLimitConfig], int]:
        total = int(
            (await self.db.execute(select(func.count(RiskLimitConfig.id)))).scalar_one()
        )
        stmt = (
            select(RiskLimitConfig)
            .order_by(RiskLimitConfig.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def get_active_kill_switch(
        self, scope_type: str, scope_id: UUID | None
    ) -> KillSwitchState | None:
        stmt = (
            select(KillSwitchState)
            .where(
                KillSwitchState.scope_type == scope_type,
                KillSwitchState.scope_id == scope_id,
                KillSwitchState.is_halted.is_(True),
            )
            .order_by(KillSwitchState.triggered_at.desc())
            .limit(1)
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_kill_switches(self) -> list[KillSwitchState]:
        stmt = select(KillSwitchState).order_by(KillSwitchState.triggered_at.desc()).limit(100)
        return list((await self.db.execute(stmt)).scalars().all())

    async def record_evaluation(self, log: RiskEvaluationLog) -> RiskEvaluationLog:
        self.db.add(log)
        await self.db.flush()
        return log

    async def list_evaluations(
        self, *, page: int, page_size: int
    ) -> tuple[list[RiskEvaluationLog], int]:
        total = int(
            (await self.db.execute(select(func.count(RiskEvaluationLog.id)))).scalar_one()
        )
        stmt = (
            select(RiskEvaluationLog)
            .order_by(RiskEvaluationLog.evaluated_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total
