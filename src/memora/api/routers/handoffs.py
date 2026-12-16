"""Canonical DONE / NEXT / BROKEN handoff endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    PaginationParams,
    get_current_user,
    get_db,
    get_pagination,
    require_project_access,
    require_session_access,
)
from memora.db.models import Project, User
from memora.db.models import Session as SessionModel
from memora.schemas.common import PaginatedResponse
from memora.schemas.session import HandoffCreateRequest, HandoffResponse
from memora.services import session as session_service

router = APIRouter(tags=["handoffs"])


@router.post(
    "/api/sessions/{session_id}/handoff",
    response_model=HandoffResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_handoff(
    payload: HandoffCreateRequest,
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> HandoffResponse:
    """Create the canonical DONE/NEXT/BROKEN handoff for a session."""
    sess, _, _ = access
    handoff = session_service.create_handoff(
        db,
        sess=sess,
        actor=current_user,
        done=payload.done,
        next_items=payload.next,
        broken=payload.broken,
    )
    return HandoffResponse.model_validate(handoff)


@router.get(
    "/api/projects/{project_id}/handoffs",
    response_model=PaginatedResponse[HandoffResponse],
)
def list_project_handoffs(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[HandoffResponse]:
    """List canonical handoffs belonging to a project."""
    project, _ = access
    rows, total = session_service.list_project_handoffs(
        db, project_id=project.id, limit=pagination.limit, offset=pagination.offset
    )
    return PaginatedResponse(
        items=[HandoffResponse.model_validate(r) for r in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/api/sessions/{session_id}/handoff", response_model=HandoffResponse)
def get_session_handoff(
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
    db: Annotated[Session, Depends(get_db)],
) -> HandoffResponse:
    """Retrieve the canonical handoff recorded for a single authorized session."""
    sess, _, _ = access
    handoff = session_service.get_session_handoff(db, session_id=sess.id)
    if handoff is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No handoff recorded for this session yet.",
        )
    return HandoffResponse.model_validate(handoff)
