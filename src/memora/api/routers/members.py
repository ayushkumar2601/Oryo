"""Project member management endpoints (honest Geniffy key-setup tracking)."""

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
    require_project_owner,
)
from memora.db.models import Project, ProjectMember, User
from memora.schemas.common import PaginatedResponse
from memora.schemas.project import (
    ProjectMemberCreateRequest,
    ProjectMemberResponse,
    ProjectMemberUpdateRequest,
)
from memora.services import project as project_service

router = APIRouter(prefix="/api/projects/{project_id}/members", tags=["members"])


@router.post("", response_model=ProjectMemberResponse, status_code=status.HTTP_201_CREATED)
def add_member(
    payload: ProjectMemberCreateRequest,
    project: Annotated[Project, Depends(require_project_owner)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectMemberResponse:
    """Add a teammate to a project (owner only) and return Geniffy key instructions."""
    member = project_service.add_project_member(
        db,
        project=project,
        actor=current_user,
        teammate_identity=payload.teammate_identity,
        role=payload.role,
        key_setup_status=payload.key_setup_status,
        user_id=payload.user_id,
    )
    out = ProjectMemberResponse.model_validate(member)
    out.key_setup_instructions = project_service.build_scoped_key_instructions(
        project, member.teammate_identity
    )
    return out


@router.get("", response_model=PaginatedResponse[ProjectMemberResponse])
def list_members(
    access: Annotated[tuple[Project, str], Depends(require_project_access)],
    db: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationParams, Depends(get_pagination)],
) -> PaginatedResponse[ProjectMemberResponse]:
    """List project members with Geniffy setup instructions (never plaintext keys)."""
    project, _ = access
    rows, total = project_service.list_project_members(
        db, project_id=project.id, limit=pagination.limit, offset=pagination.offset
    )
    items: list[ProjectMemberResponse] = []
    for row in rows:
        item = ProjectMemberResponse.model_validate(row)
        item.key_setup_instructions = project_service.build_scoped_key_instructions(
            project, row.teammate_identity
        )
        items.append(item)
    return PaginatedResponse(
        items=items,
        total=total,
        limit=pagination.limit,
        offset=pagination.offset,
    )


@router.patch("/{member_id}", response_model=ProjectMemberResponse)
def update_member(
    member_id: uuid.UUID,
    payload: ProjectMemberUpdateRequest,
    project: Annotated[Project, Depends(require_project_owner)],
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> ProjectMemberResponse:
    """Update a member's role or external Geniffy key provisioning status (owner only)."""
    member = db.get(ProjectMember, member_id)
    if member is None or member.project_id != project.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project member not found.",
        )
    updated = project_service.update_project_member(
        db,
        project=project,
        member=member,
        actor=current_user,
        role=payload.role,
        key_setup_status=payload.key_setup_status,
    )
    out = ProjectMemberResponse.model_validate(updated)
    out.key_setup_instructions = project_service.build_scoped_key_instructions(
        project, updated.teammate_identity
    )
    return out
