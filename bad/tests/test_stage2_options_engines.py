from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from app.domains.buying_strategy.engine import BuyingSignalIntent
from app.domains.options_selector.selector import (
    OptionContractSnapshot,
    select_defined_risk_spread,
    select_iron_condor,
    select_option_for_buying,
)
from app.domains.research.options_backtester import (
    run_buying_options_backtest,
    run_selling_options_backtest,
)
from app.domains.selling_strategy.engine import SellingSignalIntent


def _sample_chain(ce_ltp: str = "150", pe_ltp: str = "120") -> list[OptionContractSnapshot]:
    exp = date(2025, 1, 9)
    return [
        OptionContractSnapshot(
            symbol="NIFTY25JAN24000CE",
            strike=Decimal(24000),
            option_type="CE",
            expiry_date=exp,
            ltp=Decimal(ce_ltp),
            bid=Decimal(ce_ltp) - Decimal("0.50"),
            ask=Decimal(ce_ltp) + Decimal("0.50"),
            delta=0.52,
            iv=14.5,
            gamma=0.001,
            theta=-12.0,
            oi=250000,
            volume=50000,
            lot_size=75,
        ),
        OptionContractSnapshot(
            symbol="NIFTY25JAN24200CE",
            strike=Decimal(24200),
            option_type="CE",
            expiry_date=exp,
            ltp=Decimal(55),
            bid=Decimal("54.50"),
            ask=Decimal("55.50"),
            delta=0.25,
            iv=14.0,
            gamma=0.0008,
            theta=-8.0,
            oi=300000,
            volume=45000,
            lot_size=75,
        ),
        OptionContractSnapshot(
            symbol="NIFTY25JAN24300CE",
            strike=Decimal(24300),
            option_type="CE",
            expiry_date=exp,
            ltp=Decimal(28),
            bid=Decimal("27.50"),
            ask=Decimal("28.50"),
            delta=0.14,
            iv=13.8,
            gamma=0.0005,
            theta=-5.0,
            oi=280000,
            volume=40000,
            lot_size=75,
        ),
        OptionContractSnapshot(
            symbol="NIFTY25JAN23800PE",
            strike=Decimal(23800),
            option_type="PE",
            expiry_date=exp,
            ltp=Decimal(pe_ltp),
            bid=Decimal(pe_ltp) - Decimal("0.50"),
            ask=Decimal(pe_ltp) + Decimal("0.50"),
            delta=-0.25,
            iv=15.0,
            gamma=0.0008,
            theta=-9.0,
            oi=310000,
            volume=55000,
            lot_size=75,
        ),
        OptionContractSnapshot(
            symbol="NIFTY25JAN23700PE",
            strike=Decimal(23700),
            option_type="PE",
            expiry_date=exp,
            ltp=Decimal(40),
            bid=Decimal("39.50"),
            ask=Decimal("40.50"),
            delta=-0.15,
            iv=14.8,
            gamma=0.0005,
            theta=-6.0,
            oi=290000,
            volume=42000,
            lot_size=75,
        ),
    ]


def test_options_selector_buying_and_defined_risk_spreads() -> None:
    chain = _sample_chain(pe_ltp="60")

    bought = select_option_for_buying(chain, option_type="CE", max_capital=Decimal(25000))
    assert bought is not None
    assert bought.contract.symbol == "NIFTY25JAN24000CE"
    assert bought.lots >= 1

    spread = select_defined_risk_spread(
        chain,
        strategy_kind="bull_put_spread",
        spread_width=Decimal(100),
        max_risk_budget=Decimal(7000),
        max_margin_budget=Decimal(150000),
    )
    assert spread is not None
    assert spread.max_loss > Decimal(0)
    assert spread.max_profit > Decimal(0)

    condor = select_iron_condor(
        chain,
        spread_width=Decimal(100),
        max_risk_budget=Decimal(7000),
        max_margin_budget=Decimal(210000),
    )
    assert condor is not None
    assert condor.put_spread.short_leg.strike < condor.call_spread.short_leg.strike


def test_buying_and_selling_backtesters_simulate_eod_and_costs() -> None:
    t0 = datetime(2025, 1, 2, 4, 0, tzinfo=UTC)  # 09:30 IST
    timestamps = [t0 + timedelta(minutes=15 * i) for i in range(6)]
    chains = [
        _sample_chain("150", "80"),
        _sample_chain("185", "60"),
        _sample_chain("230", "35"),
        _sample_chain("210", "45"),
        _sample_chain("215", "40"),
        _sample_chain("220", "38"),
    ]

    buy_sig = BuyingSignalIntent(
        strategy="orb_breakout",
        bar_index=0,
        timestamp_utc=timestamps[0],
        bias="bullish",
        option_type="CE",
        regime="bullish_trend",
        stop_loss_pct=0.25,
        target_pct=0.50,
        reason="Test ORB",
    )
    buy_report = run_buying_options_backtest(
        strategy_name="orb_breakout",
        signals=[buy_sig],
        timestamps_utc=timestamps,
        option_chains_by_bar=chains,
        initial_capital=Decimal(200000),
        risk_per_trade_pct=Decimal("0.02"),
    )
    assert buy_report.total_trades == 1
    assert buy_report.gross_pnl > Decimal(0)
    assert buy_report.total_charges > Decimal(0)

    sell_sig = SellingSignalIntent(
        strategy="bull_put_spread",
        bar_index=0,
        timestamp_utc=timestamps[0],
        regime="bullish_trend",
        target_profit_pct_of_credit=0.50,
        stop_loss_multiple_of_credit=1.75,
        reason="Test Bull Put",
    )
    sell_report = run_selling_options_backtest(
        strategy_name="bull_put_spread",
        signals=[sell_sig],
        timestamps_utc=timestamps,
        option_chains_by_bar=chains,
        initial_capital=Decimal(200000),
        risk_per_trade_pct=Decimal("0.025"),
    )
    assert sell_report.total_trades == 1
    assert sell_report.gross_pnl > Decimal(0)
    assert sell_report.total_charges > Decimal(0)
