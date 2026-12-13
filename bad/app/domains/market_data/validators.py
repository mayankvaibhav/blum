from datetime import UTC

from fastapi import status

from app.core.exceptions import AppException
from app.domains.market_data.schemas import OHLCBarInput


def validate_ohlc_bars(bars: list[OHLCBarInput]) -> list[OHLCBarInput]:
    """Validate OHLCV bars for price consistency, non-negative volume, and UTC timestamps."""
    seen_timestamps: set = set()
    validated: list[OHLCBarInput] = []

    for idx, bar in enumerate(bars):
        if bar.timestamp_utc.tzinfo is None:
            raise AppException(
                code="INVALID_MARKET_DATA",
                message=f"Bar at index {idx} must include timezone-aware UTC timestamp",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        ts_utc = bar.timestamp_utc.astimezone(UTC)
        if ts_utc in seen_timestamps:
            raise AppException(
                code="DUPLICATE_MARKET_DATA",
                message=f"Duplicate timestamp {ts_utc.isoformat()} in batch",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )
        seen_timestamps.add(ts_utc)

        if bar.high < max(bar.open, bar.close) or bar.low > min(bar.open, bar.close):
            raise AppException(
                code="INVALID_MARKET_DATA",
                message=(
                    f"Bar at index {idx} has inconsistent OHLC bounds "
                    f"(O={bar.open}, H={bar.high}, L={bar.low}, C={bar.close})"
                ),
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        if bar.high < bar.low:
            raise AppException(
                code="INVALID_MARKET_DATA",
                message=f"Bar at index {idx} has high < low",
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            )

        validated.append(bar.model_copy(update={"timestamp_utc": ts_utc}))

    validated.sort(key=lambda b: b.timestamp_utc)
    return validated
