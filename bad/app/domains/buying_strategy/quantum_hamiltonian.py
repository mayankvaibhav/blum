"""Causal Quantum Hamiltonian NIFTY 50 options buying strategy."""

from datetime import datetime, time
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from app.domains.indicators.causal import BarPoint, rolling_percentile_rank
from app.domains.options_selector.selector import OptionContractSnapshot, select_option_for_buying
from app.domains.research.cost_model import IndianCostConfig, calculate_round_trip_costs
from app.domains.research.performance_metrics import (
    OptionsTradeRecord,
    StrategyEvaluationReport,
    evaluate_trades,
)

IST = ZoneInfo("Asia/Kolkata")
Q_START_IST = time(10, 15)
Q_END_IST = time(14, 15)
EOD_IST = time(15, 15)


def run_quantum_hamiltonian_backtest(
    *,
    spot_bars: list[BarPoint],
    timestamps_utc: list[datetime],
    option_chains_by_bar: list[list[OptionContractSnapshot]],
    initial_capital: Decimal = Decimal("100000.00"),
    cost_config: IndianCostConfig | None = None,
    trade_sink: list[OptionsTradeRecord] | None = None,
) -> StrategyEvaluationReport:
    """Backtest the Quantum Hamiltonian options buying strategy with 30% trailing SL and 24/48/72% partial targets."""
    n = len(spot_bars)
    if n < 35:
        return evaluate_trades(
            strategy="quantum_hamiltonian",
            engine_type="buying",
            initial_capital=initial_capital,
            trades=[],
        )

    # Precompute causal series: spot return, PC volume ratio, ATM CE/PE IV, IV skew, and Hamiltonian curvature
    raw_sentiment: list[float | None] = [None] * n
    ce_iv_series: list[float | None] = [None] * n
    pe_iv_series: list[float | None] = [None] * n
    ce_hamiltonian: list[float | None] = [None] * n
    pe_hamiltonian: list[float | None] = [None] * n

    for i in range(n):
        ch = option_chains_by_bar[i]
        ce_list = sorted([c for c in ch if c.option_type == "CE" and c.iv is not None], key=lambda x: x.strike)
        pe_list = sorted([c for c in ch if c.option_type == "PE" and c.iv is not None], key=lambda x: x.strike)
        if not ce_list or not pe_list:
            continue

        spot_px = spot_bars[i].close
        atm_ce = min(ce_list, key=lambda c: abs(float(c.strike) - spot_px))
        atm_pe = min(pe_list, key=lambda c: abs(float(c.strike) - spot_px))
        ce_iv = atm_ce.iv or 15.0
        pe_iv = atm_pe.iv or 15.0
        ce_iv_series[i] = ce_iv
        pe_iv_series[i] = pe_iv

        ce_vol = sum(c.volume for c in ce_list)
        pe_vol = sum(c.volume for c in pe_list)
        pcr_vol = (pe_vol / ce_vol) if ce_vol > 0 else 1.0

        spot_ret = (
            (spot_bars[i].close - spot_bars[i - 1].close) / spot_bars[i - 1].close
            if i > 0 and spot_bars[i - 1].close > 0
            else 0.0
        )
        iv_skew = ce_iv - pe_iv
        # Higher sentiment -> bullish (high spot return, lower PCR, positive skew)
        raw_sentiment[i] = (spot_ret * 100.0) - (pcr_vol - 1.0) + (iv_skew * 0.05)

        # Kinetic energy: cross-strike IV curvature (second derivative) + temporal IV acceleration
        ce_curv = (ce_list[-1].iv - 2.0 * ce_iv + ce_list[0].iv) if len(ce_list) >= 3 else 0.0  # type: ignore[operator]
        pe_curv = (pe_list[-1].iv - 2.0 * pe_iv + pe_list[0].iv) if len(pe_list) >= 3 else 0.0  # type: ignore[operator]

        # Potential energy: normalized OI + volume liquidity pressure
        ce_pot = (atm_ce.oi / 1_000_000.0) * 0.1 + (atm_ce.volume / 1_000_000.0) * 0.1
        pe_pot = (atm_pe.oi / 1_000_000.0) * 0.1 + (atm_pe.volume / 1_000_000.0) * 0.1

        ce_hamiltonian[i] = ce_curv + ce_pot
        pe_hamiltonian[i] = pe_curv + pe_pot

    alpha1_rank = rolling_percentile_rank(raw_sentiment, window=30)

    trades: list[OptionsTradeRecord] = []
    in_pos = False
    sym = ""
    rem_qty = 0
    init_qty = 0
    ep = Decimal(0)
    et: datetime | None = None
    peak_px = Decimal(0)
    t1_done = False
    t2_done = False
    t3_done = False

    def _record_exit(exit_qty: int, exit_px: Decimal, ts_exit: datetime) -> None:
        if exit_qty <= 0 or et is None:
            return
        bv = ep * Decimal(exit_qty)
        sv = exit_px * Decimal(exit_qty)
        gr = (sv - bv).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        cst = calculate_round_trip_costs(buy_value=bv, sell_value=sv, config=cost_config)
        trades.append(
            OptionsTradeRecord(
                strategy="quantum_hamiltonian",
                engine_type="buying",
                regime="quantum",
                entry_time=et,
                exit_time=ts_exit,
                gross_pnl=gr,
                total_charges=cst.total_charges,
                slippage_cost=cst.slippage_cost,
                net_pnl=gr - cst.total_charges - cst.slippage_cost,
                capital_used=bv,
                margin_used=bv,
                entry_price=ep,
                exit_price=exit_px,
                quantity=exit_qty,
            )
        )

    for i in range(2, n):
        ts = timestamps_utc[i]
        t_ist = ts.astimezone(IST).time()
        ch = option_chains_by_bar[i]

        if in_pos:
            c = next((x for x in ch if x.symbol == sym), None)
            cp = c.ltp if c is not None else ep
            peak_px = max(peak_px, cp)
            trail_sl = peak_px * Decimal("0.70")  # 30% trailing SL

            # Scaled targets: 24%, 48%, 72%
            if not t1_done and cp >= ep * Decimal("1.24") and rem_qty > 0:
                q_part = max(1, init_qty // 3)
                q_sell = min(q_part, rem_qty)
                _record_exit(q_sell, cp, ts)
                rem_qty -= q_sell
                t1_done = True

            if not t2_done and cp >= ep * Decimal("1.48") and rem_qty > 0:
                q_part = max(1, init_qty // 3)
                q_sell = min(q_part, rem_qty)
                _record_exit(q_sell, cp, ts)
                rem_qty -= q_sell
                t2_done = True

            if not t3_done and cp >= ep * Decimal("1.72") and rem_qty > 0:
                _record_exit(rem_qty, cp, ts)
                rem_qty = 0
                t3_done = True

            if rem_qty > 0 and (t_ist >= EOD_IST or cp <= trail_sl):
                _record_exit(rem_qty, cp, ts)
                rem_qty = 0

            if rem_qty <= 0:
                in_pos = False
            continue

        # Entry window: 10:15 AM to 2:15 PM IST
        if t_ist < Q_START_IST or t_ist >= Q_END_IST:
            continue

        a1 = alpha1_rank[i]
        if a1 is None or ce_iv_series[i] is None or ce_iv_series[i - 1] is None:
            continue
        if pe_iv_series[i] is None or pe_iv_series[i - 1] is None:
            continue
        if ce_hamiltonian[i] is None or pe_hamiltonian[i] is None:
            continue

        ce_iv_mom = ce_iv_series[i] - ce_iv_series[i - 1]  # type: ignore[operator]
        pe_iv_mom = pe_iv_series[i] - pe_iv_series[i - 1]  # type: ignore[operator]

        opt_type: str | None = None
        if a1 < 0.20 and ce_iv_mom > 0 and (ce_hamiltonian[i] or 0.0) > 0:
            opt_type = "CE"
        elif a1 > 0.80 and pe_iv_mom < 0 and (pe_hamiltonian[i] or 0.0) > 0:
            opt_type = "PE"

        if opt_type is not None:
            pk = select_option_for_buying(
                ch,
                option_type=opt_type,  # type: ignore[arg-type]
                max_capital=initial_capital * Decimal("0.15"),
            )
            if pk is not None:
                in_pos = True
                sym = pk.contract.symbol
                init_qty = pk.quantity
                rem_qty = pk.quantity
                ep = pk.contract.ask
                peak_px = ep
                et = ts
                t1_done = False
                t2_done = False
                t3_done = False

    if trade_sink is not None:
        trade_sink.extend(trades)

    return evaluate_trades(
        strategy="quantum_hamiltonian",
        engine_type="buying",
        initial_capital=initial_capital,
        trades=trades,
    )
