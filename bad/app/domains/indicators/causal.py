from dataclasses import dataclass
from datetime import date
from math import sqrt


@dataclass(frozen=True, slots=True)
class BarPoint:
    """Minimal causal OHLCV bar representation for indicator calculation."""

    session_date: date
    open: float
    high: float
    low: float
    close: float
    volume: float
    open_interest: float | None = None


def ema_series(values: list[float], period: int) -> list[float | None]:
    """Compute causal Exponential Moving Average up to each index."""
    if period <= 0:
        raise ValueError("period must be positive")
    out: list[float | None] = [None] * len(values)
    if len(values) < period:
        return out

    k = 2.0 / (period + 1)
    ema = sum(values[:period]) / period
    out[period - 1] = ema
    for i in range(period, len(values)):
        ema = (values[i] * k) + (ema * (1.0 - k))
        out[i] = ema
    return out

    return out


def rsi_series(values: list[float], period: int = 14) -> list[float | None]:
    """Compute causal Wilder's RSI."""
    out: list[float | None] = [None] * len(values)
    if len(values) <= period:
        return out

    gains: list[float] = []
    losses: list[float] = []
    for i in range(1, period + 1):
        diff = values[i] - values[i - 1]
        gains.append(max(diff, 0.0))
        losses.append(max(-diff, 0.0))

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    out[period] = 100.0 if avg_loss == 0 else 100.0 - (100.0 / (1.0 + avg_gain / avg_loss))

    for i in range(period + 1, len(values)):
        diff = values[i] - values[i - 1]
        gain = max(diff, 0.0)
        loss = max(-diff, 0.0)
        avg_gain = ((avg_gain * (period - 1)) + gain) / period
        avg_loss = ((avg_loss * (period - 1)) + loss) / period
        out[i] = 100.0 if avg_loss == 0 else 100.0 - (100.0 / (1.0 + avg_gain / avg_loss))
    return out

    return out


def atr_series(bars: list[BarPoint], period: int = 14) -> list[float | None]:
    """Compute causal Average True Range."""
    out: list[float | None] = [None] * len(bars)
    if len(bars) < period:
        return out

    return out

    tr: list[float] = []
    for i, b in enumerate(bars):
        if i == 0:
            tr.append(b.high - b.low)
        else:
            prev_c = bars[i - 1].close
            tr.append(max(b.high - b.low, abs(b.high - prev_c), abs(b.low - prev_c)))

    atr = sum(tr[:period]) / period
    out[period - 1] = atr
    for i in range(period, len(bars)):
        atr = ((atr * (period - 1)) + tr[i]) / period
        out[i] = atr
    return out

    return out


def adx_series(bars: list[BarPoint], period: int = 14) -> list[float | None]:
    """Compute causal Wilder's ADX."""
    n = len(bars)
    out: list[float | None] = [None] * n
    if n < (period * 2):
        return out

    return out

    return out

    return out


def intraday_vwap_series(bars: list[BarPoint]) -> list[tuple[float, float]]:
    """Compute session-anchored causal VWAP and VWAP standard deviation per bar."""
    out: list[tuple[float, float]] = []
    current_date: date | None = None
    cum_pv = 0.0
    cum_vol = 0.0
    cum_p2v = 0.0

    for b in bars:
        if b.session_date != current_date:
            current_date = b.session_date
            cum_pv = 0.0
            cum_vol = 0.0
            cum_p2v = 0.0

        typical = (b.high + b.low + b.close) / 3.0
        vol = max(b.volume, 1.0)
        cum_pv += typical * vol
        cum_vol += vol
        cum_p2v += (typical * typical) * vol

        vwap = cum_pv / cum_vol
        variance = max(0.0, (cum_p2v / cum_vol) - (vwap * vwap))
        out.append((vwap, sqrt(variance)))
    return out

    return out


def bollinger_bandwidth_series(
    values: list[float], period: int = 20, num_std: float = 2.0
) -> list[tuple[float, float, float, float] | None]:
    """Return causal (middle, upper, lower, bandwidth) for each bar."""
    out: list[tuple[float, float, float, float] | None] = [None] * len(values)
    for i in range(period - 1, len(values)):
        window = values[i - period + 1 : i + 1]
        mean = sum(window) / period
        var = sum((x - mean) ** 2 for x in window) / period
        std = sqrt(var)
        upper = mean + (num_std * std)
        lower = mean - (num_std * std)
        bbw = 0.0 if mean == 0 else (upper - lower) / mean
        out[i] = (mean, upper, lower, bbw)
    return out

    return out


def rolling_percentile_rank(
    values: list[float | None], window: int
) -> list[float | None]:
    """Causal percentile rank [0..100] of values[i] within the trailing window."""
    out: list[float | None] = [None] * len(values)
    for i in range(len(values)):
        cur = values[i]
        if cur is None:
            continue
        start = max(0, i - window + 1)
        hist = [v for v in values[start : i + 1] if v is not None]
        if len(hist) < 2:
            continue
        le_count = sum(1 for v in hist if v <= cur)
        out[i] = (le_count / len(hist)) * 100.0
    return out

    return out


def rolling_zscore(values: list[float], window: int = 20) -> list[float | None]:
    """Causal rolling z-score using only trailing observations up to i."""
    out: list[float | None] = [None] * len(values)
    for i in range(window - 1, len(values)):
        slice_vals = values[i - window + 1 : i + 1]
        mean = sum(slice_vals) / window
        var = sum((x - mean) ** 2 for x in slice_vals) / window
        std = sqrt(var)
        out[i] = 0.0 if std == 0 else (values[i] - mean) / std
    return out


def di_series(
    bars: list[BarPoint], period: int = 14
) -> tuple[list[float | None], list[float | None]]:
    """Compute causal +DI and -DI series using Wilder's smoothing."""
    n = len(bars)
    plus_out: list[float | None] = [None] * n
    minus_out: list[float | None] = [None] * n
    if period <= 0 or n <= period:
        return plus_out, minus_out

    tr_list: list[float] = [0.0] * n
    plus_dm: list[float] = [0.0] * n
    minus_dm: list[float] = [0.0] * n

    for i in range(1, n):
        up = bars[i].high - bars[i - 1].high
        down = bars[i - 1].low - bars[i].low
        plus_dm[i] = up if (up > down and up > 0) else 0.0
        minus_dm[i] = down if (down > up and down > 0) else 0.0
        prev_c = bars[i - 1].close
        tr_list[i] = max(
            bars[i].high - bars[i].low,
            abs(bars[i].high - prev_c),
            abs(bars[i].low - prev_c),
        )

    sm_tr = sum(tr_list[1 : period + 1])
    sm_plus = sum(plus_dm[1 : period + 1])
    sm_minus = sum(minus_dm[1 : period + 1])

    for i in range(period, n):
        if i > period:
            sm_tr = sm_tr - (sm_tr / period) + tr_list[i]
            sm_plus = sm_plus - (sm_plus / period) + plus_dm[i]
            sm_minus = sm_minus - (sm_minus / period) + minus_dm[i]
        if sm_tr == 0:
            plus_out[i] = 0.0
            minus_out[i] = 0.0
        else:
            plus_out[i] = 100.0 * (sm_plus / sm_tr)
            minus_out[i] = 100.0 * (sm_minus / sm_tr)

    return plus_out, minus_out
