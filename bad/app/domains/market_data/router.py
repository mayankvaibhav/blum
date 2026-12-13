from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.schemas import PaginatedResponse
from app.domains.auth.dependencies import AuthContext, require_roles
from app.domains.market_data.schemas import (
    DhanSyncRequest,
    InstrumentCreateRequest,
    InstrumentResponse,
    OHLCIngestRequest,
    OHLCIngestResponse,
)
from app.domains.market_data.service import MarketDataService

router = APIRouter()
INTERNAL_DATA_ROLES = ("analyst", "risk_officer", "admin", "super_admin")


@router.post(
    "/instruments",
    response_model=InstrumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_instrument(
    payload: InstrumentCreateRequest,
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_DATA_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> InstrumentResponse:
    return await MarketDataService(db).create_instrument(payload)


@router.get("/instruments", response_model=PaginatedResponse[InstrumentResponse])
async def list_instruments(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    exchange: str | None = Query(default=None),
    symbol: str | None = Query(default=None),
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_DATA_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[InstrumentResponse]:
    return await MarketDataService(db).list_instruments(
        page=page,
        page_size=page_size,
        exchange=exchange,
        symbol=symbol,
    )


@router.post("/ohlc/ingest", response_model=OHLCIngestResponse)
async def ingest_ohlc(
    payload: OHLCIngestRequest,
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_DATA_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> OHLCIngestResponse:
    return await MarketDataService(db).ingest_ohlc(payload)


@router.post("/ohlc/sync-dhan", response_model=OHLCIngestResponse)
async def sync_dhan_ohlc(
    payload: DhanSyncRequest,
    _ctx: AuthContext = Depends(require_roles(*INTERNAL_DATA_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> OHLCIngestResponse:
    return await MarketDataService(db).sync_from_dhan(payload)
