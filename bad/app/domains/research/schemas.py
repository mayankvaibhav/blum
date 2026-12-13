from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class BacktestCreateRequest(BaseModel):
    algorithm_version_id: UUID
    instrument_id: UUID
    timeframe: str = Field(default="1d", min_length=1, max_length=16)
    start_date: date
    end_date: date
    initial_capital: Decimal = Field(gt=0)
    quantity: int = Field(default=1, ge=1)
    fast_period: int = Field(default=3, ge=2, le=50)
    slow_period: int = Field(default=5, ge=3, le=200)
    slippage_bps: Decimal = Field(default=Decimal("5.0"), ge=0, le=500)
    is_out_of_sample: bool = False


class BacktestTradeResponse(BaseModel):
    id: UUID
    side: str
    quantity: int
    entry_time: datetime
    exit_time: datetime
    entry_price: Decimal
    exit_price: Decimal
    gross_pnl: Decimal
    total_charges: Decimal
    slippage_cost: Decimal
    net_pnl: Decimal


class BacktestRunResponse(BaseModel):
    id: UUID
    algorithm_version_id: UUID
    instrument_id: UUID
    timeframe: str
    start_date: date
    end_date: date
    initial_capital: Decimal
    is_out_of_sample: bool
    status: str
    parameters_snapshot: dict[str, Any]
    total_trades: int
    win_rate_pct: Decimal
    net_return_pct: Decimal
    net_pnl: Decimal
    max_drawdown_pct: Decimal
    avg_pnl: Decimal
    risk_reward_ratio: Decimal
    total_charges: Decimal
    total_slippage: Decimal
    created_at: datetime


class BacktestDetailResponse(BacktestRunResponse):
    trades: list[BacktestTradeResponse]
