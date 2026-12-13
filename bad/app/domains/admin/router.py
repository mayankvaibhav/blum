from fastapi import APIRouter

from app.domains.risk.router import router as risk_router

router = APIRouter()
router.include_router(risk_router, prefix="/risk", tags=["admin-risk"])
