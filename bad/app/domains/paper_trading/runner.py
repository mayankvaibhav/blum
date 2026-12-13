from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.execution.models import Order
from app.domains.execution.service import ExecutionEngine
from app.domains.risk.tiers import CAPITAL_TIER_PRESETS


@dataclass(frozen=True, slots=True)
class PaperSessionState:
    trades_today: int
    consecutive_losses: int
    daily_realized_loss: Decimal


async def submit_paper_signal(
    db: AsyncSession,
    *,
    user_id: UUID,
    algorithm_version_id: UUID,
    instrument_id: UUID,
    side: str,
    quantity: int,
    reference_price: Decimal,
    idempotency_key: str,
    tier_id: str,
    engine_type: str,
    session_state: PaperSessionState,
) -> tuple[Order | None, str | None]:
    """Evaluate tier & consecutive-loss controls, then route strictly in paper mode."""
    tier = CAPITAL_TIER_PRESETS.get(tier_id)
    if tier is None:
        return None, f"Unknown capital tier '{tier_id}'"

    if engine_type not in tier.eligible_engines:
        return None, (
            f"Engine '{engine_type}' is not eligible for {tier.label} "
            f"(allowed: {', '.join(tier.eligible_engines)})"
        )

    if session_state.trades_today >= tier.max_trades_per_day:
        return None, f"Max trades per day ({tier.max_trades_per_day}) reached"

    if session_state.consecutive_losses >= tier.consecutive_loss_limit:
        return None, (
            f"Consecutive-loss protection triggered ({tier.consecutive_loss_limit} losses)"
        )

    if session_state.daily_realized_loss >= tier.max_daily_loss_inr:
        return None, f"Tier max daily loss (₹{tier.max_daily_loss_inr}) reached"

    order = await ExecutionEngine(db).process_signal_for_subscriber(
        user_id=user_id,
        algorithm_version_id=algorithm_version_id,
        instrument_id=instrument_id,
        side=side,
        quantity=quantity,
        reference_price=reference_price,
        idempotency_key=idempotency_key,
        execution_mode="paper",
        is_live_authorized=False,
    )
    return order, order.rejection_reason
