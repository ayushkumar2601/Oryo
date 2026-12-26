"""Memory API request and response schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class BriefingRequest(BaseModel):
    """Request a task-specific Geniffy briefing for a project."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    cue: str = Field(..., min_length=3, max_length=4000)
    budget_chars: int = Field(default=6000, ge=500, le=40000)


class BriefingApiResponse(BaseModel):
    """Geniffy briefing response (never includes secrets)."""

    project_slug: str
    geniffy_space: str
    cue: str
    briefing_text: str
    now: list[dict[str, Any]]
    due: list[dict[str, Any]]
    lessons: list[dict[str, Any]]
    episodes: list[dict[str, Any]]
    attempts: list[dict[str, Any]]
    memories: list[dict[str, Any]]
    is_empty: bool
    trust_notice: str


class MemoryCorrectApiRequest(BaseModel):
    """Correct an inaccurate memory in the project's Geniffy space."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    memory_id: str = Field(..., min_length=1, max_length=64)
    corrected_content: str = Field(..., min_length=1, max_length=2000)
    reason: str | None = Field(default=None, max_length=500)


class MemoryCorrectApiResponse(BaseModel):
    """Result of correcting a Geniffy memory."""

    project_slug: str
    geniffy_space: str
    memory_id: int
    corrected_text: str
    status: str = "corrected"


class MemoryForgetApiRequest(BaseModel):
    """Permanently delete a learned Geniffy memory or source."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    target_type: Literal["memory", "source"]
    target_id: str = Field(..., min_length=1, max_length=128)
    reason: str = Field(..., min_length=4, max_length=500)


class MemoryForgetApiResponse(BaseModel):
    """Result of forgetting a Geniffy memory or source."""

    project_slug: str
    geniffy_space: str
    target_type: Literal["memory", "source"]
    target_id: str
    status: str = "deleted"


class MemoryAskApiRequest(BaseModel):
    """Ask a question answered strictly from shared Geniffy memory."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    question: str = Field(..., min_length=3, max_length=2000)


class MemoryAskApiResponse(BaseModel):
    """Grounded memory-only Q&A response with citations and contradiction flag."""

    project_slug: str
    geniffy_space: str
    question: str
    answer: str | None = None
    memories: list[dict[str, Any]] = Field(default_factory=list)
    message: str | None = None
    clash: bool = False
    why: str | None = None
    trust_notice: str


class LocalChatTurn(BaseModel):
    """Single conversation turn passed to local Ollama chat."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1, max_length=2000)


class LocalChatApiRequest(BaseModel):
    """Chat with local Ollama Qwen grounded in the project's Geniffy memory."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    message: str = Field(..., min_length=2, max_length=2000)
    history: list[LocalChatTurn] = Field(default_factory=list, max_length=10)
    model: str | None = Field(default=None, max_length=128)


class LocalChatApiResponse(BaseModel):
    """Reply from the on-device Ollama Memory Steward."""

    project_slug: str
    geniffy_space: str
    message: str
    reply: str
    model: str
    context_chars: int
    latency_ms: float
    trust_notice: str
