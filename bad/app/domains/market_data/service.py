
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.schemas import PaginatedResponse
from app.domains.market_data.dhan_adapter import DhanMarketDataAdapter
from app.domains.market_data.models import Instrument
from app.domains.market_data.repository import MarketDataRepository
from app.domains.market_data.schemas import (
    DhanSyncRequest,
    InstrumentCreateRequest,
    InstrumentResponse,
    OHLCIngestRequest,
    OHLCIngestResponse,
)
from app.domains.market_data.validators import validate_ohlc_bars


class MarketDataService:
    """Service layer for instrument master and validated OHLCV ingestion."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = MarketDataRepository(db)

    async def create_instrument(self, payload: InstrumentCreateRequest) -> InstrumentResponse:
        existing = await self.repo.get_instrument_by_exchange_sec(
            payload.exchange, payload.security_id
        )
        if existing is not None:
            raise AppException(
                code="INSTRUMENT_EXISTS",
                message="Instrument with this exchange and security_id already exists",
                status_code=status.HTTP_409_CONFLICT,
            )

        inst = Instrument(
            exchange=payload.exchange,
            security_id=payload.security_id,
            symbol=payload.symbol.upper(),
            instrument_type=payload.instrument_type,
            expiry_date=payload.expiry_date,
            strike_price=payload.strike_price,
            option_type=payload.option_type,
            lot_size=payload.lot_size,
            tick_size=payload.tick_size,
        )
        await self.repo.create_instrument(inst)
        await self.db.commit()
        await self.db.refresh(inst)
        return self._to_instrument_response(inst)

    async def list_instruments(
        self,
        *,
        page: int,
        page_size: int,
        exchange: str | None = None,
        symbol: str | None = None,
    ) -> PaginatedResponse[InstrumentResponse]:
        items, total = await self.repo.list_instruments(
            page=page,
            page_size=page_size,
            exchange=exchange,
            symbol=symbol,
        )
        return PaginatedResponse[InstrumentResponse](
            items=[self._to_instrument_response(i) for i in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def ingest_ohlc(self, payload: OHLCIngestRequest) -> OHLCIngestResponse:
        inst = await self.repo.get_instrument_by_id(payload.instrument_id)
        if inst is None:
            raise AppException(
                code="INSTRUMENT_NOT_FOUND",
                message="Instrument not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        validated = validate_ohlc_bars(payload.bars)
        inserted, skipped = await self.repo.bulk_insert_ohlc_ignore_duplicates(
            instrument_id=payload.instrument_id,
            timeframe=payload.timeframe,
            source=payload.source,
            bars=validated,
        )
        await self.db.commit()
        return OHLCIngestResponse(
            instrument_id=payload.instrument_id,
            timeframe=payload.timeframe,
            ingested_count=inserted,
            skipped_duplicates=skipped,
        )

    async def sync_from_dhan(
        self,
        payload: DhanSyncRequest,
        *,
        adapter: DhanMarketDataAdapter | None = None,
    ) -> OHLCIngestResponse:
        inst = await self.repo.get_instrument_by_id(payload.instrument_id)
        if inst is None:
            raise AppException(
                code="INSTRUMENT_NOT_FOUND",
                message="Instrument not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        dhan = adapter or DhanMarketDataAdapter()
        raw_bars = dhan.fetch_daily_ohlc(
            security_id=inst.security_id,
            exchange=inst.exchange,
            instrument_type=inst.instrument_type,
            from_date=payload.from_date,
            to_date=payload.to_date,
        )
        validated = validate_ohlc_bars(raw_bars)
        inserted, skipped = await self.repo.bulk_insert_ohlc_ignore_duplicates(
            instrument_id=inst.id,
            timeframe=payload.timeframe,
            source="dhan",
            bars=validated,
        )
        await self.db.commit()
        return OHLCIngestResponse(
            instrument_id=inst.id,
            timeframe=payload.timeframe,
            ingested_count=inserted,
            skipped_duplicates=skipped,
        )

    @staticmethod
    def _to_instrument_response(inst: Instrument) -> InstrumentResponse:
        return InstrumentResponse(
            id=inst.id,
            exchange=inst.exchange,
            security_id=inst.security_id,
            symbol=inst.symbol,
            instrument_type=inst.instrument_type,
            expiry_date=inst.expiry_date,
            strike_price=inst.strike_price,
            option_type=inst.option_type,
            lot_size=inst.lot_size,
            tick_size=inst.tick_size,
            is_active=inst.is_active,
        )
