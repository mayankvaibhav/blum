from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domains.auth.dependencies import AuthContext, get_auth_context
from app.domains.brokers.schemas import (
    BrokerAccountResponse,
    BrokerAuthorizeLiveRequest,
    BrokerConnectRequest,
    BrokerVerifyResponse,
    DhanOAuthCallbackRequest,
    DhanOAuthStartRequest,
    DhanOAuthStartResponse,
    DhanPostbackPayload,
    DhanPostbackResponse,
)
from app.domains.brokers.service import BrokerService

router = APIRouter()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/connect", response_model=BrokerAccountResponse, status_code=status.HTTP_201_CREATED)
async def connect_broker_account(
    payload: BrokerConnectRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BrokerAccountResponse:
    return await BrokerService(db).connect_account(
        ctx.user, payload, ip_address=_client_ip(request)
    )


@router.get("/accounts", response_model=list[BrokerAccountResponse])
async def list_broker_accounts(
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> list[BrokerAccountResponse]:
    return await BrokerService(db).list_accounts(ctx.user)


@router.post("/accounts/{account_id}/verify", response_model=BrokerVerifyResponse)
async def verify_broker_account(
    account_id: UUID,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BrokerVerifyResponse:
    return await BrokerService(db).verify_account(
        ctx.user, account_id, ip_address=_client_ip(request)
    )


@router.post("/accounts/{account_id}/authorize-live", response_model=BrokerAccountResponse)
async def authorize_live_execution(
    account_id: UUID,
    payload: BrokerAuthorizeLiveRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BrokerAccountResponse:
    return await BrokerService(db).authorize_live(
        ctx.user, account_id, payload, ip_address=_client_ip(request)
    )


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_broker_account(
    account_id: UUID,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> None:
    await BrokerService(db).disconnect_account(
        ctx.user, account_id, ip_address=_client_ip(request)
    )


@router.post("/dhan/oauth/start", response_model=DhanOAuthStartResponse)
async def start_dhan_oauth(
    payload: DhanOAuthStartRequest,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> DhanOAuthStartResponse:
    """Initiate DhanHQ 3-step OAuth consent login for a customer's Dhan Client ID."""
    return await BrokerService(db).start_dhan_oauth(ctx.user, payload)


@router.post("/dhan/oauth/callback", response_model=BrokerAccountResponse)
async def complete_dhan_oauth(
    payload: DhanOAuthCallbackRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> BrokerAccountResponse:
    """Exchange Dhan redirect tokenId for an encrypted user access token."""
    return await BrokerService(db).complete_dhan_oauth(
        ctx.user, payload, ip_address=_client_ip(request)
    )


@router.post("/dhan/postback", response_model=DhanPostbackResponse)
async def dhan_order_postback(
    payload: DhanPostbackPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> DhanPostbackResponse:
    """Webhook endpoint for DhanHQ asynchronous order status & fill updates."""
    return await BrokerService(db).handle_dhan_postback(
        payload, ip_address=_client_ip(request)
    )
