"""Project CRUD endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from memora.api.dependencies import (
    PaginationParams,
    get_current_user,
    get_db,
    get_pagination,
    require_project_access,
    require_project_owner,
)
from memora.db.models import Project, User
from memora.schemas.common import PaginatedResponse
from memora.schemas.project import (
    AuditEventResponse,
    ProjectCreateRequest,
    ProjectResponse,
    ProjectUpdateRequest,
)
from memora.services import project as project_service
from memora.services.audit import list_project_audit_events

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectResponse:
    """Create a project mapped 1:1 to a dedicated Geniffy space."""
    proj = project_service.create_project(
        db,
        owner=current_user,
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        repository_url=payload.repository_url,
        default_branch=payload.default_branch,
        stack=payload.stack,
        geniffy_space_name=payload.geniffy_space_name,
    )
    return ProjectResponse.model_validate(proj)


@router.get("", response_model=PaginatedResponse[ProjectResponse])
def list_projects(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[ProjectResponse]:
    """List projects accessible to the authenticated user."""
    rows, total = project_service.list_projects_for_user(
        db, user=current_user, limit=pagination.limit, offset=pagination.offset
    )
    return PaginatedResponse(
        items=[ProjectResponse.model_validate(row) for row in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
) -> ProjectResponse:
    """Get metadata for a project the caller belongs to."""
    project, _ = access
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    payload: ProjectUpdateRequest,
    project: Annotated[Project, Depends(require_project_owner)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectResponse:
    """Update project metadata (owner permission required)."""
    updated = project_service.update_project(
        db,
        project=project,
        actor=current_user,
        name=payload.name,
        description=payload.description,
        repository_url=payload.repository_url,
        default_branch=payload.default_branch,
        stack=payload.stack,
    )
    return ProjectResponse.model_validate(updated)


@router.get("/{project_id}/audit-events", response_model=PaginatedResponse[AuditEventResponse])
def list_audit_events(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[AuditEventResponse]:
    """List recent sanitized project audit events for dashboard activity feeds."""
    project, _ = access
    rows, total = list_project_audit_events(
        db,
        project_id=project.id,
        limit=pagination.limit,
        offset=pagination.offset,
    )
    return PaginatedResponse(
        items=[AuditEventResponse.model_validate(row) for row in rows],
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )
