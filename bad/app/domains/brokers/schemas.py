from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

SupportedBroker = Literal["dhan"]


class BrokerConnectRequest(BaseModel):
    broker_name: SupportedBroker = "dhan"
    client_id: str = Field(min_length=2, max_length=64)
    access_token: str = Field(min_length=8, max_length=4096)


class BrokerAuthorizeLiveRequest(BaseModel):
    enable_live: bool


class BrokerAccountResponse(BaseModel):
    id: UUID
    broker_name: str
    client_id_masked: str
    connection_status: str
    is_live_authorized: bool
    consent_verified: bool
    regulatory_approved: bool
    last_verified_at: datetime | None
    created_at: datetime


class BrokerVerifyResponse(BaseModel):
    account_id: UUID
    connected: bool
    connection_status: str
    last_verified_at: datetime | None


class DhanPostbackPayload(BaseModel):
    """DhanHQ order update postback webhook payload."""

    dhanClientId: str | None = None
    orderId: str
    correlationId: str | None = None
    orderStatus: str
    filledQty: int = 0
    tradedQty: int = 0
    averageTradedPrice: float | None = None
    price: float | None = None
    exchangeOrderId: str | None = None
    omsErrorDescription: str | None = None


class DhanPostbackResponse(BaseModel):
    received: bool
    order_id: UUID | None = None
    reconciled_status: str | None = None


class DhanOAuthStartRequest(BaseModel):
    client_id: str = Field(min_length=2, max_length=64)


class DhanOAuthStartResponse(BaseModel):
    consent_app_id: str
    login_url: str


class DhanOAuthCallbackRequest(BaseModel):
    token_id: str = Field(min_length=4, max_length=512)
