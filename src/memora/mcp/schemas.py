"""Strict Pydantic v2 input schemas for Memora MCP tools."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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
    verification_command: str | None = Field(default=None, max_length=500)
    exit_code: int | None = Field(default=None)
    commit_sha: str | None = Field(default=None, max_length=40)

    @field_validator("exit_code", mode="before")
    @classmethod
    def reject_bool_exit_code(cls, value: object) -> object:
        if isinstance(value, bool):
            raise ValueError("exit_code must be an integer, not a boolean.")
        return value

    @model_validator(mode="after")
    def check_proof_gate(self) -> RecordFindingInput:
        if self.category == FindingCategory.SUCCESSFUL_FIX and (
            self.verification_command is not None or self.exit_code is not None
        ):
            if not self.verification_command or not self.verification_command.strip():
                raise ValueError("successful_fix requires a non-empty verification_command.")
            if type(self.exit_code) is not int or self.exit_code != 0:
                raise ValueError("exit_code must be literal integer 0 for successful_fix.")
        return self


class ForgetMemoryInput(BaseModel):
    """Input schema for memora_forget."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    target_type: Literal["memory", "source"]
    target_id: str = Field(..., min_length=1, max_length=128)
    reason: str = Field(..., min_length=4, max_length=500)


class CheckDiffInput(BaseModel):
    """Input schema for memora_check_diff."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    session_id: str = Field(..., min_length=6, max_length=128)
    diff_text: str = Field(..., min_length=1, max_length=65536)
    limit: int = Field(default=50, ge=1, le=100)


class LocalBriefInput(BaseModel):
    """Input schema for memora_local_brief (Ollama on-device briefing compression)."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    task: str = Field(..., min_length=3, max_length=2000)
    model: str | None = Field(default=None, max_length=128)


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
