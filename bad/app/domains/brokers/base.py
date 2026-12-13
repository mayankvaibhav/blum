from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from app.domains.execution.service import BrokerSubmissionResult


class BrokerAdapter(Protocol):
    """Standardized broker interface isolating broker SDKs from strategy and execution logic."""

    async def verify_connection(self) -> bool: ...

    async def get_account_funds(self) -> dict[str, Any]: ...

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
    ) -> BrokerSubmissionResult: ...

    async def cancel_order(self, broker_order_id: str) -> bool: ...

    async def get_order_status(self, broker_order_id: str) -> dict[str, Any]: ...

    async def get_positions(self) -> list[dict[str, Any]]: ...

    async def get_holdings(self) -> list[dict[str, Any]]: ...
