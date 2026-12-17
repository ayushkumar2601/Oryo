"""EvaluationRun endpoints (records real observed measurements only)."""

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
)
from memora.db.models import MemoryMode, Project, User
from memora.schemas.common import PaginatedResponse
from memora.schemas.evaluation import EvaluationCreateRequest, EvaluationResponse
from memora.services import evaluation as evaluation_service

router = APIRouter(prefix="/api/projects/{project_id}/evaluations", tags=["evaluations"])


@router.post("", response_model=EvaluationResponse, status_code=status.HTTP_201_CREATED)
def record_evaluation(
    payload: EvaluationCreateRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> EvaluationResponse:
    """Record an observed memory-off vs. memory-on evaluation run."""
    project, _ = access
    run = evaluation_service.create_evaluation_run(
        db,
        project=project,
        actor=current_user,
        session_id=payload.session_id,
        task_label=payload.task_label,
        memory_mode=payload.memory_mode,
        agent_provider=payload.agent_provider,
        outcome=payload.outcome,
        memory_retrieved=payload.memory_retrieved,
        elapsed_seconds=payload.elapsed_seconds,
        steps_count=payload.steps_count,
        failed_attempts_count=payload.failed_attempts_count,
        token_count=payload.token_count,
        repository_revision=payload.repository_revision,
        methodology_notes=payload.methodology_notes,
    )
    return EvaluationResponse.model_validate(run)


@router.get("", response_model=PaginatedResponse[EvaluationResponse])
def list_evaluations(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
    memory_mode: Annotated[MemoryMode | None, Query()] = None,
) -> PaginatedResponse[EvaluationResponse]:
    """List recorded evaluation runs for a project."""
    project, _ = access
    rows, total = evaluation_service.list_evaluation_runs(
        db,
        project_id=project.id,
        memory_mode=memory_mode,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return PaginatedResponse(
        items=[EvaluationResponse.model_validate(r) for r in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
