from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ErrorResponse(BaseModel):
    """Standardized API error envelope."""

    code: str
    message: str
    details: Any = None
    request_id: str | None = None


class PaginationParams(BaseModel):
    """Reusable pagination query parameters."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class PaginatedResponse(BaseModel, Generic[T]):
    """Standardized paginated list response."""

    items: list[T]
    total: int
    page: int
    page_size: int


class HealthResponse(BaseModel):
    """Liveness / readiness response schema."""

    status: str
    environment: str
    checks: dict[str, str] = Field(default_factory=dict)
