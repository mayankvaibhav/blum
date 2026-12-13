from fastapi import APIRouter

from app.api.v1.system import router as system_router
from app.domains.admin.router import router as admin_router
from app.domains.algorithms.router import (
    algorithms_router,
    versions_router,
)
from app.domains.analytics.router import router as performance_router
from app.domains.auth.router import router as auth_router
from app.domains.brokers.router import router as brokers_router
from app.domains.customers.router import router as customers_router
from app.domains.execution.router import orders_router, positions_router
from app.domains.market_data.router import router as market_data_router
from app.domains.payments.router import router as payments_router
from app.domains.research.router import router as backtests_router
from app.domains.subscriptions.router import router as subscriptions_router

api_v1_router = APIRouter()
api_v1_router.include_router(system_router)
api_v1_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_v1_router.include_router(customers_router, prefix="/customers", tags=["customers"])
api_v1_router.include_router(algorithms_router, prefix="/algorithms", tags=["algorithms"])
api_v1_router.include_router(
    versions_router, prefix="/algorithm-versions", tags=["algorithm-versions"]
)
api_v1_router.include_router(backtests_router, prefix="/backtests", tags=["backtests"])
api_v1_router.include_router(
    market_data_router, prefix="/market-data", tags=["market-data"]
)
api_v1_router.include_router(performance_router, prefix="/performance", tags=["performance"])
api_v1_router.include_router(
    subscriptions_router, prefix="/subscriptions", tags=["subscriptions"]
)
api_v1_router.include_router(payments_router, prefix="/payments", tags=["payments"])
api_v1_router.include_router(brokers_router, prefix="/brokers", tags=["brokers"])
api_v1_router.include_router(orders_router, prefix="/orders", tags=["orders"])
api_v1_router.include_router(positions_router, prefix="/positions", tags=["positions"])
api_v1_router.include_router(admin_router, prefix="/admin", tags=["admin"])
