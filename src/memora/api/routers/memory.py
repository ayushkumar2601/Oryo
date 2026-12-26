"""Project-isolated Geniffy memory API endpoints."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    get_current_user,
    get_db,
    get_memory_service,
    require_project_access,
)
from memora.db.models import Project, User
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.schemas.memory import (
    BriefingApiResponse,
    BriefingRequest,
    LocalChatApiRequest,
    LocalChatApiResponse,
    MemoryAskApiRequest,
    MemoryAskApiResponse,
    MemoryCorrectApiRequest,
    MemoryCorrectApiResponse,
    MemoryForgetApiRequest,
    MemoryForgetApiResponse,
)
from memora.services.audit import record_audit_event
from memora.services.memory import ApplicationMemoryService
from memora.workflows.export import format_memory_export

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


@router.post("/forget", response_model=MemoryForgetApiResponse)
def forget_project_memory(
    payload: MemoryForgetApiRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> MemoryForgetApiResponse:
    """Permanently delete a learned memory fact or source in the authorized project's space."""
    project, _ = access
    res = memory_service.forget(project, payload.target_type, payload.target_id)
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type=f"{res.target_type}.deleted",
        metadata={
            "target_type": res.target_type,
            "target_id": res.target_id,
            "reason": payload.reason,
            "geniffy_space": project.geniffy_space_name,
        },
    )
    db.commit()
    return MemoryForgetApiResponse(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        target_type=payload.target_type,
        target_id=res.target_id,
        status=res.status,
    )


@router.get("/export")
def export_project_memory(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
    format: Annotated[Literal["markdown", "json", "prompt"], Query()] = "markdown",
    limit: Annotated[int, Query(ge=1, le=50)] = 50,
) -> Response:
    """Export secret-scrubbed project memory as MEMORY.md, JSON, or an agent prompt."""
    project, _ = access
    context = memory_service.context(project, limit=limit)
    body, media_type, filename = format_memory_export(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        context=context,
        fmt=format,
    )
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type="memory.exported",
        metadata={
            "format": format,
            "limit": limit,
            "geniffy_space": project.geniffy_space_name,
        },
    )
    db.commit()
    return Response(
        content=body,
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/ask", response_model=MemoryAskApiResponse)
def ask_project_memory(
    payload: MemoryAskApiRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> MemoryAskApiResponse:
    """Answer a question strictly from the authorized project's Geniffy memory."""
    project, _ = access
    res = memory_service.ask(project, payload.question)
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type="memory.asked",
        metadata={
            "has_answer": res.answer is not None,
            "citations": len(res.memories),
            "clash": res.clash,
            "geniffy_space": project.geniffy_space_name,
        },
    )
    db.commit()
    return MemoryAskApiResponse(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        question=res.question,
        answer=res.answer,
        memories=[m.model_dump(mode="json") for m in res.memories],
        message=res.message,
        clash=res.clash,
        why=res.why,
        trust_notice=UNTRUSTED_MEMORY_NOTICE,
    )


@router.get("/graph")
def get_project_memory_graph(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
    history: Annotated[bool, Query()] = False,
) -> dict[str, Any]:
    """Retrieve the project's Geniffy knowledge graph (nodes, edges, duplicates)."""
    project, _ = access
    return memory_service.graph(project, history=history)


@router.post("/local-chat", response_model=LocalChatApiResponse)
def local_ollama_memory_chat(
    payload: LocalChatApiRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> LocalChatApiResponse:
    """Chat with on-device Ollama Qwen grounded strictly in project Geniffy memory."""
    project, _ = access
    history_dicts = [{"role": t.role, "content": t.content} for t in payload.history]
    res = memory_service.local_chat(
        project,
        payload.message,
        history=history_dicts,
        model=payload.model,
    )
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=current_user.email,
        event_type="memory.local_chat",
        metadata={
            "model": res.model,
            "context_chars": res.context_chars,
            "latency_ms": res.latency_ms,
            "geniffy_space": project.geniffy_space_name,
        },
    )
    db.commit()
    return LocalChatApiResponse(
        project_slug=project.slug,
        geniffy_space=project.geniffy_space_name,
        message=res.message,
        reply=res.reply,
        model=res.model,
        context_chars=res.context_chars,
        latency_ms=res.latency_ms,
        trust_notice=res.trust_notice,
    )


@router.get("/contributions")
def get_project_memory_contributions(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    memory_service: Annotated[ApplicationMemoryService, Depends(get_memory_service)],
) -> dict[str, Any]:
    """Aggregate all paginated Geniffy memories in the project space per agent."""
    project, _ = access
    return memory_service.contributions(project)
