"""Agent registration and status services."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from memora.db.models import Agent, AgentProvider, ConnectionStatus, Project, ProjectMember, User
from memora.services.audit import record_audit_event


def register_agent(
    db: Session,
    *,
    project: Project,
    actor: User,
    provider: AgentProvider,
    display_name: str,
    member_id: uuid.UUID | None = None,
) -> Agent:
    """Register a coding agent (status starts as 'registered', not 'connected')."""
    if member_id is not None:
        member = db.get(ProjectMember, member_id)
        if member is None or member.project_id != project.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project member not found in this project.",
            )

    agent = Agent(
        project_id=project.id,
        member_id=member_id,
        provider=provider.value,
        display_name=display_name.strip(),
        connection_status=ConnectionStatus.REGISTERED.value,
    )
    db.add(agent)
    db.flush()
    record_audit_event(
        db,
        project_id=project.id,
        actor_label=actor.email,
        event_type="agent.registered",
        metadata={"agent_id": str(agent.id), "provider": provider.value},
    )
    db.commit()
    db.refresh(agent)
    return agent


def list_project_agents(
    db: Session,
    *,
    project_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Agent], int]:
    """List agents registered for a project."""
    total = (
        db.scalar(select(func.count()).select_from(Agent).where(Agent.project_id == project_id))
        or 0
    )
    rows = list(
        db.scalars(
            select(Agent)
            .where(Agent.project_id == project_id)
            .order_by(Agent.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return rows, int(total)


def update_agent(
    db: Session,
    *,
    agent: Agent,
    actor: User,
    display_name: str | None = None,
    connection_status: ConnectionStatus | None = None,
    last_seen_at: datetime | None = None,
) -> Agent:
    """Update agent metadata or connection status."""
    if display_name is not None:
        agent.display_name = display_name.strip()
    if connection_status is not None:
        agent.connection_status = connection_status.value
        if connection_status == ConnectionStatus.CONNECTED and last_seen_at is None:
            agent.last_seen_at = datetime.now(UTC)
    if last_seen_at is not None:
        agent.last_seen_at = last_seen_at

    record_audit_event(
        db,
        project_id=agent.project_id,
        actor_label=actor.email,
        event_type="agent.updated",
        metadata={"agent_id": str(agent.id), "connection_status": agent.connection_status},
    )
    db.commit()
    db.refresh(agent)
    return agent
