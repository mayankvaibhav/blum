from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True, slots=True)
class IndianCostConfig:
    """Configurable Indian brokerage, statutory charges, and slippage model."""

    brokerage_per_order: Decimal = Decimal("20.00")
    stt_sell_rate: Decimal = Decimal("0.000625")
    exchange_txn_rate: Decimal = Decimal("0.0005")
    sebi_fee_rate: Decimal = Decimal("0.000001")
    stamp_duty_buy_rate: Decimal = Decimal("0.00003")
    gst_rate: Decimal = Decimal("0.18")
    slippage_bps: Decimal = Decimal("5.0")


@dataclass(frozen=True, slots=True)
class TradeCostBreakdown:
    """Itemized round-trip transaction costs and slippage."""

    brokerage: Decimal
    stt: Decimal
    exchange_charges: Decimal
    sebi_fee: Decimal
    stamp_duty: Decimal
    gst: Decimal
    total_charges: Decimal
    slippage_cost: Decimal


def _q2(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_round_trip_costs(
    *,
    buy_value: Decimal,
    sell_value: Decimal,
    config: IndianCostConfig | None = None,
) -> TradeCostBreakdown:
    """Compute realistic Indian round-trip brokerage, statutory charges, GST, and slippage."""
    cfg = config or IndianCostConfig()
    turnover = buy_value + sell_value

    brokerage = cfg.brokerage_per_order * Decimal(2)
    stt = sell_value * cfg.stt_sell_rate
    exchange_charges = turnover * cfg.exchange_txn_rate
    sebi_fee = turnover * cfg.sebi_fee_rate
    stamp_duty = buy_value * cfg.stamp_duty_buy_rate
    gst = (brokerage + exchange_charges + sebi_fee) * cfg.gst_rate

    total_charges = _q2(brokerage + stt + exchange_charges + sebi_fee + stamp_duty + gst)
    slippage_cost = _q2(turnover * (cfg.slippage_bps / Decimal(10000)))

    return TradeCostBreakdown(
        brokerage=_q2(brokerage),
        stt=_q2(stt),
        exchange_charges=_q2(exchange_charges),
        sebi_fee=_q2(sebi_fee),
        stamp_duty=_q2(stamp_duty),
        gst=_q2(gst),
        total_charges=total_charges,
        slippage_cost=slippage_cost,
    )
