"""Project-isolated Geniffy memory API endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    get_current_user,
    get_db,
    get_memory_service,
    require_project_access,
)
from memora.db.models import Project, User
from memora.schemas.memory import (
    BriefingApiResponse,
    BriefingRequest,
    MemoryCorrectApiRequest,
    MemoryCorrectApiResponse,
)
from memora.services.audit import record_audit_event
from memora.services.memory import ApplicationMemoryService

router = APIRouter(prefix="/api/projects/{project_id}/memory", tags=["memory"])


@router.post("/briefing", response_model=BriefingApiResponse)
def get_project_briefing(
    payload: BriefingRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> BriefingApiResponse:
    """Retrieve a task-specific Geniffy briefing for the authorized project's space."""
    project, _ = access
    result = memory_service.recall(project, payload.cue, budget_chars=payload.budget_chars)
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type="memory.briefing_requested",
        metadata={"geniffy_space": project.geniffy_space_name, "is_empty": result.is_empty},
    )
    db.commit()
    return BriefingApiResponse(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        cue=result.cue,
        briefing_text=result.briefing_text,
        now=result.now,
        due=result.due,
        lessons=result.lessons,
        episodes=result.episodes,
        attempts=result.attempts,
        memories=result.memories,
        is_empty=result.is_empty,
        trust_notice=result.trust_notice,
    )


@router.get("/context")
def get_project_memory_context(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
    query: Annotated[str | None, Query(max_length=2000)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 12,
) -> dict[str, Any]:
    """Retrieve supported Geniffy context/memories for the authorized project."""
    project, _ = access
    return memory_service.context(project, query=query, limit=limit)


@router.post("/correct", response_model=MemoryCorrectApiResponse)
def correct_project_memory(
    payload: MemoryCorrectApiRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> MemoryCorrectApiResponse:
    """Correct an outdated Geniffy memory in the authorized project's space."""
    project, _ = access
    res = memory_service.correct(
        project,
        payload.memory_id,
        payload.corrected_content,
        reason=payload.reason,
    )
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type="memory.corrected",
        metadata={"memory_id": res.memory_id, "geniffy_space": project.geniffy_space_name},
    )
    db.commit()
    return MemoryCorrectApiResponse(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        memory_id=res.memory_id,
        corrected_text=res.corrected_text,
        status=str(res.raw.get("status") or "corrected"),
    )
