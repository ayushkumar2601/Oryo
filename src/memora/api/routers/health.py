"""Health and readiness endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from memora.api.dependencies import get_backend_settings
from memora.config.settings import BackendSettings
from memora.db.session import check_db_health
from memora.schemas.common import HealthResponse, ReadinessResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Liveness endpoint."""
    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness(
    request: Request,
    response: Response,
    settings: Annotated[BackendSettings, Depends(get_backend_settings)],
) -> ReadinessResponse:
    """Readiness endpoint verifying database connectivity."""
    db_ok = check_db_health(request.app.state.engine)
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if db_ok else "unavailable",
        database="ok" if db_ok else "unreachable",
        geniffy_configured=settings.geniffy_api_key is not None,
    )
