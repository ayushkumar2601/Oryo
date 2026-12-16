"""Strict Pydantic v2 input schemas for Memora MCP tools."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from memora.core.models import ConfidenceLevel, FindingCategory


class StartSessionInput(BaseModel):
    """Input schema for memora_start_session."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    task: str = Field(..., min_length=3, max_length=4000)
    agent_name: str = Field(..., min_length=2, max_length=64)
    project_id: str = Field(..., min_length=1, max_length=128)
    developer_id: str | None = Field(default=None, max_length=128)


class SearchHistoryInput(BaseModel):
    """Input schema for memora_search_history."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    query: str = Field(..., min_length=2, max_length=2000)
    session_id: str = Field(..., min_length=6, max_length=128)
    category: FindingCategory | None = None
    limit: int = Field(default=10, ge=1, le=50)


class RecordFindingInput(BaseModel):
    """Input schema for memora_record_finding."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    session_id: str = Field(..., min_length=6, max_length=128)
    category: FindingCategory
    title: str = Field(..., min_length=4, max_length=240)
    content: str = Field(..., min_length=10, max_length=20000)
    evidence: str = Field(default="", max_length=5000)
    files_affected: list[str] = Field(default_factory=list, max_length=50)
    confidence: ConfidenceLevel = ConfidenceLevel.VERIFIED


class CorrectMemoryInput(BaseModel):
    """Input schema for memora_correct_memory."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    memory_id: str = Field(..., min_length=1, max_length=64)
    corrected_content: str = Field(..., min_length=1, max_length=2000)
    reason: str = Field(..., min_length=4, max_length=500)


class FinishSessionInput(BaseModel):
    """Input schema for memora_finish_session."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    session_id: str = Field(..., min_length=6, max_length=128)
    done: list[str]
    next: list[str]
    broken: list[str]
    summary: str | None = Field(default=None, max_length=4000)
    files_changed: list[str] = Field(default_factory=list, max_length=100)
    tests_run: list[str] = Field(default_factory=list, max_length=100)
