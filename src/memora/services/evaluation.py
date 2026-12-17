"""EvaluationRun services (stores real observations only)."""

from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memora.db.models import (
    AgentProvider,
    AttemptOutcome,
    EvaluationRun,
    MemoryMode,
    Project,
    User,
)
from memora.db.models import Session as SessionModel
from memora.services.audit import record_audit_event


def create_evaluation_run(
    db: Session,
    *,
    project: Project,
    actor: User,
    task_label: str,
    memory_mode: MemoryMode,
    agent_provider: AgentProvider,
    session_id: uuid.UUID | None = None,
    outcome: AttemptOutcome | None = None,
    memory_retrieved: bool | None = None,
    elapsed_seconds: float | None = None,
    steps_count: int | None = None,
    failed_attempts_count: int | None = None,
    token_count: int | None = None,
    repository_revision: str | None = None,
    methodology_notes: str = "",
) -> EvaluationRun:
    """Persist an observed memory-off vs. memory-on evaluation run."""
    if session_id is not None:
        sess = db.get(SessionModel, session_id)
        if sess is None or sess.project_id != project.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found in this project.",
            )

    run = EvaluationRun(
        project_id=project.id,
        session_id=session_id,
        task_label=task_label.strip(),
        memory_mode=memory_mode.value,
        agent_provider=agent_provider.value,
        outcome=outcome.value if outcome else None,
        memory_retrieved=memory_retrieved,
        elapsed_seconds=elapsed_seconds,
        steps_count=steps_count,
        failed_attempts_count=failed_attempts_count,
        token_count=token_count,
        repository_revision=repository_revision.strip() if repository_revision else None,
        methodology_notes=methodology_notes.strip(),
    )
    db.add(run)
    db.flush()
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="evaluation.recorded",
        metadata={
            "evaluation_id": str(run.id),
            "memory_mode": memory_mode.value,
            "agent_provider": agent_provider.value,
        },
    )
    db.commit()
    db.refresh(run)
    return run


def list_evaluation_runs(
    db: Session,
    *,
    project_id: uuid.UUID,
    memory_mode: MemoryMode | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[EvaluationRun], int]:
    """List recorded evaluation runs for a project."""
    filters = [EvaluationRun.project_id == project_id]
    if memory_mode is not None:
        filters.append(EvaluationRun.memory_mode == memory_mode.value)

    total = db.scalar(select(func.count()).select_from(EvaluationRun).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(EvaluationRun)
            .where(*filters)
            .order_by(EvaluationRun.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)
