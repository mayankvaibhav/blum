from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

RiskScopeType = Literal["global", "algorithm_version", "customer"]
KillSwitchScopeType = Literal["global", "algorithm", "customer"]


class RiskLimitCreateRequest(BaseModel):
    scope_type: RiskScopeType
    scope_id: UUID | None = None
    max_capital_allocation: Decimal = Field(gt=0)
    max_order_quantity: int = Field(ge=1)
    max_open_positions: int = Field(ge=0)
    max_daily_loss: Decimal = Field(ge=0)
    max_drawdown_pct: Decimal = Field(gt=0, le=100)
    allowed_exchanges: list[str] = Field(default_factory=lambda: ["NSE", "BSE"])
    allowed_instrument_categories: list[str] = Field(
        default_factory=lambda: [
            "equity",
            "equity_futures",
            "equity_options",
            "index_futures",
            "index_options",
        ]
    )


class RiskLimitResponse(BaseModel):
    id: UUID
    scope_type: str
    scope_id: UUID | None
    max_capital_allocation: Decimal
    max_order_quantity: int
    max_open_positions: int
    max_daily_loss: Decimal
    max_drawdown_pct: Decimal
    allowed_exchanges: list[str]
    allowed_instrument_categories: list[str]
    is_active: bool
    created_at: datetime


class KillSwitchRequest(BaseModel):
    scope_type: KillSwitchScopeType
    scope_id: UUID | None = None
    is_halted: bool
    reason: str = Field(min_length=3, max_length=500)


class KillSwitchResponse(BaseModel):
    id: UUID
    scope_type: str
    scope_id: UUID | None
    is_halted: bool
    reason: str
    triggered_by: UUID | None
    triggered_at: datetime
    cleared_at: datetime | None


class RiskEvaluationResponse(BaseModel):
    id: UUID
    user_id: UUID
    algorithm_version_id: UUID
    instrument_id: UUID
    signal_id: str
    idempotency_key: str
    decision: str
    rejection_reason: str | None
    evaluated_at: datetime
