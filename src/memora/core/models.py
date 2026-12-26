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
    verification_command: str | None = None
    exit_code: int | None = None
    commit_sha: str | None = None


class CorrectMemoryResult(BaseModel):
    """Result of correcting an outdated or wrong Geniffy memory."""

    memory_id: int
    corrected_content: str
    reason: str
    status: str = "corrected"


class ForgetMemoryResult(BaseModel):
    """Result of permanently forgetting a Geniffy memory or deleting a source."""

    target_type: str
    target_id: str
    reason: str
    status: str = "deleted"


class RetestItemResult(BaseModel):
    """Result of replaying a single saved proof verification command."""

    memory_id: int | None = None
    title: str
    command: str
    status: str  # "pass" | "regression" | "skipped"
    exit_code: int | None = None
    duration_ms: float = 0.0
    reason: str = ""
    output_excerpt: str = ""


class RetestReport(BaseModel):
    """Aggregate report from zero-LLM proof replay (`oryo retest`)."""

    total: int = 0
    passed: int = 0
    regressions: int = 0
    skipped: int = 0
    dry_run: bool = False
    llm_calls: int = 0
    results: list[RetestItemResult] = Field(default_factory=list)
    trust_notice: str = UNTRUSTED_MEMORY_NOTICE


class DiffWarning(BaseModel):
    """Single warning linking a git diff hunk to a recorded dead-end or stale memory."""

    memory_id: str
    title: str
    severity: str  # "blocked" | "warn"
    kind: str  # "failed_attempt" | "stale"
    matched_files: list[str] = Field(default_factory=list)
    matched_tokens: list[str] = Field(default_factory=list)
    excerpt: str = ""


class DiffCheckResult(BaseModel):
    """Result of checking a git diff against recorded negative/stale memories."""

    status: str  # "clean" | "warn" | "blocked"
    files_changed: list[str] = Field(default_factory=list)
    warnings: list[DiffWarning] = Field(default_factory=list)
    checked_memories: int = 0
    trust_notice: str = UNTRUSTED_MEMORY_NOTICE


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
