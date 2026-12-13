from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from dhanhq import DhanContext, dhanhq
from fastapi import status

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.domains.market_data.schemas import OHLCBarInput

EXCHANGE_SEGMENT_MAP: dict[tuple[str, str], str] = {
    ("NSE", "equity"): "NSE_EQ",
    ("NSE", "equity_futures"): "NSE_FNO",
    ("NSE", "equity_options"): "NSE_FNO",
    ("NSE", "index_futures"): "NSE_FNO",
    ("NSE", "index_options"): "NSE_FNO",
    ("BSE", "equity"): "BSE_EQ",
    ("BSE", "equity_futures"): "BSE_FNO",
    ("BSE", "equity_options"): "BSE_FNO",
    ("BSE", "index_futures"): "BSE_FNO",
    ("BSE", "index_options"): "BSE_FNO",
}

INSTRUMENT_CODE_MAP: dict[str, str] = {
    "equity": "EQUITY",
    "equity_futures": "FUTSTK",
    "equity_options": "OPTSTK",
    "index_futures": "FUTIDX",
    "index_options": "OPTIDX",
}


class DhanMarketDataAdapter:
    """Isolated wrapper around DhanHQ SDK for market data retrieval."""

    def __init__(self, client_id: str | None = None, access_token: str | None = None) -> None:
        settings = get_settings()
        cid = client_id or settings.DHAN_CLIENT_ID
        tok = access_token or settings.DHAN_ACCESS_TOKEN.get_secret_value()
        if not cid or not tok:
            raise AppException(
                code="DHAN_NOT_CONFIGURED",
                message="Dhan API credentials are not configured",
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        self._client = dhanhq(DhanContext(cid, tok))

    def fetch_daily_ohlc(
        self,
        *,
        security_id: str,
        exchange: str,
        instrument_type: str,
        from_date: date,
        to_date: date,
    ) -> list[OHLCBarInput]:
        """Fetch daily historical OHLC bars from DhanHQ and normalize to OHLCBarInput."""
        exchange_segment = EXCHANGE_SEGMENT_MAP.get((exchange, instrument_type))
        dhan_instrument = INSTRUMENT_CODE_MAP.get(instrument_type)
        if not exchange_segment or not dhan_instrument:
            raise AppException(
                code="UNSUPPORTED_INSTRUMENT",
                message=f"Unsupported Dhan instrument mapping: {exchange}/{instrument_type}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        response: dict[str, Any] = self._client.historical_daily_data(
            security_id=security_id,
            exchange_segment=exchange_segment,
            instrument_type=dhan_instrument,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
        )
        return self._parse_dhan_candles(response)

    def fetch_intraday_ohlc(
        self,
        *,
        security_id: str,
        exchange: str,
        instrument_type: str,
        from_date: date,
        to_date: date,
        interval: int = 5,
        include_oi: bool = True,
    ) -> list[OHLCBarInput]:
        """Fetch intraday minute OHLCV (+ OI) bars from DhanHQ."""
        exchange_segment = (
            "IDX_I"
            if instrument_type == "index"
            else EXCHANGE_SEGMENT_MAP.get((exchange, instrument_type))
        )
        dhan_instrument = (
            "INDEX"
            if instrument_type == "index"
            else INSTRUMENT_CODE_MAP.get(instrument_type)
        )
        if not exchange_segment or not dhan_instrument:
            raise AppException(
                code="UNSUPPORTED_INSTRUMENT",
                message=f"Unsupported Dhan instrument mapping: {exchange}/{instrument_type}",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        response: dict[str, Any] = self._client.intraday_minute_data(
            security_id=security_id,
            exchange_segment=exchange_segment,
            instrument_type=dhan_instrument,
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            interval=interval,
            oi=include_oi,
        )
        return self._parse_dhan_candles(response)

    def fetch_expired_options_ohlc(
        self,
        *,
        security_id: str,
        expiry_flag: str,
        expiry_code: int,
        strike: str,
        option_type: str,
        from_date: date,
        to_date: date,
        interval: int = 5,
    ) -> list[OHLCBarInput]:
        """Fetch historical expired options OHLCV + OI from DhanHQ."""
        response: dict[str, Any] = self._client.expired_options_data(
            security_id=security_id,
            exchange_segment="NSE_FNO",
            instrument_type="OPTIDX",
            expiry_flag=expiry_flag,
            expiry_code=expiry_code,
            strike=strike,
            drv_option_type=option_type,
            required_data=["open", "high", "low", "close", "volume", "oi"],
            from_date=from_date.isoformat(),
            to_date=to_date.isoformat(),
            interval=interval,
        )
        return self._parse_dhan_candles(response)

    @staticmethod
    def _parse_dhan_candles(response: dict[str, Any]) -> list[OHLCBarInput]:
        if response.get("status") == "failure":
            raise AppException(
                code="DHAN_API_ERROR",
                message=str(response.get("remarks", "Dhan API request failed")),
                status_code=status.HTTP_502_BAD_GATEWAY,
            )
        data = response.get("data", response)
        timestamps = data.get("timestamp", [])
        opens = data.get("open", [])
        highs = data.get("high", [])
        lows = data.get("low", [])
        closes = data.get("close", [])
        volumes = data.get("volume", [])
        ois = data.get("open_interest") or data.get("oi") or [None] * len(timestamps)

        bars: list[OHLCBarInput] = []
        for ts, o, h, l, c, v, oi in zip(
            timestamps, opens, highs, lows, closes, volumes, ois, strict=False
        ):
            bars.append(
                OHLCBarInput(
                    timestamp_utc=datetime.fromtimestamp(float(ts), tz=UTC),
                    open=Decimal(str(o)),
                    high=Decimal(str(h)),
                    low=Decimal(str(l)),
                    close=Decimal(str(c)),
                    volume=int(v),
                    open_interest=int(oi) if oi is not None else None,
                )
            )
        return bars
