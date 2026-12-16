"""Engineering Attempt recording and listing endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    PaginationParams,
    get_current_user,
    get_db,
    get_pagination,
    require_session_access,
)
from memora.db.models import Project, User
from memora.db.models import Session as SessionModel
from memora.schemas.common import PaginatedResponse
from memora.schemas.session import AttemptCreateRequest, AttemptResponse
from memora.services import session as session_service

router = APIRouter(prefix="/api/sessions/{session_id}/attempts", tags=["attempts"])


@router.post("", response_model=AttemptResponse, status_code=status.HTTP_201_CREATED)
def create_attempt(
    payload: AttemptCreateRequest,
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AttemptResponse:
    """Record an engineering attempt for an authorized session."""
    sess, _, _ = access
    attempt = session_service.create_attempt(
        db,
        sess=sess,
        actor=current_user,
        approach=payload.approach,
        reason=payload.reason,
        outcome=payload.outcome,
        evidence=payload.evidence,
    )
    return AttemptResponse.model_validate(attempt)


@router.get("", response_model=PaginatedResponse[AttemptResponse])
def list_attempts(
    access: Annotated[tuple[SessionModel, Project, str], Depends(require_session_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[AttemptResponse]:
    """List attempts recorded during an authorized session."""
    sess, _, _ = access
    rows, total = session_service.list_session_attempts(
        db, session_id=sess.id, limit=pagination.limit, offset=pagination.offset
    )
    return PaginatedResponse(
        items=[AttemptResponse.model_validate(r) for r in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
