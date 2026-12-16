"""Agent registration and status endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    PaginationParams,
    get_current_user,
    get_db,
    get_pagination,
    require_project_access,
)
from memora.auth.dependencies import resolve_project_membership
from memora.db.models import Agent, Project, User
from memora.schemas.agent import AgentCreateRequest, AgentResponse, AgentUpdateRequest
from memora.schemas.common import PaginatedResponse
from memora.services import agent as agent_service

router = APIRouter(tags=["agents"])


@router.get("/api/projects/{project_id}/agents", response_model=PaginatedResponse[AgentResponse])
def list_agents(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[AgentResponse]:
    """List coding agents registered in a project."""
    project, _ = access
    rows, total = agent_service.list_project_agents(
        db, project_id=project.id, limit=pagination.limit, offset=pagination.offset
    )
    return PaginatedResponse(
        items=[AgentResponse.model_validate(r) for r in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.post(
    "/api/projects/{project_id}/agents",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_agent(
    payload: AgentCreateRequest,
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AgentResponse:
    """Register an agent under a project (starts with connection_status='registered')."""
    project, _ = access
    created = agent_service.register_agent(
        db,
        project=project,
        actor=current_user,
        provider=payload.provider,
        display_name=payload.display_name,
        member_id=payload.member_id,
    )
    return AgentResponse.model_validate(created)


@router.patch("/api/agents/{agent_id}", response_model=AgentResponse)
def update_agent(
    agent_id: uuid.UUID,
    payload: AgentUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> AgentResponse:
    """Update agent connection status or display name (enforces project membership)."""
    agent_row = db.get(Agent, agent_id)
    if agent_row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found.")
    project = db.get(Project, agent_row.project_id)
    if project is None or resolve_project_membership(project, current_user, db) is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this agent's project.",
        )

    updated = agent_service.update_agent(
        db,
        agent=agent_row,
        actor=current_user,
        display_name=payload.display_name,
        connection_status=payload.connection_status,
        last_seen_at=payload.last_seen_at,
    )
    return AgentResponse.model_validate(updated)
