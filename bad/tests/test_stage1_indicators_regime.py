from datetime import date, timedelta

from app.domains.indicators.causal import (
    BarPoint,
    adx_series,
    atr_series,
    ema_series,
    intraday_vwap_series,
    rsi_series,
)
from app.domains.market_regime.classifier import classify_market_regimes


def _make_synthetic_bars(count: int) -> list[BarPoint]:
    base_date = date(2025, 1, 2)
    bars: list[BarPoint] = []
    price = 24000.0
    for i in range(count):
        day = base_date + timedelta(days=i // 20)
        price += 8.0 if (i // 20) % 2 == 0 else -5.0
        bars.append(
            BarPoint(
                session_date=day,
                open=price - 4.0,
                high=price + 12.0,
                low=price - 10.0,
                close=price,
                volume=10000.0 + (i * 25.0),
            )
        )
    return bars


def test_indicators_and_regime_have_zero_lookahead_bias() -> None:
    full_bars = _make_synthetic_bars(120)
    prefix_bars = full_bars[:80]

    full_ema = ema_series([b.close for b in full_bars], 20)
    prefix_ema = ema_series([b.close for b in prefix_bars], 20)
    assert full_ema[:80] == prefix_ema

    full_rsi = rsi_series([b.close for b in full_bars], 14)
    prefix_rsi = rsi_series([b.close for b in prefix_bars], 14)
    assert full_rsi[:80] == prefix_rsi

    full_atr = atr_series(full_bars, 14)
    prefix_atr = atr_series(prefix_bars, 14)
    assert full_atr[:80] == prefix_atr

    full_adx = adx_series(full_bars, 14)
    prefix_adx = adx_series(prefix_bars, 14)
    assert full_adx[:80] == prefix_adx

    full_vwap = intraday_vwap_series(full_bars)
    prefix_vwap = intraday_vwap_series(prefix_bars)
    assert full_vwap[:80] == prefix_vwap

    full_regimes = classify_market_regimes(full_bars)
    prefix_regimes = classify_market_regimes(prefix_bars)
    assert full_regimes[:80] == prefix_regimes
