"""Celery tasks for live market-hours NIFTY 50 signal evaluation and execution."""

import asyncio
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.domains.algorithms.models import Algorithm, AlgorithmSubscription, AlgorithmVersion
from app.domains.brokers.encryption import decrypt_secret
from app.domains.brokers.models import BrokerAccount
from app.domains.buying_strategy.engine import generate_buying_signals
from app.domains.execution.service import ExecutionEngine
from app.domains.indicators.causal import BarPoint
from app.domains.market_data.dhan_adapter import DhanMarketDataAdapter
from app.domains.market_data.models import Instrument

IST = ZoneInfo("Asia/Kolkata")
NSE_OPEN_IST = time(9, 15)
NSE_CLOSE_IST = time(15, 15)
NIFTY_LOT_SIZE = 75


async def _run_live_cycle() -> dict[str, int]:
    now_ist = datetime.now(IST)
    if now_ist.weekday() >= 5 or not (NSE_OPEN_IST <= now_ist.time() <= NSE_CLOSE_IST):
        return {"processed": 0, "skipped_market_closed": 1}

    processed = 0
    async with AsyncSessionLocal() as db:
        subs = (
            await db.execute(
                select(AlgorithmSubscription, Algorithm)
                .join(Algorithm, AlgorithmSubscription.algorithm_id == Algorithm.id)
                .where(
                    AlgorithmSubscription.is_active.is_(True),
                    Algorithm.is_published.is_(True),
                )
            )
        ).all()
        if not subs:
            return {"processed": 0}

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
            return {"processed": 0}

        for sub, algo in subs:
            acct = (
                await db.execute(
                    select(BrokerAccount)
                    .options(selectinload(BrokerAccount.credential))
                    .where(
                        BrokerAccount.user_id == sub.user_id,
                        BrokerAccount.broker_name == "dhan",
                        BrokerAccount.connection_status == "verified",
                        BrokerAccount.is_live_authorized.is_(True),
                    )
                    .limit(1)
                )
            ).scalar_one_or_none()
            if not acct or not acct.credential:
                continue

            ver = (
                await db.execute(
                    select(AlgorithmVersion)
                    .where(AlgorithmVersion.algorithm_id == algo.id)
                    .order_by(AlgorithmVersion.created_at.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            if ver is None:
                continue

            token = decrypt_secret(acct.credential.encrypted_access_token)
            adapter = DhanMarketDataAdapter(client_id=acct.client_id, access_token=token)
            today = now_ist.date()
            raw_bars = adapter.fetch_intraday_ohlc(
                security_id="13",
                exchange="NSE",
                instrument_type="index",
                from_date=today - timedelta(days=5),
                to_date=today,
                interval=5,
                include_oi=False,
            )
            if len(raw_bars) < 35:
                continue

            bars = [
                BarPoint(
                    session_date=b.timestamp_utc.astimezone(IST).date(),
                    open=float(b.open),
                    high=float(b.high),
                    low=float(b.low),
                    close=float(b.close),
                    volume=float(b.volume),
                )
                for b in raw_bars
            ]
            timestamps = [b.timestamp_utc for b in raw_bars]
            style = algo.trading_style if algo.trading_style in {
                "orb_breakout",
                "vwap_continuation",
                "volatility_expansion",
                "momentum_directional",
                "rsi_di_ema_channel",
            } else "vwap_continuation"
            signals = generate_buying_signals(
                strategy=style,  # type: ignore[arg-type]
                bars=bars,
                timestamps_utc=timestamps,
            )
            if not signals or signals[-1].bar_index != len(bars) - 1:
                continue

            latest_sig = signals[-1]
            idem_key = f"live-{sub.user_id}-{algo.id}-{int(latest_sig.timestamp_utc.timestamp())}"
            await ExecutionEngine(db).process_signal_for_subscriber(
                user_id=sub.user_id,
                algorithm_version_id=ver.id,
                instrument_id=inst.id,
                side="BUY",
                quantity=NIFTY_LOT_SIZE * max(1, sub.lot_multiplier),
                reference_price=Decimal(str(raw_bars[-1].close)),
                idempotency_key=idem_key,
                execution_mode="live",
                is_live_authorized=True,
            )
            processed += 1

        await db.commit()
    return {"processed": processed, "timestamp": int(datetime.now(UTC).timestamp())}


@celery_app.task(name="execution.run_live_nifty_cycle")
def run_live_nifty_cycle() -> dict[str, int]:
    """Evaluate subscribed algorithms every 5m during NSE market hours."""
    return asyncio.run(_run_live_cycle())
