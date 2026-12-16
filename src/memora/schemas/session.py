"""Session, Attempt, and Handoff API schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from memora.db.models import AttemptOutcome, BriefingStatus, MemoryMode, SessionStatus


class SessionCreateRequest(BaseModel):
    """Create a session metadata record."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    agent_id: uuid.UUID | None = None
    task_title: str = Field(..., min_length=3, max_length=240)
    task_description: str = Field(default="", max_length=5000)
    memory_mode: MemoryMode = MemoryMode.ON
    briefing_requested: bool = True
    briefing_status: BriefingStatus = BriefingStatus.PENDING


class SessionUpdateRequest(BaseModel):
    """Update session lifecycle or briefing state."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    status: SessionStatus | None = None
    briefing_requested: bool | None = None
    briefing_status: BriefingStatus | None = None
    summary: str | None = Field(default=None, max_length=5000)


class SessionResponse(BaseModel):
    """Session metadata response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    agent_id: uuid.UUID | None
    task_title: str
    task_description: str
    memory_mode: str
    started_at: datetime
    ended_at: datetime | None
    status: str
    briefing_requested: bool
    briefing_status: str
    summary: str | None


class AttemptCreateRequest(BaseModel):
    """Record an engineering attempt for a session."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    approach: str = Field(..., min_length=4, max_length=4000)
    reason: str = Field(..., min_length=4, max_length=4000)
    outcome: AttemptOutcome
    evidence: str = Field(default="", max_length=5000)


class AttemptResponse(BaseModel):
    """Attempt record response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    approach: str
    reason: str
    outcome: str
    evidence: str
    created_at: datetime


class HandoffCreateRequest(BaseModel):
    """Create canonical DONE/NEXT/BROKEN handoff for a session."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    done: list[str]
    next: list[str]
    broken: list[str]


class HandoffResponse(BaseModel):
    """Canonical handoff response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    session_id: uuid.UUID
    done: list[str]
    next: list[str]
    broken: list[str]
    created_at: datetime
