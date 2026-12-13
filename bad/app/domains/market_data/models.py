from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDMixin


class Instrument(Base, UUIDMixin, TimestampMixin):
    """Master instrument definition for NSE/BSE equities, futures, and options."""

    __tablename__ = "instruments"
    __table_args__ = (
        UniqueConstraint("exchange", "security_id", name="uq_instruments_exchange_sec_id"),
    )

    exchange: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    security_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    instrument_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    strike_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    option_type: Mapped[str | None] = mapped_column(String(4), nullable=True)
    lot_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    tick_size: Mapped[Decimal] = mapped_column(
        Numeric(10, 4), nullable=False, default=Decimal("0.05")
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MarketOHLC(Base, UUIDMixin):
    """Validated OHLCV market data bar with source and UTC timestamp."""

    __tablename__ = "market_ohlc"
    __table_args__ = (
        UniqueConstraint(
            "instrument_id",
            "timeframe",
            "timestamp_utc",
            name="uq_market_ohlc_inst_tf_ts",
        ),
    )

    instrument_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("instruments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    timestamp_utc: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    open: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    open_interest: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")


class ExchangeSession(Base, UUIDMixin, TimestampMixin):
    """Exchange trading calendar and session boundaries in UTC."""

    __tablename__ = "exchange_sessions"
    __table_args__ = (
        UniqueConstraint("exchange", "session_date", name="uq_exchange_sessions_exch_date"),
    )

    exchange: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    session_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    open_time_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    close_time_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_holiday: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
