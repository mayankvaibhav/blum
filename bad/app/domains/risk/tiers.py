from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class CapitalTierPreset:
    """Configurable risk budget preset for NIFTY 50 intraday options tiers."""

    tier_id: str
    label: str
    capital_inr: Decimal
    max_risk_per_trade_inr: Decimal
    max_daily_loss_inr: Decimal
    max_margin_utilization_pct: Decimal
    max_open_positions: int
    max_trades_per_day: int
    consecutive_loss_limit: int
    eligible_engines: tuple[str, ...]
    eod_square_off_ist: str = "15:15"


CAPITAL_TIER_PRESETS: dict[str, CapitalTierPreset] = {
    "1L": CapitalTierPreset(
        tier_id="1L",
        label="₹1,00,000 Tier",
        capital_inr=Decimal("100000.00"),
        max_risk_per_trade_inr=Decimal("1500.00"),
        max_daily_loss_inr=Decimal("3000.00"),
        max_margin_utilization_pct=Decimal("60.00"),
        max_open_positions=1,
        max_trades_per_day=3,
        consecutive_loss_limit=2,
        eligible_engines=("buying",),
    ),
    "2L": CapitalTierPreset(
        tier_id="2L",
        label="₹2,00,000 Tier",
        capital_inr=Decimal("200000.00"),
        max_risk_per_trade_inr=Decimal("3000.00"),
        max_daily_loss_inr=Decimal("6000.00"),
        max_margin_utilization_pct=Decimal("65.00"),
        max_open_positions=2,
        max_trades_per_day=4,
        consecutive_loss_limit=3,
        eligible_engines=("buying", "selling"),
    ),
    "3L": CapitalTierPreset(
        tier_id="3L",
        label="₹3,00,000 Tier",
        capital_inr=Decimal("300000.00"),
        max_risk_per_trade_inr=Decimal("4500.00"),
        max_daily_loss_inr=Decimal("9000.00"),
        max_margin_utilization_pct=Decimal("70.00"),
        max_open_positions=3,
        max_trades_per_day=5,
        consecutive_loss_limit=3,
        eligible_engines=("buying", "selling"),
    ),
}
