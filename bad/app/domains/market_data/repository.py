from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.market_data.models import Instrument, MarketOHLC
from app.domains.market_data.schemas import OHLCBarInput


class MarketDataRepository:
    """Data-access layer for instruments and validated OHLCV bars."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_instrument_by_id(self, instrument_id: UUID) -> Instrument | None:
        stmt = select(Instrument).where(Instrument.id == instrument_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def get_instrument_by_exchange_sec(
        self, exchange: str, security_id: str
    ) -> Instrument | None:
        stmt = select(Instrument).where(
            Instrument.exchange == exchange,
            Instrument.security_id == security_id,
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def create_instrument(self, inst: Instrument) -> Instrument:
        self.db.add(inst)
        await self.db.flush()
        return inst

    async def list_instruments(
        self,
        *,
        page: int,
        page_size: int,
        exchange: str | None = None,
        symbol: str | None = None,
    ) -> tuple[list[Instrument], int]:
        filters = [Instrument.is_active.is_(True)]
        if exchange:
            filters.append(Instrument.exchange == exchange)
        if symbol:
            filters.append(Instrument.symbol.ilike(f"%{symbol}%"))

        total = int(
            (await self.db.execute(select(func.count(Instrument.id)).where(*filters))).scalar_one()
        )
        stmt = (
            select(Instrument)
            .where(*filters)
            .order_by(Instrument.symbol.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = list((await self.db.execute(stmt)).scalars().all())
        return items, total

    async def bulk_insert_ohlc_ignore_duplicates(
        self,
        *,
        instrument_id: UUID,
        timeframe: str,
        source: str,
        bars: list[OHLCBarInput],
    ) -> tuple[int, int]:
        if not bars:
            return 0, 0
        rows = [
            {
                "instrument_id": instrument_id,
                "timeframe": timeframe,
                "timestamp_utc": bar.timestamp_utc,
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
                "open_interest": bar.open_interest,
                "source": source,
            }
            for bar in bars
        ]
        stmt = (
            pg_insert(MarketOHLC)
            .values(rows)
            .on_conflict_do_nothing(
                index_elements=["instrument_id", "timeframe", "timestamp_utc"]
            )
            .returning(MarketOHLC.id)
        )
        inserted_ids = (await self.db.execute(stmt)).scalars().all()
        inserted = len(inserted_ids)
        return inserted, len(rows) - inserted

    async def get_ohlc_range(
        self,
        *,
        instrument_id: UUID,
        timeframe: str,
        start_dt: datetime,
        end_dt: datetime,
    ) -> list[MarketOHLC]:
        stmt = (
            select(MarketOHLC)
            .where(
                MarketOHLC.instrument_id == instrument_id,
                MarketOHLC.timeframe == timeframe,
                MarketOHLC.timestamp_utc >= start_dt,
                MarketOHLC.timestamp_utc <= end_dt,
            )
            .order_by(MarketOHLC.timestamp_utc.asc())
        )
        return list((await self.db.execute(stmt)).scalars().all())
