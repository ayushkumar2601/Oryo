"""EvaluationRun API schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from memora.db.models import AgentProvider, AttemptOutcome, MemoryMode


class EvaluationCreateRequest(BaseModel):
    """Record real observed evaluation metrics (never synthetic data)."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    session_id: uuid.UUID | None = None
    task_label: str = Field(..., min_length=3, max_length=240)
    memory_mode: MemoryMode
    agent_provider: AgentProvider
    outcome: AttemptOutcome | None = None
    memory_retrieved: bool | None = None
    elapsed_seconds: float | None = Field(default=None, ge=0.0)
    steps_count: int | None = Field(default=None, ge=0)
    failed_attempts_count: int | None = Field(default=None, ge=0)
    token_count: int | None = Field(default=None, ge=0)
    repository_revision: str | None = Field(default=None, max_length=100)
    methodology_notes: str = Field(default="", max_length=4000)


class EvaluationResponse(BaseModel):
    """EvaluationRun response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    session_id: uuid.UUID | None
    task_label: str
    memory_mode: str
    agent_provider: str
    outcome: str | None
    memory_retrieved: bool | None
    elapsed_seconds: float | None
    steps_count: int | None
    failed_attempts_count: int | None
    token_count: int | None
    repository_revision: str | None
    methodology_notes: str
    created_at: datetime
