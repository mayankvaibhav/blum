from datetime import datetime, time
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from app.domains.buying_strategy.engine import BuyingSignalIntent
from app.domains.options_selector.selector import (
    OptionContractSnapshot,
    select_defined_risk_spread,
    select_option_for_buying,
)
from app.domains.research.cost_model import IndianCostConfig, calculate_round_trip_costs
from app.domains.research.performance_metrics import (
    OptionsTradeRecord,
    StrategyEvaluationReport,
    evaluate_trades,
)
from app.domains.selling_strategy.engine import SellingSignalIntent

IST = ZoneInfo("Asia/Kolkata")
EOD_SQUAREOFF_IST = time(15, 15)


def run_buying_options_backtest(
    *,
    strategy_name: str,
    signals: list[BuyingSignalIntent],
    timestamps_utc: list[datetime],
    option_chains_by_bar: list[list[OptionContractSnapshot]],
    initial_capital: Decimal,
    risk_per_trade_pct: Decimal = Decimal("0.015"),
    cost_config: IndianCostConfig | None = None,
) -> StrategyEvaluationReport:
    """Independently backtest Engine A (Options Buying) over historical option chains."""
    signal_by_bar = {s.bar_index: s for s in signals}
    trades: list[OptionsTradeRecord] = []

    in_pos = False
    active_symbol = ""
    active_qty = 0
    active_entry_price = Decimal(0)
    active_entry_time: datetime | None = None
    active_regime = "uncertain"
    active_sl_price = Decimal(0)
    active_tp_price = Decimal(0)
    active_cap = Decimal(0)

    for i, ts in enumerate(timestamps_utc):
        chain = option_chains_by_bar[i] if i < len(option_chains_by_bar) else []
        t_ist = ts.astimezone(IST).time()

        if in_pos:
            contract = next((c for c in chain if c.symbol == active_symbol), None)
            cur_price = contract.ltp if contract is not None else active_entry_price

            should_exit = (
                t_ist >= EOD_SQUAREOFF_IST
                or cur_price <= active_sl_price
                or cur_price >= active_tp_price
            )
            if should_exit and active_entry_time is not None:
                buy_val = active_entry_price * Decimal(active_qty)
                sell_val = cur_price * Decimal(active_qty)
                gross = (sell_val - buy_val).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                costs = calculate_round_trip_costs(
                    buy_value=buy_val, sell_value=sell_val, config=cost_config
                )
                net = gross - costs.total_charges - costs.slippage_cost
                trades.append(
                    OptionsTradeRecord(
                        strategy=strategy_name,
                        engine_type="buying",
                        regime=active_regime,
                        entry_time=active_entry_time,
                        exit_time=ts,
                        gross_pnl=gross,
                        total_charges=costs.total_charges,
                        slippage_cost=costs.slippage_cost,
                        net_pnl=net,
                        capital_used=active_cap,
                        margin_used=active_cap,
                        entry_price=active_entry_price,
                        exit_price=cur_price,
                        quantity=active_qty,
                    )
                )
                in_pos = False
                continue

        if not in_pos and i in signal_by_bar and t_ist < EOD_SQUAREOFF_IST:
            sig = signal_by_bar[i]
            trade_cap = initial_capital * risk_per_trade_pct * Decimal(4)
            picked = select_option_for_buying(
                chain,
                option_type=sig.option_type,
                max_capital=trade_cap,
            )
            if picked is not None:
                in_pos = True
                active_symbol = picked.contract.symbol
                active_qty = picked.quantity
                active_entry_price = picked.contract.ask
                active_entry_time = ts
                active_regime = sig.regime
                active_sl_price = active_entry_price * Decimal(str(1.0 - sig.stop_loss_pct))
                active_tp_price = active_entry_price * Decimal(str(1.0 + sig.target_pct))
                active_cap = active_entry_price * Decimal(active_qty)

    return evaluate_trades(
        strategy=strategy_name,
        engine_type="buying",
        initial_capital=initial_capital,
        trades=trades,
    )


