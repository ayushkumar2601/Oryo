"""Shared domain models for Memora Phase 1 workflows and MCP tools."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE


class FindingCategory(StrEnum):
    """Allowed engineering knowledge categories."""

    SUCCESSFUL_FIX = "successful_fix"
    FAILED_ATTEMPT = "failed_attempt"
    ARCHITECTURE_DECISION = "architecture_decision"
    BUG_DISCOVERY = "bug_discovery"
    TECHNICAL_CONSTRAINT = "technical_constraint"
    LEARNING = "learning"


class ConfidenceLevel(StrEnum):
    """Verification confidence for recorded findings."""

    VERIFIED = "verified"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CategorizedMemoryItem(BaseModel):
    """Single retrieved memory or saved passage with provenance."""

    id: str
    title: str = ""
    content: str
    category: str = "general"
    source_id: str | None = None
    said_at: str | None = None
    status: str = "current"
    provenance: str = "geniffy"


class CategorizedContext(BaseModel):
    """Context grouped to distinguish verified knowledge, dead ends, and open work."""

    verified_facts: list[CategorizedMemoryItem] = Field(default_factory=list)
    failed_attempts: list[CategorizedMemoryItem] = Field(default_factory=list)
    successful_fixes: list[CategorizedMemoryItem] = Field(default_factory=list)
    architecture_decisions: list[CategorizedMemoryItem] = Field(default_factory=list)
    unverified_notes: list[CategorizedMemoryItem] = Field(default_factory=list)
    outstanding_work: list[CategorizedMemoryItem] = Field(default_factory=list)


class SessionState(BaseModel):
    """In-memory lifecycle tracking for an active agent session (no local DB)."""

    session_id: str
    task: str
    agent_name: str
    project_id: str
    developer_id: str | None = None
    started_at: str
    finished_at: str | None = None
    is_closed: bool = False
    recorded_finding_ids: list[str] = Field(default_factory=list)


class StartSessionResult(BaseModel):
    """Structured session initialization payload returned to coding agents."""

    session_id: str
    project_id: str
    agent_name: str
    task: str
    briefing_text: str = ""
    context: CategorizedContext = Field(default_factory=CategorizedContext)
    outstanding_handoffs: list[CategorizedMemoryItem] = Field(default_factory=list)
    trust_notice: str = UNTRUSTED_MEMORY_NOTICE
    is_empty: bool = True


class SearchHistoryResult(BaseModel):
    """Categorized history search results for an active session."""

    session_id: str
    query: str
    category: FindingCategory | None = None
    total_matches: int = 0
    failed_attempts: list[CategorizedMemoryItem] = Field(default_factory=list)
    successful_fixes: list[CategorizedMemoryItem] = Field(default_factory=list)
    findings: list[CategorizedMemoryItem] = Field(default_factory=list)
    trust_notice: str = UNTRUSTED_MEMORY_NOTICE


class RecordFindingResult(BaseModel):
    """Actual Geniffy persistence result for a recorded engineering finding."""

    session_id: str
    category: FindingCategory
    title: str
    source_id: str
    status: str
    facts_count: int | None = None
    labels: dict[str, str] = Field(default_factory=dict)
    recorded_at: str


class CorrectMemoryResult(BaseModel):
    """Result of correcting an outdated or wrong Geniffy memory."""

    memory_id: int
    corrected_content: str
    reason: str
    status: str = "corrected"


class HandoffPayload(BaseModel):
    """Validated DONE / NEXT / BROKEN handoff sections."""

    done: list[str] = Field(default_factory=list)
    next: list[str] = Field(default_factory=list)
    broken: list[str] = Field(default_factory=list)
    summary: str | None = None
    files_changed: list[str] = Field(default_factory=list)
    tests_run: list[str] = Field(default_factory=list)


class FinishSessionResult(BaseModel):
    """Actual Geniffy persistence result for a finished session handoff."""

    session_id: str
    agent_name: str
    project_id: str
    handoff_markdown: str
    source_id: str
    status: str
    facts_count: int | None = None
    persisted: bool = True
    finished_at: str
