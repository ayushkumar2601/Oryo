"""Session metadata lifecycle endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    PaginationParams,
    get_current_user,
    get_db,
    get_pagination,
    require_project_access,
    require_session_access,
)
from memora.db.models import Project, SessionStatus, User
from memora.db.models import Session as SessionModel
from memora.schemas.common import PaginatedResponse
from memora.schemas.session import SessionCreateRequest, SessionResponse, SessionUpdateRequest
from memora.services import session as session_service

router = APIRouter(tags=["sessions"])


@router.post(
    "/api/projects/{project_id}/sessions",
    response_model=SessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_session(
    payload: SessionCreateRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    """Create a session metadata record in PostgreSQL."""
    project, _ = access
    sess = session_service.create_session(
        db,
        project=project,
        actor=current_user,
        task_title=payload.task_title,
        task_description=payload.task_description,
        agent_id=payload.agent_id,
        memory_mode=payload.memory_mode,
        briefing_requested=payload.briefing_requested,
        briefing_status=payload.briefing_status,
    )
    return SessionResponse.model_validate(sess)


@router.get(
    "/api/projects/{project_id}/sessions",
    response_model=PaginatedResponse[SessionResponse],
)
def list_sessions(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
    status_filter: Annotated[SessionStatus | None, Query(alias="status")] = None,
) -> PaginatedResponse[SessionResponse]:
    """List sessions for a project with optional status filter."""
    project, _ = access
    rows, total = session_service.list_project_sessions(
        db,
        project_id=project.id,
        status_filter=status_filter,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return PaginatedResponse(
        items=[SessionResponse.model_validate(r) for r in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/api/sessions/{session_id}", response_model=SessionResponse)
def get_session(
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
) -> SessionResponse:
    """Retrieve a session metadata record (project membership enforced)."""
    sess, _, _ = access
    return SessionResponse.model_validate(sess)


@router.patch("/api/sessions/{session_id}", response_model=SessionResponse)
def update_session(
    payload: SessionUpdateRequest,
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> SessionResponse:
    """Update session status, briefing state, or summary."""
    sess, _, _ = access
    updated = session_service.update_session(
        db,
        sess=sess,
        actor=current_user,
        status_val=payload.status,
        briefing_requested=payload.briefing_requested,
        briefing_status=payload.briefing_status,
        summary=payload.summary,
    )
    return SessionResponse.model_validate(updated)
