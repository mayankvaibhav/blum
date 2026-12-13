from dataclasses import dataclass
from datetime import datetime, time
from typing import Literal
from zoneinfo import ZoneInfo

from app.domains.indicators.causal import (
    BarPoint,
    atr_series,
    bollinger_bandwidth_series,
    di_series,
    ema_series,
    intraday_vwap_series,
    rolling_percentile_rank,
    rolling_zscore,
    rsi_series,
)
from app.domains.market_regime.classifier import RegimeSnapshot, classify_market_regimes

IST = ZoneInfo("Asia/Kolkata")
ENTRY_START_IST = time(9, 20)
ENTRY_END_IST = time(14, 45)
EOD_SQUAREOFF_IST = time(15, 15)

BuyingStrategyName = Literal[
    "orb_breakout",
    "vwap_continuation",
    "volatility_expansion",
    "momentum_directional",
    "rsi_di_ema_channel",
]


@dataclass(frozen=True, slots=True)
class BuyingSignalIntent:
    """Causal signal emitted by an Engine A options buying strategy."""

    strategy: BuyingStrategyName
    bar_index: int
    timestamp_utc: datetime
    bias: Literal["bullish", "bearish"]
    option_type: Literal["CE", "PE"]
    regime: str
    stop_loss_pct: float
    target_pct: float
    reason: str


def _is_entry_window(ts_utc: datetime) -> bool:
    t_ist = ts_utc.astimezone(IST).time()
    return ENTRY_START_IST <= t_ist <= ENTRY_END_IST


def generate_buying_signals(
    *,
    strategy: BuyingStrategyName,
    bars: list[BarPoint],
    timestamps_utc: list[datetime],
    regimes: list[RegimeSnapshot] | None = None,
) -> list[BuyingSignalIntent]:
    """Generate strictly causal intraday Engine A signals for a single strategy."""
    if len(bars) != len(timestamps_utc) or not bars:
        return []

    regime_list = regimes or classify_market_regimes(bars)
    closes = [b.close for b in bars]
    volumes = [b.volume for b in bars]
    ema20 = ema_series(closes, 20)
    ema50 = ema_series(closes, 50)
    atr14 = atr_series(bars, 14)
    rsi14 = rsi_series(closes, 14)
    vwap_stats = intraday_vwap_series(bars)
    bbw_stats = bollinger_bandwidth_series(closes, 20)
    bbw_vals: list[float | None] = [x[3] if x is not None else None for x in bbw_stats]
    bbw_rank = rolling_percentile_rank(bbw_vals, 50)
    vol_z = rolling_zscore(volumes, 20)
    plus_di, minus_di = (
        di_series(bars, 14) if strategy == "rsi_di_ema_channel" else ([], [])
    )
    ema_high33 = (
        ema_series([b.high for b in bars], 33) if strategy == "rsi_di_ema_channel" else []
    )
    ema_low33 = (
        ema_series([b.low for b in bars], 33) if strategy == "rsi_di_ema_channel" else []
    )

    signals: list[BuyingSignalIntent] = []
    or_high: float | None = None
    or_low: float | None = None
    cur_day = None

    for i, b in enumerate(bars):
        ts = timestamps_utc[i]
        t_ist = ts.astimezone(IST).time()
        if b.session_date != cur_day:
            cur_day = b.session_date
            or_high = None
            or_low = None

        if time(9, 15) <= t_ist <= time(9, 30):
            or_high = b.high if or_high is None else max(or_high, b.high)
            or_low = b.low if or_low is None else min(or_low, b.low)
            continue

        if not _is_entry_window(ts):
            continue

        reg = regime_list[i]
        if reg.regime == "uncertain":
            continue

        atr = atr14[i]
        if atr is None or atr <= 0:
            continue

        if strategy == "orb_breakout" and or_high is not None and or_low is not None:
            vz = vol_z[i]
            if vz is not None and vz > 0.5:
                if b.close > or_high + (0.15 * atr) and reg.trend_bias != "bearish":
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bullish",
                            option_type="CE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="ORB upside breakout with volume confirmation",
                        )
                    )
                elif b.close < or_low - (0.15 * atr) and reg.trend_bias != "bullish":
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bearish",
                            option_type="PE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="ORB downside breakout with volume confirmation",
                        )
                    )

        elif strategy == "vwap_continuation":
            vwap, vwap_std = vwap_stats[i]
            e20, e50 = ema20[i], ema50[i]
            if e20 is not None and e50 is not None:
                band = max(vwap_std * 0.25, 0.1 * atr)
                if reg.regime == "bullish_trend" and abs(b.low - vwap) <= band and b.close > vwap:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bullish",
                            option_type="CE",
                            regime=reg.regime,
                            stop_loss_pct=0.22,
                            target_pct=0.45,
                            reason="Bullish VWAP pullback reclaim",
                        )
                    )
                elif reg.regime == "bearish_trend" and abs(b.high - vwap) <= band and b.close < vwap:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bearish",
                            option_type="PE",
                            regime=reg.regime,
                            stop_loss_pct=0.22,
                            target_pct=0.45,
                            reason="Bearish VWAP pullback rejection",
                        )
                    )

        elif strategy == "volatility_expansion" and i > 0:
            prev_rank = bbw_rank[i - 1]
            bb = bbw_stats[i]
            if prev_rank is not None and prev_rank <= 25.0 and bb is not None:
                _mid, upper, lower, _bw = bb
                if b.close > upper:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bullish",
                            option_type="CE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.55,
                            reason="Volatility squeeze upside expansion",
                        )
                    )
                elif b.close < lower:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bearish",
                            option_type="PE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.55,
                            reason="Volatility squeeze downside expansion",
                        )
                    )

        elif strategy == "momentum_directional":
            r = rsi14[i]
            vz = vol_z[i]
            if r is not None and vz is not None and vz > 0.3:
                if r >= 62.0 and reg.regime == "bullish_trend":
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bullish",
                            option_type="CE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="Strong bullish RSI + volume momentum",
                        )
                    )
                elif r <= 38.0 and reg.regime == "bearish_trend":
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bearish",
                            option_type="PE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="Strong bearish RSI + volume momentum",
                        )
                    )

        elif strategy == "rsi_di_ema_channel":
            if i == 0:
                continue
            r = rsi14[i]
            pdi = plus_di[i]
            mdi = minus_di[i]
            eh = ema_high33[i]
            eh_prev = ema_high33[i - 1]
            el = ema_low33[i]
            el_prev = ema_low33[i - 1]
            prev_close = bars[i - 1].close
            if (
                r is not None
                and pdi is not None
                and mdi is not None
                and eh is not None
                and eh_prev is not None
                and el is not None
                and el_prev is not None
            ):
                if r > 55.0 and pdi > mdi and prev_close <= eh_prev and b.close > eh:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bullish",
                            option_type="CE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="RSI>55, +DI>-DI, close crossed above 33 EMA High",
                        )
                    )
                elif r < 45.0 and mdi > pdi and prev_close >= el_prev and b.close < el:
                    signals.append(
                        BuyingSignalIntent(
                            strategy=strategy,
                            bar_index=i,
                            timestamp_utc=ts,
                            bias="bearish",
                            option_type="PE",
                            regime=reg.regime,
                            stop_loss_pct=0.25,
                            target_pct=0.50,
                            reason="RSI<45, -DI>+DI, close crossed below 33 EMA Low",
                        )
                    )
    return signals
