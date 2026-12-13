import asyncio
from decimal import Decimal
from typing import Any
from uuid import UUID

from dhanhq import DhanContext, dhanhq

from app.domains.execution.service import BrokerSubmissionResult


class DhanBrokerAdapter:
    """Isolated DhanHQ adapter implementing the standardized BrokerAdapter interface."""

    def __init__(self, *, client_id: str, access_token: str) -> None:
        self._client = dhanhq(DhanContext(client_id, access_token))

    async def verify_connection(self) -> bool:
        response: dict[str, Any] = await asyncio.to_thread(self._client.get_fund_limits)
        return response.get("status") == "success"

    async def get_account_funds(self) -> dict[str, Any]:
        return await asyncio.to_thread(self._client.get_fund_limits)

    async def submit_order(
        self,
        *,
        user_id: UUID,
        exchange: str,
        security_id: str,
        side: str,
        quantity: int,
        order_type: str,
        limit_price: Decimal | None,
        idempotency_key: str,
    ) -> BrokerSubmissionResult:
        exchange_segment = "NSE_EQ" if exchange == "NSE" else "BSE_EQ"
        transaction_type = self._client.BUY if side == "BUY" else self._client.SELL
        dhan_order_type = self._client.MARKET if order_type == "MARKET" else self._client.LIMIT
        price_val = float(limit_price) if limit_price is not None else 0.0

        response: dict[str, Any] = await asyncio.to_thread(
            self._client.place_order,
            security_id=security_id,
            exchange_segment=exchange_segment,
            transaction_type=transaction_type,
            quantity=quantity,
            order_type=dhan_order_type,
            product_type=self._client.INTRA,
            price=price_val,
            correlation_id=idempotency_key[:30],
        )
        if response.get("status") == "success":
            data = response.get("data", {})
            return BrokerSubmissionResult(
                accepted=True,
                broker_order_id=str(data.get("orderId", "")),
            )
        return BrokerSubmissionResult(
            accepted=False,
            error_message=str(response.get("remarks", "Dhan order placement failed")),
        )

    async def cancel_order(self, broker_order_id: str) -> bool:
        response: dict[str, Any] = await asyncio.to_thread(
            self._client.cancel_order, broker_order_id
        )
        return response.get("status") == "success"

    async def get_order_status(self, broker_order_id: str) -> dict[str, Any]:
        return await asyncio.to_thread(self._client.get_order_by_id, broker_order_id)

    async def get_positions(self) -> list[dict[str, Any]]:
        response: dict[str, Any] = await asyncio.to_thread(self._client.get_positions)
        return list(response.get("data", []))

    async def get_holdings(self) -> list[dict[str, Any]]:
        response: dict[str, Any] = await asyncio.to_thread(self._client.get_holdings)
        return list(response.get("data", []))
