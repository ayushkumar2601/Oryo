"""Agent registration and status schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from memora.db.models import AgentProvider, ConnectionStatus


class AgentCreateRequest(BaseModel):
    """Register a coding agent for a project."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    provider: AgentProvider
    display_name: str = Field(..., min_length=2, max_length=120)
    member_id: uuid.UUID | None = None


class AgentUpdateRequest(BaseModel):
    """Update agent connection status or display name."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    connection_status: ConnectionStatus | None = None
    last_seen_at: datetime | None = None


class AgentResponse(BaseModel):
    """Agent metadata response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    member_id: uuid.UUID | None
    provider: str
    display_name: str
    connection_status: str
    last_seen_at: datetime | None
    created_at: datetime
