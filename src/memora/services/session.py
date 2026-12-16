"""Session, attempt, and canonical handoff metadata services."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memora.core.exceptions import SecretContentError
from memora.db.models import (
    Agent,
    Attempt,
    AttemptOutcome,
    BriefingStatus,
    Handoff,
    MemoryMode,
    Project,
    SessionStatus,
    User,
)
from memora.db.models import Session as SessionModel
from memora.integrations.geniffy.operations import assert_no_secrets
from memora.services.audit import record_audit_event


def _guard_secrets(*values: str) -> None:
    try:
        for val in values:
            if val:
                assert_no_secrets(val)
    except SecretContentError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


def create_session(
    db: Session,
    *,
    project: Project,
    actor: User,
    task_title: str,
    task_description: str = "",
    agent_id: uuid.UUID | None = None,
    memory_mode: MemoryMode = MemoryMode.ON,
    briefing_requested: bool = True,
    briefing_status: BriefingStatus = BriefingStatus.PENDING,
) -> SessionModel:
    """Create a session metadata row for a project."""
    _guard_secrets(task_title, task_description)
    if agent_id is not None:
        agent = db.get(Agent, agent_id)
        if agent is None or agent.project_id != project.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Agent not found in this project.",
            )

    sess = SessionModel(
        project_id=project.id,
        agent_id=agent_id,
        task_title=task_title.strip(),
        task_description=task_description.strip(),
        memory_mode=memory_mode.value,
        status=SessionStatus.ACTIVE.value,
        briefing_requested=briefing_requested,
        briefing_status=briefing_status.value,
    )
    db.add(sess)
    db.flush()
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="session.created",
        metadata={"session_id": str(sess.id), "memory_mode": memory_mode.value},
    )
    db.commit()
    db.refresh(sess)
    return sess


def list_project_sessions(
    db: Session,
    *,
    project_id: uuid.UUID,
    status_filter: SessionStatus | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[SessionModel], int]:
    """List sessions belonging to a project with optional status filter."""
    filters = [SessionModel.project_id == project_id]
    if status_filter is not None:
        filters.append(SessionModel.status == status_filter.value)

    total = db.scalar(select(func.count()).select_from(SessionModel).where(*filters)) or 0
    rows = list(
        db.scalars(
            select(SessionModel)
            .where(*filters)
            .order_by(SessionModel.started_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)


def update_session(
    db: Session,
    *,
    sess: SessionModel,
    actor: User,
    status_val: SessionStatus | None = None,
    briefing_requested: bool | None = None,
    briefing_status: BriefingStatus | None = None,
    summary: str | None = None,
) -> SessionModel:
    """Update session status, briefing status, or summary."""
    if summary is not None:
        _guard_secrets(summary)
        sess.summary = summary.strip()
    if briefing_requested is not None:
        sess.briefing_requested = briefing_requested
    if briefing_status is not None:
        sess.briefing_status = briefing_status.value
    if status_val is not None:
        sess.status = status_val.value
        if status_val != SessionStatus.ACTIVE and sess.ended_at is None:
            sess.ended_at = datetime.now(UTC)

    record_audit_event(
        db,
        project_id=sess.project_id,
        actor_label=actor.email,
        event_type="session.updated",
        metadata={"session_id": str(sess.id), "status": sess.status},
    )
    db.commit()
    db.refresh(sess)
    return sess


def create_attempt(
    db: Session,
    *,
    sess: SessionModel,
    actor: User,
    approach: str,
    reason: str,
    outcome: AttemptOutcome,
    evidence: str = "",
) -> Attempt:
    """Record an engineering attempt for a session."""
    _guard_secrets(approach, reason, evidence)
    attempt = Attempt(
        session_id=sess.id,
        approach=approach.strip(),
        reason=reason.strip(),
        outcome=outcome.value,
        evidence=evidence.strip(),
    )
    db.add(attempt)
    db.flush()
    record_audit_event(
        db,
        project_id=sess.project_id,
        actor_label=actor.email,
        event_type="attempt.recorded",
        metadata={"session_id": str(sess.id), "outcome": outcome.value},
    )
    db.commit()
    db.refresh(attempt)
    return attempt


def list_session_attempts(
    db: Session,
    *,
    session_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Attempt], int]:
    """List attempts recorded during a session."""
    total = (
        db.scalar(select(func.count()).select_from(Attempt).where(Attempt.session_id == session_id))
        or 0
    )
    rows = list(
        db.scalars(
            select(Attempt)
            .where(Attempt.session_id == session_id)
            .order_by(Attempt.created_at.asc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)


def create_handoff(
    db: Session,
    *,
    sess: SessionModel,
    actor: User,
    done: list[str],
    next_items: list[str],
    broken: list[str],
) -> Handoff:
    """Create the canonical DONE/NEXT/BROKEN handoff for a session."""
    clean_done = [item.strip() for item in done if item and item.strip()]
    clean_next = [item.strip() for item in next_items if item and item.strip()]
    clean_broken = [item.strip() for item in broken if item and item.strip()]
    if not any([clean_done, clean_next, clean_broken]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Handoff cannot be completely empty; include items in done, next, or broken.",
        )
    _guard_secrets(*clean_done, *clean_next, *clean_broken)

    handoff = Handoff(
        session_id=sess.id,
        done=clean_done,
        next=clean_next,
        broken=clean_broken,
    )
    db.add(handoff)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A canonical handoff already exists for this session.",
        ) from exc

    if sess.status == SessionStatus.ACTIVE.value:
        sess.status = SessionStatus.COMPLETED.value
        sess.ended_at = datetime.now(UTC)

    record_audit_event(
        db,
        project_id=sess.project_id,
        actor_label=actor.email,
        event_type="handoff.created",
        metadata={"session_id": str(sess.id), "handoff_id": str(handoff.id)},
    )
    db.commit()
    db.refresh(handoff)
    return handoff


def list_project_handoffs(
    db: Session,
    *,
    project_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Handoff], int]:
    """List canonical handoffs belonging to a project."""
    base_stmt = (
        select(Handoff)
        .join(SessionModel, Handoff.session_id == SessionModel.id)
        .where(SessionModel.project_id == project_id)
    )
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0
    rows = list(
        db.scalars(base_stmt.order_by(Handoff.created_at.desc()).limit(limit).offset(offset)).all()
    )
    return rows, int(total)


def get_session_handoff(
    db: Session,
    *,
    session_id: uuid.UUID,
) -> Handoff | None:
    """Fetch the canonical handoff recorded for a session, if present."""
    return db.scalars(select(Handoff).where(Handoff.session_id == session_id)).first()
