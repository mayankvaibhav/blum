from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import enforce_rate_limit
from app.domains.auth.dependencies import AuthContext, get_auth_context
from app.domains.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
    UserMeResponse,
    VerifyEmailRequest,
)
from app.domains.auth.service import AuthService

router = APIRouter()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> RegisterResponse:
    ip = _client_ip(request)
    await enforce_rate_limit(f"auth:register:{ip}", limit=10, window_seconds=60)
    return await AuthService(db).register(payload, ip_address=ip)


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    ip = _client_ip(request)
    await enforce_rate_limit(f"auth:login:{ip}", limit=15, window_seconds=60)
    return await AuthService(db).login(payload, ip_address=ip)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    return await AuthService(db).refresh(
        payload.refresh_token,
        ip_address=_client_ip(request),
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: LogoutRequest,
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await AuthService(db).logout(
        user_id=ctx.user.id,
        jti=ctx.jti,
        token_exp=ctx.exp,
        raw_refresh_token=payload.refresh_token,
        ip_address=_client_ip(request),
    )
    return MessageResponse(message="Logged out successfully")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    ip = _client_ip(request)
    await enforce_rate_limit(f"auth:verify:{ip}", limit=15, window_seconds=60)
    await AuthService(db).verify_email(payload.token, ip_address=ip)
    return MessageResponse(message="Email verified successfully")


@router.get("/me", response_model=UserMeResponse)
async def get_me(ctx: AuthContext = Depends(get_auth_context)) -> UserMeResponse:
    return AuthService.to_me_response(ctx.user)
