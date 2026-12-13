from dataclasses import dataclass
from datetime import datetime, time
from typing import Literal
from zoneinfo import ZoneInfo

from app.domains.indicators.causal import BarPoint
from app.domains.market_regime.classifier import RegimeSnapshot, classify_market_regimes

IST = ZoneInfo("Asia/Kolkata")
ENTRY_START_IST = time(9, 25)
ENTRY_END_IST = time(14, 15)
EOD_SQUAREOFF_IST = time(15, 15)

SellingStrategyName = Literal[
    "bull_put_spread",
    "bear_call_spread",
    "iron_condor",
]


@dataclass(frozen=True, slots=True)
class SellingSignalIntent:
    """Causal signal emitted by an Engine B defined-risk selling strategy."""

    strategy: SellingStrategyName
    bar_index: int
    timestamp_utc: datetime
    regime: str
    target_profit_pct_of_credit: float
    stop_loss_multiple_of_credit: float
    reason: str


def generate_selling_signals(
    *,
    strategy: SellingStrategyName,
    bars: list[BarPoint],
    timestamps_utc: list[datetime],
    regimes: list[RegimeSnapshot] | None = None,
) -> list[SellingSignalIntent]:
    """Generate strictly causal intraday Engine B defined-risk spread signals."""
    if len(bars) != len(timestamps_utc) or not bars:
        return []

    regime_list = regimes or classify_market_regimes(bars)
    signals: list[SellingSignalIntent] = []

    for i, _b in enumerate(bars):
        ts = timestamps_utc[i]
        t_ist = ts.astimezone(IST).time()
        if not (ENTRY_START_IST <= t_ist <= ENTRY_END_IST):
            continue

        reg = regime_list[i]
        if reg.regime in {"uncertain", "high_volatility"}:
            continue

        if strategy == "bull_put_spread" and reg.regime in {"bullish_trend", "sideways"}:
            signals.append(
                SellingSignalIntent(
                    strategy=strategy,
                    bar_index=i,
                    timestamp_utc=ts,
                    regime=reg.regime,
                    target_profit_pct_of_credit=0.55,
                    stop_loss_multiple_of_credit=1.75,
                    reason=f"Bull Put Credit Spread aligned with {reg.regime}",
                )
            )
        elif strategy == "bear_call_spread" and reg.regime in {"bearish_trend", "sideways"}:
            signals.append(
                SellingSignalIntent(
                    strategy=strategy,
                    bar_index=i,
                    timestamp_utc=ts,
                    regime=reg.regime,
                    target_profit_pct_of_credit=0.55,
                    stop_loss_multiple_of_credit=1.75,
                    reason=f"Bear Call Credit Spread aligned with {reg.regime}",
                )
            )
        elif strategy == "iron_condor" and reg.regime in {"sideways", "low_volatility"}:
            signals.append(
                SellingSignalIntent(
                    strategy=strategy,
                    bar_index=i,
                    timestamp_utc=ts,
                    regime=reg.regime,
                    target_profit_pct_of_credit=0.50,
                    stop_loss_multiple_of_credit=1.50,
                    reason=f"Defined-Risk Iron Condor aligned with {reg.regime}",
                )
            )

    return signals
