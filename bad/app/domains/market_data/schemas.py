from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ExchangeType = Literal["NSE", "BSE"]
InstrumentType = Literal[
    "equity",
    "equity_futures",
    "equity_options",
    "index_futures",
    "index_options",
]
OptionType = Literal["CE", "PE"]


class InstrumentCreateRequest(BaseModel):
    exchange: ExchangeType
    security_id: str = Field(min_length=1, max_length=64)
    symbol: str = Field(min_length=1, max_length=64)
    instrument_type: InstrumentType
    expiry_date: date | None = None
    strike_price: Decimal | None = Field(default=None, gt=0)
    option_type: OptionType | None = None
    lot_size: int = Field(default=1, ge=1)
    tick_size: Decimal = Field(default=Decimal("0.05"), gt=0)


class InstrumentResponse(BaseModel):
    id: UUID
    exchange: str
    security_id: str
    symbol: str
    instrument_type: str
    expiry_date: date | None
    strike_price: Decimal | None
    option_type: str | None
    lot_size: int
    tick_size: Decimal
    is_active: bool


class OHLCBarInput(BaseModel):
    timestamp_utc: datetime
    open: Decimal = Field(gt=0)
    high: Decimal = Field(gt=0)
    low: Decimal = Field(gt=0)
    close: Decimal = Field(gt=0)
    volume: int = Field(ge=0)
    open_interest: int | None = Field(default=None, ge=0)


class OHLCIngestRequest(BaseModel):
    instrument_id: UUID
    timeframe: str = Field(min_length=1, max_length=16)
    source: str = Field(default="manual", min_length=1, max_length=32)
    bars: list[OHLCBarInput] = Field(min_length=1, max_length=5000)


class OHLCIngestResponse(BaseModel):
    instrument_id: UUID
    timeframe: str
    ingested_count: int
    skipped_duplicates: int


class DhanSyncRequest(BaseModel):
    instrument_id: UUID
    timeframe: str = Field(default="1d", min_length=1, max_length=16)
    from_date: date
    to_date: date
