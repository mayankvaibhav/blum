from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class OrderResponse(BaseModel):
    id: UUID
    user_id: UUID
    algorithm_version_id: UUID
    signal_id: UUID | None
    instrument_id: UUID
    idempotency_key: str
    execution_mode: str
    side: str
    order_type: str
    quantity: int
    filled_quantity: int
    limit_price: Decimal | None
    average_fill_price: Decimal | None
    status: str
    broker_order_id: str | None
    rejection_reason: str | None
    created_at: datetime
    updated_at: datetime


class PositionResponse(BaseModel):
    id: UUID
    user_id: UUID
    algorithm_version_id: UUID
    instrument_id: UUID
    execution_mode: str
    net_quantity: int
    average_entry_price: Decimal
    realized_pnl: Decimal
    status: str
    created_at: datetime
    updated_at: datetime
