from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True, slots=True)
class OptionContractSnapshot:
    """Point-in-time option contract quote and Greeks for causal selection."""

    symbol: str
    strike: Decimal
    option_type: Literal["CE", "PE"]
    expiry_date: date
    ltp: Decimal
    bid: Decimal
    ask: Decimal
    delta: float | None
    iv: float | None
    gamma: float | None
    theta: float | None
    oi: int
    volume: int
    lot_size: int


@dataclass(frozen=True, slots=True)
class SelectedBuyingOption:
    contract: OptionContractSnapshot
    lots: int
    quantity: int
    estimated_capital: Decimal


@dataclass(frozen=True, slots=True)
class SelectedCreditSpread:
    strategy_kind: Literal["bull_put_spread", "bear_call_spread"]
    short_leg: OptionContractSnapshot
    long_leg: OptionContractSnapshot
    lots: int
    quantity: int
    net_credit_per_unit: Decimal
    max_profit: Decimal
    max_loss: Decimal
    estimated_margin: Decimal


@dataclass(frozen=True, slots=True)
class SelectedIronCondor:
    put_spread: SelectedCreditSpread
    call_spread: SelectedCreditSpread
    lots: int
    total_net_credit: Decimal
    max_profit: Decimal
    max_loss: Decimal
    estimated_margin: Decimal


def _is_liquid_and_tight(
    c: OptionContractSnapshot,
    *,
    min_oi: int = 50000,
    min_volume: int = 1000,
    max_spread_pct: float = 0.02,
    max_spread_abs: Decimal = Decimal("3.00"),
) -> bool:
    if c.ltp <= 0 or c.bid <= 0 or c.ask < c.bid:
        return False
    if c.oi < min_oi or c.volume < min_volume:
        return False
    spread = c.ask - c.bid
    mid = (c.ask + c.bid) / Decimal(2)
    return not (spread > max_spread_abs and (mid <= 0 or float(spread / mid) > max_spread_pct))


