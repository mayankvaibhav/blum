from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.algorithms.models import (
    Algorithm,
    AlgorithmConfiguration,
    AlgorithmLifecycleEvent,
    AlgorithmVersion,
)


class AlgorithmRepository:
    """Data-access layer for proprietary algorithms and versions."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, algorithm_id: UUID) -> Algorithm | None:
        stmt = select(Algorithm).where(Algorithm.id == algorithm_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_by_code(self, code: str) -> Algorithm | None:
        stmt = select(Algorithm).where(Algorithm.code == code.upper())
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_published(
        self,
        *,
        page: int,
        page_size: int,
        exchange: str | None = None,
        instrument_category: str | None = None,
        risk_classification: str | None = None,
    ) -> tuple[list[Algorithm], int]:
        filters = [Algorithm.is_published.is_(True)]
        if exchange:
            filters.append(Algorithm.exchange == exchange)
        if instrument_category:
            filters.append(Algorithm.instrument_category == instrument_category)
        if risk_classification:
            filters.append(Algorithm.risk_classification == risk_classification)

        count_stmt = select(func.count(Algorithm.id)).where(*filters)
        total = int((await self.db.execute(count_stmt)).scalar_one())

        stmt = (
            select(Algorithm)
            .where(*filters)
            .order_by(Algorithm.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def create_algorithm(self, algorithm: Algorithm) -> Algorithm:
        self.db.add(algorithm)
        await self.db.flush()
        return algorithm

    async def get_version_by_id(self, version_id: UUID) -> AlgorithmVersion | None:
        stmt = select(AlgorithmVersion).where(AlgorithmVersion.id == version_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_version_by_algo_and_tag(
        self, algorithm_id: UUID, version: str
    ) -> AlgorithmVersion | None:
        stmt = select(AlgorithmVersion).where(
            AlgorithmVersion.algorithm_id == algorithm_id,
            AlgorithmVersion.version == version,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_version(
        self,
        version: AlgorithmVersion,
        config: AlgorithmConfiguration,
        initial_event: AlgorithmLifecycleEvent,
    ) -> AlgorithmVersion:
        self.db.add(version)
        await self.db.flush()
        config.algorithm_version_id = version.id
        initial_event.algorithm_version_id = version.id
        self.db.add(config)
        self.db.add(initial_event)
        await self.db.flush()
        return version
