"""Project and ProjectMember API schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from memora.db.models import KeySetupStatus, MemberRole


class ProjectCreateRequest(BaseModel):
    """Create a new Memora project mapped 1:1 to a Geniffy space."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(..., min_length=2, max_length=120)
    slug: str | None = Field(default=None, min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    repository_url: str | None = Field(default=None, max_length=500)
    default_branch: str = Field(default="main", min_length=1, max_length=100)
    stack: str = Field(default="", max_length=200)
    geniffy_space_name: str | None = Field(default=None, min_length=1, max_length=128)


class ProjectUpdateRequest(BaseModel):
    """Update mutable project metadata."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    repository_url: str | None = Field(default=None, max_length=500)
    default_branch: str | None = Field(default=None, min_length=1, max_length=100)
    stack: str | None = Field(default=None, max_length=200)


class ProjectResponse(BaseModel):
    """Public project metadata (never includes Geniffy keys)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    slug: str
    description: str
    repository_url: str | None
    default_branch: str
    stack: str
    geniffy_space_name: str
    created_at: datetime
    updated_at: datetime


class ProjectMemberCreateRequest(BaseModel):
    """Register a teammate identity on a project."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    teammate_identity: str = Field(..., min_length=2, max_length=255)
    role: MemberRole = MemberRole.MEMBER
    key_setup_status: KeySetupStatus = KeySetupStatus.PENDING
    user_id: uuid.UUID | None = None


class ProjectMemberResponse(BaseModel):
    """Project member metadata plus external Geniffy key setup instructions."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID | None
    teammate_identity: str
    role: str
    key_setup_status: str
    created_at: datetime
    key_setup_instructions: dict[str, str] | None = None


class ProjectMemberUpdateRequest(BaseModel):
    """Update a project member's role or external key provisioning status."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    role: MemberRole | None = None
    key_setup_status: KeySetupStatus | None = None


class AuditEventResponse(BaseModel):
    """Sanitized project audit event metadata for activity feeds."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    actor_label: str
    event_type: str
    event_metadata: dict[str, Any]
    created_at: datetime
