from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from math import sqrt


@dataclass(frozen=True, slots=True)
class OptionsTradeRecord:
    strategy: str
    engine_type: str
    regime: str
    entry_time: datetime
    exit_time: datetime
    gross_pnl: Decimal
    total_charges: Decimal
    slippage_cost: Decimal
    net_pnl: Decimal
    capital_used: Decimal
    margin_used: Decimal
    entry_price: Decimal = Decimal(0)
    exit_price: Decimal = Decimal(0)
    quantity: int = 0


@dataclass(frozen=True, slots=True)
class RegimePerformance:
    regime: str
    trades: int
    win_rate_pct: Decimal
    net_pnl: Decimal


@dataclass(frozen=True, slots=True)
class StrategyEvaluationReport:
    strategy: str
    engine_type: str
    initial_capital: Decimal
    total_trades: int
    gross_pnl: Decimal
    net_pnl: Decimal
    net_return_pct: Decimal
    win_rate_pct: Decimal
    profit_factor: Decimal
    expectancy: Decimal
    max_drawdown_pct: Decimal
    sharpe_ratio: Decimal
    sortino_ratio: Decimal
    avg_winning_trade: Decimal
    avg_losing_trade: Decimal
    max_consecutive_losses: int
    avg_capital_utilization_pct: Decimal
    avg_margin_utilization_pct: Decimal
    total_charges: Decimal
    total_slippage: Decimal
    regime_breakdown: list[RegimePerformance]
    passed_validation: bool
    rejection_reasons: list[str]


def _q2(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _q4(v: Decimal) -> Decimal:
    return v.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def evaluate_trades(
    *,
    strategy: str,
    engine_type: str,
    initial_capital: Decimal,
    trades: list[OptionsTradeRecord],
) -> StrategyEvaluationReport:
    """Compute institutional performance metrics and validation/rejection checks."""
    n = len(trades)
    if n == 0:
        return StrategyEvaluationReport(
            strategy=strategy,
            engine_type=engine_type,
            initial_capital=initial_capital,
            total_trades=0,
            gross_pnl=Decimal(0),
            net_pnl=Decimal(0),
            net_return_pct=Decimal(0),
            win_rate_pct=Decimal(0),
            profit_factor=Decimal(0),
            expectancy=Decimal(0),
            max_drawdown_pct=Decimal(0),
            sharpe_ratio=Decimal(0),
            sortino_ratio=Decimal(0),
            avg_winning_trade=Decimal(0),
            avg_losing_trade=Decimal(0),
            max_consecutive_losses=0,
            avg_capital_utilization_pct=Decimal(0),
            avg_margin_utilization_pct=Decimal(0),
            total_charges=Decimal(0),
            total_slippage=Decimal(0),
            regime_breakdown=[],
            passed_validation=False,
            rejection_reasons=["Insufficient trades (< 30 out-of-sample trades)"],
        )

    gross_pnl = sum((t.gross_pnl for t in trades), Decimal(0))
    net_pnl = sum((t.net_pnl for t in trades), Decimal(0))
    total_charges = sum((t.total_charges for t in trades), Decimal(0))
    total_slippage = sum((t.slippage_cost for t in trades), Decimal(0))

    wins = [t.net_pnl for t in trades if t.net_pnl > 0]
    losses = [abs(t.net_pnl) for t in trades if t.net_pnl < 0]

    win_rate = (Decimal(len(wins)) / Decimal(n)) * Decimal(100)
    sum_wins = sum(wins, Decimal(0))
    sum_losses = sum(losses, Decimal(0))
    profit_factor = (sum_wins / sum_losses) if sum_losses > 0 else sum_wins
    expectancy = net_pnl / Decimal(n)
    avg_win = (sum_wins / Decimal(len(wins))) if wins else Decimal(0)
    avg_loss = (sum_losses / Decimal(len(losses))) if losses else Decimal(0)

    # Max drawdown & consecutive losses
    equity = initial_capital
    peak = initial_capital
    max_dd = Decimal(0)
    consec_losses = 0
    max_consec_losses = 0

    returns_float: list[float] = []
    for t in trades:
        ret = float(t.net_pnl / initial_capital) if initial_capital > 0 else 0.0
        returns_float.append(ret)
        equity += t.net_pnl
        peak = max(peak, equity)
        if peak > 0:
            dd = ((peak - equity) / peak) * Decimal(100)
            max_dd = max(max_dd, dd)

        if t.net_pnl < 0:
            consec_losses += 1
            max_consec_losses = max(max_consec_losses, consec_losses)
        else:
            consec_losses = 0

    mean_ret = sum(returns_float) / n
    var_ret = sum((r - mean_ret) ** 2 for r in returns_float) / max(1, n - 1)
    std_ret = sqrt(var_ret)
    downside = [min(0.0, r) ** 2 for r in returns_float]
    downside_dev = sqrt(sum(downside) / max(1, n - 1))

    # Annualize assuming ~252 trading sessions
    sharpe = (mean_ret / std_ret) * sqrt(252) if std_ret > 0 else 0.0
    sortino = (mean_ret / downside_dev) * sqrt(252) if downside_dev > 0 else 0.0

    avg_cap_util = (
        sum((t.capital_used for t in trades), Decimal(0)) / Decimal(n) / initial_capital
    ) * Decimal(100)
    avg_mar_util = (
        sum((t.margin_used for t in trades), Decimal(0)) / Decimal(n) / initial_capital
    ) * Decimal(100)

    by_regime: dict[str, list[OptionsTradeRecord]] = {}
    for t in trades:
        by_regime.setdefault(t.regime, []).append(t)
    regime_perf = [
        RegimePerformance(
            regime=reg,
            trades=len(items),
            win_rate_pct=_q2(
                (Decimal(sum(1 for x in items if x.net_pnl > 0)) / Decimal(len(items)))
                * Decimal(100)
            ),
            net_pnl=_q2(sum((x.net_pnl for x in items), Decimal(0))),
        )
        for reg, items in sorted(by_regime.items())
    ]

    rejections: list[str] = []
    if n < 30:
        rejections.append(f"Insufficient sample size ({n} < 30 trades)")
    if profit_factor < Decimal("1.25"):
        rejections.append(f"Profit factor {_q2(profit_factor)} < 1.25")
    if Decimal(str(sharpe)) < Decimal("0.8"):
        rejections.append(f"Sharpe ratio {_q2(Decimal(str(sharpe)))} < 0.80")
    if expectancy <= Decimal(0):
        rejections.append("Non-positive expectancy")

    return StrategyEvaluationReport(
        strategy=strategy,
        engine_type=engine_type,
        initial_capital=initial_capital,
        total_trades=n,
        gross_pnl=_q2(gross_pnl),
        net_pnl=_q2(net_pnl),
        net_return_pct=_q4((net_pnl / initial_capital) * Decimal(100)),
        win_rate_pct=_q2(win_rate),
        profit_factor=_q4(profit_factor),
        expectancy=_q2(expectancy),
        max_drawdown_pct=_q4(max_dd),
        sharpe_ratio=_q4(Decimal(str(sharpe))),
        sortino_ratio=_q4(Decimal(str(sortino))),
        avg_winning_trade=_q2(avg_win),
        avg_losing_trade=_q2(avg_loss),
        max_consecutive_losses=max_consec_losses,
        avg_capital_utilization_pct=_q2(avg_cap_util),
        avg_margin_utilization_pct=_q2(avg_mar_util),
        total_charges=_q2(total_charges),
        total_slippage=_q2(total_slippage),
        regime_breakdown=regime_perf,
        passed_validation=len(rejections) == 0,
        rejection_reasons=rejections,
    )
