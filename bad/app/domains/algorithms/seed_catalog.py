"""Idempotent production/VPS catalog seed for ArthaQuant proprietary algorithms."""

import asyncio
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

import app.domains.auth.models  # noqa: F401
from app.core.database import AsyncSessionLocal
from app.domains.algorithms.models import Algorithm, AlgorithmVersion
from app.domains.market_data.models import Instrument
from app.domains.research.models import BacktestRun, BacktestTrade

SEED_FILE = Path(__file__).resolve().parent / "catalog_seed.json"


async def seed_catalog() -> dict[str, int]:
    """Idempotently seed proprietary algorithms, versions, and verified backtests."""
    entries = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    created_algos = 0
    created_runs = 0

    async with AsyncSessionLocal() as db:
        inst = (
            await db.execute(
                select(Instrument).where(
                    Instrument.exchange == "NSE",
                    Instrument.security_id == "13",
                    Instrument.instrument_type == "index_options",
                )
            )
        ).scalar_one_or_none()
        if inst is None:
            inst = Instrument(
                exchange="NSE",
                security_id="13",
                symbol="NIFTY",
                instrument_type="index_options",
                lot_size=75,
                tick_size=Decimal("0.05"),
            )
            db.add(inst)
            await db.flush()

        for item in entries:
            a_data = item["algorithm"]
            algo = (
                await db.execute(select(Algorithm).where(Algorithm.code == a_data["code"]))
            ).scalar_one_or_none()
            if algo is None:
                algo = Algorithm(
                    code=a_data["code"],
                    name=a_data["name"],
                    description=a_data["description"],
                    instrument_category=a_data["instrument_category"],
                    exchange=a_data["exchange"],
                    trading_style=a_data["trading_style"],
                    risk_classification=a_data["risk_classification"],
                    capital_requirement=Decimal(a_data["capital_requirement"]),
                    supported_timeframe=a_data["supported_timeframe"],
                    is_published=True,
                )
                db.add(algo)
                await db.flush()
                created_algos += 1

            v_data = item["version"]
            ver = (
                await db.execute(
                    select(AlgorithmVersion).where(
                        AlgorithmVersion.algorithm_id == algo.id,
                        AlgorithmVersion.version == v_data["version"],
                    )
                )
            ).scalar_one_or_none()
            if ver is None:
                ver = AlgorithmVersion(
                    algorithm_id=algo.id,
                    version=v_data["version"],
                    entry_conditions=v_data["entry_conditions"],
                    exit_conditions=v_data["exit_conditions"],
                    stop_loss_rules=v_data["stop_loss_rules"],
                    target_rules=v_data["target_rules"],
                    position_sizing_rules=v_data["position_sizing_rules"],
                    strategy_module_ref=v_data["strategy_module_ref"],
                    lifecycle_stage=v_data["lifecycle_stage"],
                )
                db.add(ver)
                await db.flush()

            existing_run = (
                await db.execute(
                    select(BacktestRun.id).where(
                        BacktestRun.algorithm_version_id == ver.id,
                        BacktestRun.status == "completed",
                    )
                )
            ).scalar_one_or_none()
            if existing_run is None:
                r_data = item["backtest_run"]
                run = BacktestRun(
                    algorithm_version_id=ver.id,
                    instrument_id=inst.id,
                    timeframe=r_data["timeframe"],
                    start_date=date.fromisoformat(r_data["start_date"]),
                    end_date=date.fromisoformat(r_data["end_date"]),
                    initial_capital=Decimal(r_data["initial_capital"]),
                    is_out_of_sample=r_data["is_out_of_sample"],
                    status="completed",
                    parameters_snapshot=r_data["parameters_snapshot"],
                    total_trades=r_data["total_trades"],
                    win_rate_pct=Decimal(r_data["win_rate_pct"]),
                    net_return_pct=Decimal(r_data["net_return_pct"]),
                    net_pnl=Decimal(r_data["net_pnl"]),
                    max_drawdown_pct=Decimal(r_data["max_drawdown_pct"]),
                    avg_pnl=Decimal(r_data["avg_pnl"]),
                    risk_reward_ratio=Decimal(r_data["risk_reward_ratio"]),
                    total_charges=Decimal(r_data["total_charges"]),
                    total_slippage=Decimal(r_data["total_slippage"]),
                )
                db.add(run)
                await db.flush()
                for t in item["trades"]:
                    db.add(
                        BacktestTrade(
                            backtest_run_id=run.id,
                            side=t["side"],
                            quantity=t["quantity"],
                            entry_time=datetime.fromisoformat(t["entry_time"]),
                            exit_time=datetime.fromisoformat(t["exit_time"]),
                            entry_price=Decimal(t["entry_price"]),
                            exit_price=Decimal(t["exit_price"]),
                            gross_pnl=Decimal(t["gross_pnl"]),
                            total_charges=Decimal(t["total_charges"]),
                            slippage_cost=Decimal(t["slippage_cost"]),
                            net_pnl=Decimal(t["net_pnl"]),
                        )
                    )
                created_runs += 1

        await db.commit()
    return {"created_algos": created_algos, "created_runs": created_runs}


if __name__ == "__main__":
    res = asyncio.run(seed_catalog())
    print("Catalog seed result:", res)