def run_selling_options_backtest(
    *,
    strategy_name: str,
    signals: list[SellingSignalIntent],
    timestamps_utc: list[datetime],
    option_chains_by_bar: list[list[OptionContractSnapshot]],
    initial_capital: Decimal,
    spread_width: Decimal = Decimal(100),
    risk_per_trade_pct: Decimal = Decimal("0.015"),
    max_margin_pct: Decimal = Decimal("0.65"),
    cost_config: IndianCostConfig | None = None,
) -> StrategyEvaluationReport:
    """Independently backtest Engine B (Defined-Risk Credit Spreads) with both legs."""
    signal_by_bar = {s.bar_index: s for s in signals}
    trades: list[OptionsTradeRecord] = []

    in_pos = False
    short_sym = ""
    long_sym = ""
    active_qty = 0
    entry_credit_per_unit = Decimal(0)
    active_entry_time: datetime | None = None
    active_regime = "uncertain"
    active_margin = Decimal(0)
    active_max_loss = Decimal(0)
    target_profit_pct = Decimal("0.55")
    stop_mult = Decimal("1.75")

    for i, ts in enumerate(timestamps_utc):
        chain = option_chains_by_bar[i] if i < len(option_chains_by_bar) else []
        t_ist = ts.astimezone(IST).time()

        if in_pos:
            s_leg = next((c for c in chain if c.symbol == short_sym), None)
            l_leg = next((c for c in chain if c.symbol == long_sym), None)
            if s_leg is not None and l_leg is not None:
                # Cost to close spread: buy short leg at ask, sell long leg at bid
                close_debit = s_leg.ask - l_leg.bid
            else:
                close_debit = entry_credit_per_unit

            pnl_per_unit = entry_credit_per_unit - close_debit
            tp_hit = pnl_per_unit >= (entry_credit_per_unit * target_profit_pct)
            sl_hit = close_debit >= (entry_credit_per_unit * stop_mult)

            if (t_ist >= EOD_SQUAREOFF_IST or tp_hit or sl_hit) and active_entry_time is not None:
                gross = (pnl_per_unit * Decimal(active_qty)).quantize(
                    Decimal("0.01"), rounding=ROUND_HALF_UP
                )
                gross = max(gross, -active_max_loss)
                # 2-leg round trip = 4 order legs (sell/buy open + buy/sell close)
                leg_costs = calculate_round_trip_costs(
                    buy_value=close_debit * Decimal(active_qty),
                    sell_value=entry_credit_per_unit * Decimal(active_qty),
                    config=cost_config,
                )
                total_charges = leg_costs.total_charges * Decimal(2)
                net = gross - total_charges - leg_costs.slippage_cost
                trades.append(
                    OptionsTradeRecord(
                        strategy=strategy_name,
                        engine_type="selling",
                        regime=active_regime,
                        entry_time=active_entry_time,
                        exit_time=ts,
                        gross_pnl=gross,
                        total_charges=total_charges,
                        slippage_cost=leg_costs.slippage_cost,
                        net_pnl=net,
                        capital_used=active_max_loss,
                        margin_used=active_margin,
                    )
                )
                in_pos = False
                continue

        if not in_pos and i in signal_by_bar and t_ist < EOD_SQUAREOFF_IST:
            sig = signal_by_bar[i]
            if sig.strategy not in {"bull_put_spread", "bear_call_spread"}:
                continue
            picked = select_defined_risk_spread(
                chain,
                strategy_kind=sig.strategy,
                spread_width=spread_width,
                max_risk_budget=initial_capital * risk_per_trade_pct,
                max_margin_budget=initial_capital * max_margin_pct,
            )
            if picked is not None:
                in_pos = True
                short_sym = picked.short_leg.symbol
                long_sym = picked.long_leg.symbol
                active_qty = picked.quantity
                entry_credit_per_unit = picked.net_credit_per_unit
                active_entry_time = ts
                active_regime = sig.regime
                active_margin = picked.estimated_margin
                active_max_loss = picked.max_loss
                target_profit_pct = Decimal(str(sig.target_profit_pct_of_credit))
                stop_mult = Decimal(str(sig.stop_loss_multiple_of_credit))

    return evaluate_trades(
        strategy=strategy_name,
        engine_type="selling",
        initial_capital=initial_capital,
        trades=trades,
    )
