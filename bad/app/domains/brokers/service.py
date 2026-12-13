from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import httpx
from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.domains.auth.models import User
from app.domains.brokers.base import BrokerAdapter
from app.domains.brokers.dhan_broker import DhanBrokerAdapter
from app.domains.brokers.encryption import decrypt_secret, encrypt_secret
from app.domains.brokers.models import BrokerAccount
from app.domains.brokers.repository import BrokerRepository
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
from app.domains.compliance.service import record_audit_event
from app.domains.customers.repository import CustomerRepository
from app.domains.execution.repository import ExecutionRepository
from app.domains.execution.service import ExecutionEngine

DHAN_STATUS_MAP: dict[str, str] = {
    "TRADED": "filled",
    "PART_TRADED": "partially_filled",
    "CANCELLED": "cancelled",
    "REJECTED": "failed",
    "EXPIRED": "failed",
    "PENDING": "submitted",
    "TRANSIT": "submitted",
}


def _mask_client_id(client_id: str) -> str:
    if len(client_id) <= 4:
        return "****"
    return f"{'*' * (len(client_id) - 4)}{client_id[-4:]}"


class BrokerService:
    """Service layer for connecting, verifying, and authorizing customer broker accounts."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = BrokerRepository(db)
        self.customer_repo = CustomerRepository(db)

    async def connect_account(
        self,
        user: User,
        payload: BrokerConnectRequest,
        *,
        ip_address: str | None = None,
    ) -> BrokerAccountResponse:
        existing = await self.repo.get_account_by_user_broker_client(
            user_id=user.id,
            broker_name=payload.broker_name,
            client_id=payload.client_id,
        )
        if existing is not None:
            raise AppException(
                code="BROKER_ACCOUNT_EXISTS",
                message="This broker account is already connected",
                status_code=status.HTTP_409_CONFLICT,
            )

        encrypted_token = encrypt_secret(payload.access_token)
        account = BrokerAccount(
            user_id=user.id,
            broker_name=payload.broker_name,
            client_id=payload.client_id,
            connection_status="connected",
            is_live_authorized=False,
        )
        await self.repo.create_account_with_credential(account, encrypted_token)
        await record_audit_event(
            self.db,
            action="broker.account_connected",
            resource_type="broker_account",
            actor_user_id=user.id,
            resource_id=str(account.id),
            ip_address=ip_address,
            metadata={"broker_name": payload.broker_name},
        )
        await self.db.commit()
        await self.db.refresh(account)
        return self._to_response(account)

    async def list_accounts(self, user: User) -> list[BrokerAccountResponse]:
        accounts = await self.repo.list_accounts_for_user(user.id)
        return [self._to_response(a) for a in accounts]

    async def verify_account(
        self,
        user: User,
        account_id: UUID,
        *,
        adapter_override: BrokerAdapter | None = None,
        ip_address: str | None = None,
    ) -> BrokerVerifyResponse:
        account = await self._get_owned_account(user.id, account_id)
        adapter = adapter_override or self._build_adapter(account)
        connected = await adapter.verify_connection()

        now = datetime.now(UTC)
        account.connection_status = "verified" if connected else "verification_failed"
        account.last_verified_at = now
        await record_audit_event(
            self.db,
            action="broker.account_verified",
            resource_type="broker_account",
            actor_user_id=user.id,
            resource_id=str(account.id),
            ip_address=ip_address,
            metadata={"connected": connected},
        )
        await self.db.commit()
        return BrokerVerifyResponse(
            account_id=account.id,
            connected=connected,
            connection_status=account.connection_status,
            last_verified_at=account.last_verified_at,
        )

    async def authorize_live(
        self,
        user: User,
        account_id: UUID,
        payload: BrokerAuthorizeLiveRequest,
        *,
        ip_address: str | None = None,
    ) -> BrokerAccountResponse:
        account = await self._get_owned_account(user.id, account_id)

        if payload.enable_live:
            if not user.is_verified:
                raise AppException(
                    code="EMAIL_NOT_VERIFIED",
                    message="Email verification is required before enabling live execution",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            consents = await self.customer_repo.list_consents_by_user_id(user.id)
            has_exec_consent = any(
                c.consent_type == "execution_authorization" for c in consents
            )
            if not has_exec_consent:
                raise AppException(
                    code="EXECUTION_CONSENT_REQUIRED",
                    message="Customer execution authorization consent is required",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            if account.connection_status != "verified":
                raise AppException(
                    code="BROKER_NOT_VERIFIED",
                    message="Broker account must be verified before enabling live execution",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            account.consent_verified = True
            account.is_live_authorized = True
        else:
            account.is_live_authorized = False

        await record_audit_event(
            self.db,
            action="broker.live_authorization_updated",
            resource_type="broker_account",
            actor_user_id=user.id,
            resource_id=str(account.id),
            ip_address=ip_address,
            metadata={"is_live_authorized": account.is_live_authorized},
        )
        await self.db.commit()
        await self.db.refresh(account)
        return self._to_response(account)

    async def disconnect_account(
        self,
        user: User,
        account_id: UUID,
        *,
        ip_address: str | None = None,
    ) -> None:
        account = await self._get_owned_account(user.id, account_id)
        await record_audit_event(
            self.db,
            action="broker.account_disconnected",
            resource_type="broker_account",
            actor_user_id=user.id,
            resource_id=str(account.id),
            ip_address=ip_address,
        )
        await self.repo.delete_account(account)
        await self.db.commit()

    async def handle_dhan_postback(
        self,
        payload: DhanPostbackPayload,
        *,
        ip_address: str | None = None,
    ) -> DhanPostbackResponse:
        exec_repo = ExecutionRepository(self.db)
        order = await exec_repo.get_order_by_broker_order_id(payload.orderId)
        if order is None and payload.correlationId:
            order = await exec_repo.get_order_by_idempotency_key(payload.correlationId)

        if order is None:
            return DhanPostbackResponse(received=True, order_id=None, reconciled_status=None)

        if payload.dhanClientId:
            acct = await self.repo.get_account_by_user_broker_client(
                user_id=order.user_id,
                broker_name="dhan",
                client_id=payload.dhanClientId,
            )
            if acct is None:
                raise AppException(
                    code="INVALID_POSTBACK_CLIENT",
                    message="Postback client ID does not match order owner",
                    status_code=status.HTTP_403_FORBIDDEN,
                )

        mapped_status = DHAN_STATUS_MAP.get(payload.orderStatus.upper(), "submitted")
        filled_qty = max(payload.filledQty, payload.tradedQty)
        raw_price = payload.averageTradedPrice or payload.price
        fill_price = Decimal(str(raw_price)) if raw_price and raw_price > 0 else None

        await ExecutionEngine(self.db).reconcile_order(
            order_id=order.id,
            new_status=mapped_status,
            filled_quantity=filled_qty,
            fill_price=fill_price,
            broker_trade_id=payload.exchangeOrderId,
            error_message=payload.omsErrorDescription,
        )
        await record_audit_event(
            self.db,
            action="broker.dhan_postback",
            resource_type="order",
            actor_user_id=order.user_id,
            resource_id=str(order.id),
            ip_address=ip_address,
            metadata={"dhan_status": payload.orderStatus, "mapped_status": mapped_status},
        )
        await self.db.commit()
        return DhanPostbackResponse(
            received=True,
            order_id=order.id,
            reconciled_status=mapped_status,
        )

    async def start_dhan_oauth(
        self,
        user: User,
        payload: DhanOAuthStartRequest,
    ) -> DhanOAuthStartResponse:
        settings = get_settings()
        app_id = settings.DHAN_API_KEY.get_secret_value()
        app_secret = settings.DHAN_API_SECRET.get_secret_value()
        if not app_id or not app_secret:
            raise AppException(
                code="DHAN_APP_NOT_CONFIGURED",
                message="Dhan API Key and Secret are not configured on the server",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://auth.dhan.co/app/generate-consent",
                params={"client_id": payload.client_id},
                headers={
                    "Accept": "application/json",
                    "app_id": app_id,
                    "app_secret": app_secret,
                },
            )

        data = resp.json() if resp.content else {}
        consent_id = data.get("consentAppId")
        if resp.status_code >= 400 or not consent_id:
            raise AppException(
                code="DHAN_OAUTH_START_FAILED",
                message=str(data.get("message") or data.get("remarks") or "Failed to initiate Dhan OAuth"),
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        return DhanOAuthStartResponse(
            consent_app_id=consent_id,
            login_url=f"https://auth.dhan.co/login/consentApp-login?consentAppId={consent_id}",
        )

    async def complete_dhan_oauth(
        self,
        user: User,
        payload: DhanOAuthCallbackRequest,
        *,
        ip_address: str | None = None,
    ) -> BrokerAccountResponse:
        settings = get_settings()
        app_id = settings.DHAN_API_KEY.get_secret_value()
        app_secret = settings.DHAN_API_SECRET.get_secret_value()
        if not app_id or not app_secret:
            raise AppException(
                code="DHAN_APP_NOT_CONFIGURED",
                message="Dhan API Key and Secret are not configured on the server",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://auth.dhan.co/app/consumeApp-consent",
                params={"tokenId": payload.token_id},
                headers={
                    "Accept": "application/json",
                    "app_id": app_id,
                    "app_secret": app_secret,
                },
            )

        data = resp.json() if resp.content else {}
        dhan_client_id = data.get("dhanClientId")
        access_token = data.get("accessToken")
        if resp.status_code >= 400 or not dhan_client_id or not access_token:
            raise AppException(
                code="DHAN_OAUTH_CALLBACK_FAILED",
                message=str(data.get("message") or data.get("remarks") or "Failed to exchange Dhan tokenId"),
                status_code=status.HTTP_502_BAD_GATEWAY,
            )

        encrypted_token = encrypt_secret(access_token)
        now = datetime.now(UTC)
        existing = await self.repo.get_account_by_user_broker_client(
            user_id=user.id,
            broker_name="dhan",
            client_id=str(dhan_client_id),
        )
        if existing is not None:
            if existing.credential is not None:
                existing.credential.encrypted_access_token = encrypted_token
            existing.connection_status = "verified"
            existing.last_verified_at = now
            account = existing
        else:
            account = BrokerAccount(
                user_id=user.id,
                broker_name="dhan",
                client_id=str(dhan_client_id),
                connection_status="verified",
                is_live_authorized=False,
                last_verified_at=now,
            )
            await self.repo.create_account_with_credential(account, encrypted_token)

        await record_audit_event(
            self.db,
            action="broker.dhan_oauth_connected",
            resource_type="broker_account",
            actor_user_id=user.id,
            resource_id=str(account.id),
            ip_address=ip_address,
        )
        await self.db.commit()
        await self.db.refresh(account)
        return self._to_response(account)

    async def _get_owned_account(self, user_id: UUID, account_id: UUID) -> BrokerAccount:
        account = await self.repo.get_account_by_id(account_id)
        if account is None or account.user_id != user_id:
            raise AppException(
                code="BROKER_ACCOUNT_NOT_FOUND",
                message="Broker account not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return account

    @staticmethod
    def _build_adapter(account: BrokerAccount) -> BrokerAdapter:
        if account.credential is None:
            raise AppException(
                code="BROKER_CREDENTIALS_MISSING",
                message="Broker credentials are missing",
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        token = decrypt_secret(account.credential.encrypted_access_token)
        if account.broker_name == "dhan":
            return DhanBrokerAdapter(client_id=account.client_id, access_token=token)
        raise AppException(
            code="UNSUPPORTED_BROKER",
            message=f"Unsupported broker '{account.broker_name}'",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    @staticmethod
    def _to_response(account: BrokerAccount) -> BrokerAccountResponse:
        return BrokerAccountResponse(
            id=account.id,
            broker_name=account.broker_name,
            client_id_masked=_mask_client_id(account.client_id),
            connection_status=account.connection_status,
            is_live_authorized=account.is_live_authorized,
            consent_verified=account.consent_verified,
            regulatory_approved=account.regulatory_approved,
            last_verified_at=account.last_verified_at,
            created_at=account.created_at,
        )
