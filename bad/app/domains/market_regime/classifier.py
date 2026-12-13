from dataclasses import dataclass
from typing import Literal

from app.domains.indicators.causal import (
    BarPoint,
    adx_series,
    atr_series,
    bollinger_bandwidth_series,
    ema_series,
    intraday_vwap_series,
    rolling_percentile_rank,
)

MarketRegimeLabel = Literal[
    "bullish_trend",
    "bearish_trend",
    "sideways",
    "high_volatility",
    "low_volatility",
    "uncertain",
]


@dataclass(frozen=True, slots=True)
class RegimeSnapshot:
    """Strictly causal market regime classification at bar index t."""

    regime: MarketRegimeLabel
    trend_bias: Literal["bullish", "bearish", "neutral"]
    volatility_state: Literal["high", "normal", "low"]
    atr: float | None
    adx: float | None
    vwap: float
    india_vix: float | None = None


def classify_market_regimes(
    bars: list[BarPoint],
    *,
    india_vix_series: list[float | None] | None = None,
    atr_lookback: int = 100,
) -> list[RegimeSnapshot]:
    """Classify each bar causally using only bars[0..i] (zero look-ahead bias)."""
    if not bars:
        return []

    closes = [b.close for b in bars]
    ema20 = ema_series(closes, 20)
    ema50 = ema_series(closes, 50)
    atr14 = atr_series(bars, 14)
    adx14 = adx_series(bars, 14)
    vwap_stats = intraday_vwap_series(bars)
    bbw_stats = bollinger_bandwidth_series(closes, 20)

    atr_pct_input: list[float | None] = [
        (a / b.close) if (a is not None and b.close > 0) else None
        for a, b in zip(atr14, bars, strict=True)
    ]
    atr_rank = rolling_percentile_rank(atr_pct_input, atr_lookback)

    snapshots: list[RegimeSnapshot] = []
    for i, b in enumerate(bars):
        vwap, _vwap_std = vwap_stats[i]
        e20 = ema20[i]
        e50 = ema50[i]
        prev_e20 = ema20[i - 1] if i > 0 else None
        atr = atr14[i]
        adx = adx14[i]
        rank = atr_rank[i]
        vix = india_vix_series[i] if (india_vix_series and i < len(india_vix_series)) else None

        vol_state: Literal["high", "normal", "low"] = "normal"
        if (rank is not None and rank >= 75.0) or (vix is not None and vix >= 20.0):
            vol_state = "high"
        elif (rank is not None and rank <= 30.0) and (vix is None or vix < 14.0):
            vol_state = "low"

        if e20 is None or e50 is None or prev_e20 is None or atr is None or adx is None:
            snapshots.append(
                RegimeSnapshot(
                    regime="uncertain",
                    trend_bias="neutral",
                    volatility_state=vol_state,
                    atr=atr,
                    adx=adx,
                    vwap=vwap,
                    india_vix=vix,
                )
            )
            continue

        bullish_aligned = b.close > vwap and e20 > e50 and e20 > prev_e20
        bearish_aligned = b.close < vwap and e20 < e50 and e20 < prev_e20

        bbw_info = bbw_stats[i]
        is_compressed = bbw_info is not None and bbw_info[3] < 0.01

        if vol_state == "high" and not bullish_aligned and not bearish_aligned:
            regime: MarketRegimeLabel = "high_volatility"
            bias: Literal["bullish", "bearish", "neutral"] = "neutral"
        elif adx >= 20.0 and bullish_aligned:
            regime = "bullish_trend"
            bias = "bullish"
        elif adx >= 20.0 and bearish_aligned:
            regime = "bearish_trend"
            bias = "bearish"
        elif adx < 18.0 and abs(b.close - vwap) <= (0.75 * atr):
            if vol_state == "low" or is_compressed:
                regime = "low_volatility"
            else:
                regime = "sideways"
            bias = "neutral"
        else:
            regime = "uncertain"
            bias = "neutral"

        snapshots.append(
            RegimeSnapshot(
                regime=regime,
                trend_bias=bias,
                volatility_state=vol_state,
                atr=atr,
                adx=adx,
                vwap=vwap,
                india_vix=vix,
            )
        )

    return snapshots
