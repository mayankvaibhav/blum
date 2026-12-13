from datetime import datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field

InstrumentCategory = Literal[
    "equity",
    "equity_futures",
    "equity_options",
    "index_futures",
    "index_options",
]
ExchangeType = Literal["NSE", "BSE"]
RiskClassification = Literal["low", "medium", "high"]
LifecycleStage = Literal[
    "development",
    "backtesting",
    "validation",
    "paper_trading",
    "internal_approval",
    "production_deployment",
    "performance_monitoring",
    "retired",
]


# --- Customer-safe schemas (NEVER include rules, parameters_json, or strategy_module_ref) ---


class CustomerAlgorithmResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: str
    instrument_category: str
    exchange: str
    trading_style: str
    risk_classification: str
    capital_requirement: Decimal
    supported_timeframe: str


class CustomerBacktestSummaryResponse(BaseModel):
    backtest_id: UUID
    algorithm_id: UUID
    version: str
    timeframe: str
    start_date: str
    end_date: str
    initial_capital: Decimal
    total_trades: int
    win_rate_pct: Decimal
    net_return_pct: Decimal
    net_pnl: Decimal
    max_drawdown_pct: Decimal
    avg_pnl: Decimal
    risk_reward_ratio: Decimal
    is_out_of_sample: bool
    disclaimer: str


class EquityCurvePointResponse(BaseModel):
    time: str
    equity: Decimal
    drawdown_pct: Decimal
    daily_pnl: Decimal


class CustomerBacktestCurveResponse(BaseModel):
    backtest_id: UUID
    algorithm_id: UUID
    version: str
    start_date: str
    end_date: str
    initial_capital: Decimal
    points: list[EquityCurvePointResponse]
    disclaimer: str


class BacktestTradeItemResponse(BaseModel):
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


class AlgorithmSubscriptionResponse(BaseModel):
    id: UUID
    user_id: UUID
    algorithm_id: UUID
    is_active: bool
    lot_multiplier: int


class CapitalTierSummaryResponse(BaseModel):
    tier_id: str
    label: str
    capital_inr: Decimal
    max_risk_per_trade_inr: Decimal
    max_daily_loss_inr: Decimal
    max_margin_utilization_pct: Decimal
    max_open_positions: int
    max_trades_per_day: int
    consecutive_loss_limit: int
    eligible_engines: list[str]
    eod_square_off_ist: str


# --- Internal / Admin schemas ---


class AlgorithmCreateRequest(BaseModel):
    code: str = Field(min_length=3, max_length=64)
    name: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    instrument_category: InstrumentCategory
    exchange: ExchangeType
    trading_style: str = Field(min_length=2, max_length=64)
    risk_classification: RiskClassification
    capital_requirement: Decimal = Field(gt=0)
    supported_timeframe: str = Field(min_length=1, max_length=32)
    is_published: bool = False


class AlgorithmInternalResponse(BaseModel):
    id: UUID
    code: str
    name: str
    description: str
    instrument_category: str
    exchange: str
    trading_style: str
    risk_classification: str
    capital_requirement: Decimal
    supported_timeframe: str
    is_published: bool
    created_by: UUID | None
    created_at: datetime
    updated_at: datetime


class AlgorithmVersionCreateRequest(BaseModel):
    version: str = Field(min_length=1, max_length=32)
    entry_conditions: str = Field(min_length=3)
    exit_conditions: str = Field(min_length=3)
    stop_loss_rules: str = Field(min_length=3)
    target_rules: str = Field(min_length=3)
    position_sizing_rules: str = Field(min_length=3)
    strategy_module_ref: str = Field(min_length=3, max_length=255)
    parameters_json: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None


class AlgorithmVersionUpdateRequest(BaseModel):
    entry_conditions: str | None = Field(default=None, min_length=3)
    exit_conditions: str | None = Field(default=None, min_length=3)
    stop_loss_rules: str | None = Field(default=None, min_length=3)
    target_rules: str | None = Field(default=None, min_length=3)
    position_sizing_rules: str | None = Field(default=None, min_length=3)
    parameters_json: dict[str, Any] | None = None
    notes: str | None = None


class AlgorithmVersionTransitionRequest(BaseModel):
    to_stage: LifecycleStage
    comment: str | None = None


class AlgorithmVersionInternalResponse(BaseModel):
    id: UUID
    algorithm_id: UUID
    version: str
    entry_conditions: str
    exit_conditions: str
    stop_loss_rules: str
    target_rules: str
    position_sizing_rules: str
    development_status: str
    testing_status: str
    approval_status: str
    production_status: str
    lifecycle_stage: str
    strategy_module_ref: str
    is_locked: bool
    parameters_json: dict[str, Any]
    notes: str | None
    created_by: UUID | None
    approved_by: UUID | None
    approved_at: datetime | None
    created_at: datetime
    updated_at: datetime