def select_option_for_buying(
    chain: list[OptionContractSnapshot],
    *,
    option_type: Literal["CE", "PE"],
    max_capital: Decimal,
    min_delta: float = 0.40,
    max_delta: float = 0.70,
    min_oi: int = 50000,
    min_volume: int = 1000,
) -> SelectedBuyingOption | None:
    """Select an affordable, liquid CE/PE contract matching target delta bounds."""
    candidates: list[OptionContractSnapshot] = []
    for c in chain:
        if c.option_type != option_type:
            continue
        if not _is_liquid_and_tight(c, min_oi=min_oi, min_volume=min_volume):
            continue
        if c.delta is not None:
            abs_delta = abs(c.delta)
            if abs_delta < min_delta or abs_delta > max_delta:
                continue
        cost_per_lot = c.ltp * Decimal(c.lot_size)
        if cost_per_lot <= 0 or cost_per_lot > max_capital:
            continue
        candidates.append(c)

    if not candidates:
        return None

    # Prefer delta closest to 0.52 (ATM / slight ITM)
    candidates.sort(
        key=lambda c: abs((abs(c.delta) if c.delta is not None else 0.5) - 0.52)
    )
    chosen = candidates[0]
    cost_per_lot = chosen.ltp * Decimal(chosen.lot_size)
    lots = max(1, int(max_capital // cost_per_lot))
    return SelectedBuyingOption(
        contract=chosen,
        lots=lots,
        quantity=lots * chosen.lot_size,
        estimated_capital=cost_per_lot * Decimal(lots),
    )


def select_defined_risk_spread(
    chain: list[OptionContractSnapshot],
    *,
    strategy_kind: Literal["bull_put_spread", "bear_call_spread"],
    spread_width: Decimal,
    max_risk_budget: Decimal,
    max_margin_budget: Decimal,
    short_delta_min: float = 0.18,
    short_delta_max: float = 0.32,
    min_oi: int = 50000,
    min_volume: int = 1000,
) -> SelectedCreditSpread | None:
    """Select a strictly defined-risk 2-leg credit spread (no naked selling)."""
    if spread_width <= 0:
        return None

    opt_type: Literal["CE", "PE"] = "PE" if strategy_kind == "bull_put_spread" else "CE"
    by_strike = {
        c.strike: c
        for c in chain
        if c.option_type == opt_type and _is_liquid_and_tight(c, min_oi=min_oi, min_volume=min_volume)
    }

    best: SelectedCreditSpread | None = None
    for short_leg in by_strike.values():
        if short_leg.delta is not None:
            abs_d = abs(short_leg.delta)
            if abs_d < short_delta_min or abs_d > short_delta_max:
                continue

        long_strike = (
            short_leg.strike - spread_width
            if strategy_kind == "bull_put_spread"
            else short_leg.strike + spread_width
        )
        long_leg = by_strike.get(long_strike)
        if long_leg is None:
            continue

        # Conservative fill: sell at bid, buy hedge at ask
        net_credit = short_leg.bid - long_leg.ask
        if net_credit <= Decimal("1.00"):
            continue

        max_loss_per_unit = spread_width - net_credit
        if max_loss_per_unit <= 0:
            continue

        lot_size = short_leg.lot_size
        max_loss_per_lot = max_loss_per_unit * Decimal(lot_size)
        # Conservative defined-risk margin floor = max_loss_per_lot * 1.25 (or broker multi-leg margin)
        est_margin_per_lot = (max_loss_per_lot * Decimal("1.25")).quantize(Decimal("0.01"))

        if max_loss_per_lot > max_risk_budget or est_margin_per_lot > max_margin_budget:
            continue

        lots = max(
            1,
            min(
                int(max_risk_budget // max_loss_per_lot),
                int(max_margin_budget // est_margin_per_lot),
            ),
        )
        candidate = SelectedCreditSpread(
            strategy_kind=strategy_kind,
            short_leg=short_leg,
            long_leg=long_leg,
            lots=lots,
            quantity=lots * lot_size,
            net_credit_per_unit=net_credit,
            max_profit=net_credit * Decimal(lots * lot_size),
            max_loss=max_loss_per_lot * Decimal(lots),
            estimated_margin=est_margin_per_lot * Decimal(lots),
        )
        if best is None or candidate.net_credit_per_unit > best.net_credit_per_unit:
            best = candidate

    return best


def select_iron_condor(
    chain: list[OptionContractSnapshot],
    *,
    spread_width: Decimal,
    max_risk_budget: Decimal,
    max_margin_budget: Decimal,
) -> SelectedIronCondor | None:
    """Select a non-overlapping defined-risk Iron Condor."""
    half_margin = max_margin_budget / Decimal(2)
    put_sp = select_defined_risk_spread(
        chain,
        strategy_kind="bull_put_spread",
        spread_width=spread_width,
        max_risk_budget=max_risk_budget,
        max_margin_budget=half_margin,
    )
    call_sp = select_defined_risk_spread(
        chain,
        strategy_kind="bear_call_spread",
        spread_width=spread_width,
        max_risk_budget=max_risk_budget,
        max_margin_budget=half_margin,
    )
    if put_sp is None or call_sp is None:
        return None
    if put_sp.short_leg.strike >= call_sp.short_leg.strike:
        return None

    lots = min(put_sp.lots, call_sp.lots)
    lot_size = put_sp.short_leg.lot_size
    qty = lots * lot_size
    total_credit = (put_sp.net_credit_per_unit + call_sp.net_credit_per_unit) * Decimal(qty)
    wing_loss = max(
        (spread_width - put_sp.net_credit_per_unit - call_sp.net_credit_per_unit) * Decimal(qty),
        Decimal(0),
    )
    if wing_loss <= 0 or wing_loss > max_risk_budget:
        return None
    est_margin = put_sp.estimated_margin + call_sp.estimated_margin
    if est_margin > max_margin_budget:
        return None

    return SelectedIronCondor(
        put_spread=put_sp,
        call_spread=call_sp,
        lots=lots,
        total_net_credit=total_credit,
        max_profit=total_credit,
        max_loss=wing_loss,
        estimated_margin=est_margin,
    )
