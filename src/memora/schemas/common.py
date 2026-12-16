"""Common pagination, health, and error schemas."""

from __future__ import annotations

from pydantic import BaseModel, Field


class PaginatedResponse[T](BaseModel):
    """Standard paginated collection response."""

    items: list[T]
    total: int = Field(ge=0)
    limit: int = Field(ge=1)
    offset: int = Field(ge=0)


class HealthResponse(BaseModel):
    """Liveness health check response."""

    status: str
    service: str = "memora-api"


class ReadinessResponse(BaseModel):
    """Readiness check including PostgreSQL connectivity."""

    status: str
    database: str
    geniffy_configured: bool


class ErrorResponse(BaseModel):
    """Structured API error envelope."""

    error: str
    code: str
    request_id: str | None = None
