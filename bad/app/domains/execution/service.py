from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol
from uuid import UUID, uuid4

from fastapi import status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.schemas import PaginatedResponse
from app.domains.algorithms.repository import AlgorithmRepository
from app.domains.execution.models import Order, Position, Trade, TradingSignal
from app.domains.execution.repository import ExecutionRepository
from app.domains.execution.schemas import OrderResponse, PositionResponse
from app.domains.market_data.repository import MarketDataRepository
from app.domains.risk.service import OrderRiskContext, RiskEngine


@dataclass(frozen=True, slots=True)
class BrokerSubmissionResult:
    accepted: bool
    broker_order_id: str | None = None
    error_message: str | None = None


class BrokerExecutor(Protocol):
    """Protocol implemented by broker adapters (e.g., DhanHQ) for order submission."""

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


class ExecutionEngine:
    """Isolated execution subsystem: signal -> risk gate -> broker dispatch -> reconciliation."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ExecutionRepository(db)
        self.algo_repo = AlgorithmRepository(db)
        self.md_repo = MarketDataRepository(db)
        self.risk_engine = RiskEngine(db)

    async def process_signal_for_subscriber(
        self,
        *,
        user_id: UUID,
        algorithm_version_id: UUID,
        instrument_id: UUID,
        side: str,
        quantity: int,
        reference_price: Decimal,
        idempotency_key: str,
        execution_mode: str = "paper",
        is_live_authorized: bool = False,
        broker_executor: BrokerExecutor | None = None,
        signal_id: UUID | None = None,
    ) -> Order:
        existing = await self.repo.get_order_by_idempotency_key(idempotency_key)
        if existing is not None:
            return existing

        ver = await self.algo_repo.get_version_by_id(algorithm_version_id)
        if ver is None:
            raise AppException(
                code="ALGORITHM_VERSION_NOT_FOUND",
                message="Algorithm version not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        inst = await self.md_repo.get_instrument_by_id(instrument_id)
        if inst is None:
            raise AppException(
                code="INSTRUMENT_NOT_FOUND",
                message="Instrument not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        if execution_mode == "live":
            if not is_live_authorized:
                raise AppException(
                    code="LIVE_EXECUTION_UNAUTHORIZED",
                    message="Live execution requires explicit customer and broker authorization",
                    status_code=status.HTTP_403_FORBIDDEN,
                )
            if ver.lifecycle_stage not in {"production_deployment", "performance_monitoring"}:
                raise AppException(
                    code="ALGORITHM_NOT_IN_PRODUCTION",
                    message="Only production-deployed algorithm versions can execute live orders",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            if broker_executor is None:
                raise AppException(
                    code="BROKER_EXECUTOR_REQUIRED",
                    message="A broker executor adapter is required for live orders",
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        if signal_id is None:
            sig = await self.repo.create_signal(
                TradingSignal(
                    algorithm_version_id=algorithm_version_id,
                    instrument_id=instrument_id,
                    signal_type=side,
                    reference_price=reference_price,
                )
            )
            signal_id = sig.id

        open_positions = await self.repo.count_open_positions(user_id)
        existing_pos = await self.repo.get_open_position(
            user_id=user_id,
            algorithm_version_id=algorithm_version_id,
            instrument_id=instrument_id,
            execution_mode=execution_mode,
        )
        is_closing = existing_pos is not None and (
            (existing_pos.net_quantity > 0 and side == "SELL")
            or (existing_pos.net_quantity < 0 and side == "BUY")
        )

        risk_decision = await self.risk_engine.evaluate_order_intent(
            OrderRiskContext(
                user_id=user_id,
                algorithm_id=ver.algorithm_id,
                algorithm_version_id=algorithm_version_id,
                instrument_id=instrument_id,
                exchange=inst.exchange,
                instrument_category=inst.instrument_type,
                signal_id=str(signal_id),
                idempotency_key=idempotency_key,
                quantity=quantity,
                order_capital=reference_price * Decimal(quantity),
                current_open_positions=open_positions,
                is_closing_order=is_closing,
            )
        )

        order = Order(
            user_id=user_id,
            algorithm_version_id=algorithm_version_id,
            signal_id=signal_id,
            instrument_id=instrument_id,
            idempotency_key=idempotency_key,
            execution_mode=execution_mode,
            side=side,
            quantity=quantity,
            status="authorized" if risk_decision.approved else "risk_rejected",
            rejection_reason=risk_decision.reason,
        )
        await self.repo.create_order(order)
        await self.repo.add_execution_log(
            order.id,
            "risk_approved" if risk_decision.approved else "risk_rejected",
            {"reason": risk_decision.reason},
        )

        if not risk_decision.approved:
            await self.db.flush()
            return order

        if execution_mode == "paper":
            order.broker_order_id = f"PAPER-{uuid4().hex[:12].upper()}"
            order.status = "submitted"
            await self.repo.add_execution_log(
                order.id,
                "paper_submitted",
                {"broker_order_id": order.broker_order_id},
            )
            await self.db.flush()
            return order

        assert broker_executor is not None
        submission = await broker_executor.submit_order(
            user_id=user_id,
            exchange=inst.exchange,
            security_id=inst.security_id,
            side=side,
            quantity=quantity,
            order_type=order.order_type,
            limit_price=order.limit_price,
            idempotency_key=idempotency_key,
        )
        if submission.accepted:
            order.broker_order_id = submission.broker_order_id
            order.status = "submitted"
            await self.repo.add_execution_log(
                order.id,
                "broker_submitted",
                {"broker_order_id": submission.broker_order_id},
            )
        else:
            order.status = "failed"
            order.rejection_reason = submission.error_message
            await self.repo.add_execution_log(
                order.id,
                "broker_submission_failed",
                {"error": submission.error_message},
            )
        await self.db.flush()
        return order

    async def reconcile_order(
        self,
        *,
        order_id: UUID,
        new_status: str,
        filled_quantity: int = 0,
        fill_price: Decimal | None = None,
        broker_trade_id: str | None = None,
        error_message: str | None = None,
    ) -> Order:
        order = await self.repo.get_order_by_id(order_id)
        if order is None:
            raise AppException(
                code="ORDER_NOT_FOUND",
                message="Order not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        delta_qty = max(0, filled_quantity - order.filled_quantity)
        order.status = new_status
        if error_message:
            order.rejection_reason = error_message

        if delta_qty > 0 and fill_price is not None:
            order.filled_quantity = filled_quantity
            order.average_fill_price = fill_price
            await self.repo.add_trade(
                Trade(
                    order_id=order.id,
                    user_id=order.user_id,
                    instrument_id=order.instrument_id,
                    side=order.side,
                    quantity=delta_qty,
                    fill_price=fill_price,
                    broker_trade_id=broker_trade_id,
                )
            )
            await self._apply_fill_to_position(order, delta_qty, fill_price)

        await self.repo.add_execution_log(
            order.id,
            f"reconciled_{new_status}",
            {"filled_quantity": order.filled_quantity, "fill_price": str(fill_price)},
        )
        await self.db.flush()
        return order

    async def _apply_fill_to_position(
        self, order: Order, delta_qty: int, fill_price: Decimal
    ) -> None:
        signed_delta = delta_qty if order.side == "BUY" else -delta_qty
        pos = await self.repo.get_open_position(
            user_id=order.user_id,
            algorithm_version_id=order.algorithm_version_id,
            instrument_id=order.instrument_id,
            execution_mode=order.execution_mode,
        )
        if pos is None:
            self.db.add(
                Position(
                    user_id=order.user_id,
                    algorithm_version_id=order.algorithm_version_id,
                    instrument_id=order.instrument_id,
                    execution_mode=order.execution_mode,
                    net_quantity=signed_delta,
                    average_entry_price=fill_price,
                    status="open",
                )
            )
            return

        new_qty = pos.net_quantity + signed_delta
        if new_qty == 0:
            # Closing trade
            if pos.net_quantity > 0:
                pos.realized_pnl += (fill_price - pos.average_entry_price) * Decimal(delta_qty)
            else:
                pos.realized_pnl += (pos.average_entry_price - fill_price) * Decimal(delta_qty)
            pos.net_quantity = 0
            pos.status = "closed"
        elif (pos.net_quantity > 0 and signed_delta > 0) or (
            pos.net_quantity < 0 and signed_delta < 0
        ):
            total_abs = abs(pos.net_quantity) + abs(signed_delta)
            pos.average_entry_price = (
                (pos.average_entry_price * Decimal(abs(pos.net_quantity)))
                + (fill_price * Decimal(abs(signed_delta)))
            ) / Decimal(total_abs)
            pos.net_quantity = new_qty
        else:
            pos.net_quantity = new_qty


class ExecutionQueryService:
    """Read-only query service for customer/admin order and position views."""

    def __init__(self, db: AsyncSession) -> None:
        self.repo = ExecutionRepository(db)

    async def list_my_orders(
        self, *, user_id: UUID, page: int, page_size: int
    ) -> PaginatedResponse[OrderResponse]:
        items, total = await self.repo.list_orders_for_user(
            user_id=user_id, page=page, page_size=page_size
        )
        return PaginatedResponse[OrderResponse](
            items=[self._to_order_response(o) for o in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_my_order(self, *, user_id: UUID, order_id: UUID) -> OrderResponse:
        order = await self.repo.get_order_by_id(order_id)
        if order is None or order.user_id != user_id:
            raise AppException(
                code="ORDER_NOT_FOUND",
                message="Order not found",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        return self._to_order_response(order)

    async def list_my_positions(
        self,
        *,
        user_id: UUID,
        page: int,
        page_size: int,
        status_filter: str | None = None,
    ) -> PaginatedResponse[PositionResponse]:
        items, total = await self.repo.list_positions_for_user(
            user_id=user_id, page=page, page_size=page_size, status_filter=status_filter
        )
        return PaginatedResponse[PositionResponse](
            items=[self._to_position_response(p) for p in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    @staticmethod
    def _to_order_response(o: Order) -> OrderResponse:
        return OrderResponse(
            id=o.id,
            user_id=o.user_id,
            algorithm_version_id=o.algorithm_version_id,
            signal_id=o.signal_id,
            instrument_id=o.instrument_id,
            idempotency_key=o.idempotency_key,
            execution_mode=o.execution_mode,
            side=o.side,
            order_type=o.order_type,
            quantity=o.quantity,
            filled_quantity=o.filled_quantity,
            limit_price=o.limit_price,
            average_fill_price=o.average_fill_price,
            status=o.status,
            broker_order_id=o.broker_order_id,
            rejection_reason=o.rejection_reason,
            created_at=o.created_at,
            updated_at=o.updated_at,
        )

    @staticmethod
    def _to_position_response(p: Position) -> PositionResponse:
        return PositionResponse(
            id=p.id,
            user_id=p.user_id,
            algorithm_version_id=p.algorithm_version_id,
            instrument_id=p.instrument_id,
            execution_mode=p.execution_mode,
            net_quantity=p.net_quantity,
            average_entry_price=p.average_entry_price,
            realized_pnl=p.realized_pnl,
            status=p.status,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
