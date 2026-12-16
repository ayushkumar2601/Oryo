"""Shared FastAPI dependencies for DB, auth, pagination, and memory service."""

from __future__ import annotations

from fastapi import Query, Request
from pydantic import BaseModel

from memora.auth.dependencies import (
    get_backend_settings,
    get_current_user,
    get_db,
    require_project_access,
    require_project_owner,
    require_session_access,
)
from memora.services.memory import ApplicationMemoryService


class PaginationParams(BaseModel):
    """Standard limit/offset pagination parameters."""

    limit: int
    offset: int


def get_pagination(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> PaginationParams:
    """Validate pagination query parameters."""
    return PaginationParams(limit=limit, offset=offset)


def get_memory_service(request: Request) -> ApplicationMemoryService:
    """Return the centralized ApplicationMemoryService instance."""
    return request.app.state.memory_service


__all__ = [
    "PaginationParams",
    "get_backend_settings",
    "get_current_user",
    "get_db",
    "get_memory_service",
    "get_pagination",
    "require_project_access",
    "require_project_owner",
    "require_session_access",
]
