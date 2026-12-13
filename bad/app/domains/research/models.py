from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDMixin


class BacktestRun(Base, UUIDMixin, TimestampMixin):
    """Backtest execution record for a specific algorithm version and instrument."""

    __tablename__ = "backtest_runs"

    algorithm_version_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("algorithm_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    instrument_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("instruments.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    initial_capital: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    is_out_of_sample: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="completed")
    parameters_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )

    total_trades: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    win_rate_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False, default=0)
    net_return_pct: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False, default=0)
    net_pnl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    max_drawdown_pct: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False, default=0)
    avg_pnl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    risk_reward_ratio: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False, default=0)
    total_charges: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    total_slippage: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False, default=0)

    created_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    trades: Mapped[list["BacktestTrade"]] = relationship(
        back_populates="backtest_run",
        cascade="all, delete-orphan",
        order_by="BacktestTrade.entry_time.asc()",
    )


class BacktestTrade(Base, UUIDMixin):
    """Simulated trade generated during a BacktestRun."""

    __tablename__ = "backtest_trades"

    backtest_run_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("backtest_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    entry_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    exit_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    entry_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    exit_price: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    gross_pnl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    total_charges: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    slippage_cost: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    net_pnl: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    backtest_run: Mapped[BacktestRun] = relationship(back_populates="trades")
