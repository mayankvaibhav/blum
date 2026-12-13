from dataclasses import dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

from app.domains.market_data.models import MarketOHLC
from app.domains.research.cost_model import IndianCostConfig, calculate_round_trip_costs


@dataclass(frozen=True, slots=True)
class SimulatedTrade:
    side: str
    quantity: int
    entry_time: datetime
    exit_time: datetime
    entry_price: Decimal
    exit_price: Decimal
    gross_pnl: Decimal
    total_charges: Decimal
    slippage_cost: Decimal
    net_pnl: Decimal


@dataclass(frozen=True, slots=True)
class BacktestSummary:
    total_trades: int
    win_rate_pct: Decimal
    net_return_pct: Decimal
    net_pnl: Decimal
    max_drawdown_pct: Decimal
    avg_pnl: Decimal
    risk_reward_ratio: Decimal
    total_charges: Decimal
    total_slippage: Decimal
    trades: list[SimulatedTrade]


def _sma(values: list[Decimal], period: int) -> Decimal:
    window = values[-period:]
    return sum(window) / Decimal(len(window))


def run_sma_crossover_backtest(
    *,
    bars: list[MarketOHLC],
    initial_capital: Decimal,
    quantity: int,
    fast_period: int = 3,
    slow_period: int = 5,
    cost_config: IndianCostConfig | None = None,
) -> BacktestSummary:
    """Run a deterministic SMA crossover backtest over validated OHLC bars."""
    closes: list[Decimal] = []
    in_position = False
    entry_price = Decimal(0)
    entry_time: datetime | None = None
    trades: list[SimulatedTrade] = []

    equity = initial_capital
    peak_equity = initial_capital
    max_drawdown_pct = Decimal(0)

    for bar in bars:
        closes.append(bar.close)
        if len(closes) < slow_period:
            continue

        fast_sma = _sma(closes, fast_period)
        slow_sma = _sma(closes, slow_period)

        if not in_position and fast_sma > slow_sma:
            in_position = True
            entry_price = bar.close
            entry_time = bar.timestamp_utc
        elif in_position and fast_sma < slow_sma and entry_time is not None:
            exit_price = bar.close
            buy_val = entry_price * Decimal(quantity)
            sell_val = exit_price * Decimal(quantity)
            gross_pnl = (sell_val - buy_val).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            costs = calculate_round_trip_costs(
                buy_value=buy_val,
                sell_value=sell_val,
                config=cost_config,
            )
            net_pnl = gross_pnl - costs.total_charges - costs.slippage_cost
            trades.append(
                SimulatedTrade(
                    side="BUY",
                    quantity=quantity,
                    entry_time=entry_time,
                    exit_time=bar.timestamp_utc,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    gross_pnl=gross_pnl,
                    total_charges=costs.total_charges,
                    slippage_cost=costs.slippage_cost,
                    net_pnl=net_pnl,
                )
            )
            equity += net_pnl
            peak_equity = max(peak_equity, equity)
            if peak_equity > 0:
                dd = ((peak_equity - equity) / peak_equity) * Decimal(100)
                max_drawdown_pct = max(max_drawdown_pct, dd)
            in_position = False
            entry_time = None

    total_trades = len(trades)
    if total_trades == 0:
        return BacktestSummary(
            total_trades=0,
            win_rate_pct=Decimal(0),
            net_return_pct=Decimal(0),
            net_pnl=Decimal(0),
            max_drawdown_pct=Decimal(0),
            avg_pnl=Decimal(0),
            risk_reward_ratio=Decimal(0),
            total_charges=Decimal(0),
            total_slippage=Decimal(0),
            trades=[],
        )

    wins = [t.net_pnl for t in trades if t.net_pnl > 0]
    losses = [abs(t.net_pnl) for t in trades if t.net_pnl < 0]
    total_net_pnl = sum((t.net_pnl for t in trades), Decimal(0))
    total_charges = sum((t.total_charges for t in trades), Decimal(0))
    total_slippage = sum((t.slippage_cost for t in trades), Decimal(0))

    win_rate = (Decimal(len(wins)) / Decimal(total_trades)) * Decimal(100)
    net_return = (total_net_pnl / initial_capital) * Decimal(100)
    avg_pnl = total_net_pnl / Decimal(total_trades)

    avg_win = (sum(wins, Decimal(0)) / Decimal(len(wins))) if wins else Decimal(0)
    avg_loss = (sum(losses, Decimal(0)) / Decimal(len(losses))) if losses else Decimal(0)
    risk_reward = (avg_win / avg_loss) if avg_loss > 0 else avg_win

    return BacktestSummary(
        total_trades=total_trades,
        win_rate_pct=win_rate.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        net_return_pct=net_return.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        net_pnl=total_net_pnl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        max_drawdown_pct=max_drawdown_pct.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        avg_pnl=avg_pnl.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        risk_reward_ratio=risk_reward.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        total_charges=total_charges.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        total_slippage=total_slippage.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        trades=trades,
    )
