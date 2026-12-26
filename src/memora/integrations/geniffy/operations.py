"""Verified Geniffy memory read, write, search, and correction operations."""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Any

from pydantic import BaseModel, Field

from memora.core.exceptions import (
    GeniffyTimeoutError,
    GeniffyValidationError,
    SecretContentError,
)
from memora.utils.logging import get_logger

from .briefing import BriefingResult, retrieve_briefing
from .client import AuthStatus, GeniffyClientWrapper, SkillsReviewStatus, map_geniffy_error

logger = get_logger(__name__)

_MAX_LABELS = 20
_LABEL_KEY_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_MAX_CORRECTION_CHARS = 2000

_FORBIDDEN_SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Geniffy API/OAuth token", re.compile(r"\bgnf_(?:live|test|at|rt)_[A-Za-z0-9._-]{8,}\b")),
    ("OpenAI/Anthropic-style key", re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private key block", re.compile(r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----")),
    (
        "Inline credential assignment",
        re.compile(r"(?i)\b(?:password|passwd|api_secret|access_token)\s*=\s*['\"]?[^\s'\"]{8,}"),
    ),
)


def assert_no_secrets(content: str) -> None:
    """Reject content containing obvious API keys, tokens, or private keys."""
    for label, pattern in _FORBIDDEN_SECRET_PATTERNS:
        if pattern.search(content):
            raise SecretContentError(
                f"Refusing to persist memory containing potential secret ({label})."
            )


def _parse_memory_id(memory_id: int | str) -> int:
    """Accept integer IDs or Geniffy MCP-style 'memory:<n>' identifiers."""
    if isinstance(memory_id, bool):
        raise GeniffyValidationError("memory_id cannot be a boolean.")
    if isinstance(memory_id, int):
        if memory_id <= 0:
            raise GeniffyValidationError("memory_id must be a positive integer.")
        return memory_id
    raw = str(memory_id).strip()
    if raw.startswith("memory:"):
        raw = raw.removeprefix("memory:").strip()
    if not raw.isdigit() or int(raw) <= 0:
        raise GeniffyValidationError("memory_id must be a positive integer or 'memory:<n>'.")
    return int(raw)


def _build_labels(
    metadata: dict[str, Any] | None,
    *,
    default_project: str,
) -> dict[str, str]:
    """Convert arbitrary metadata into Geniffy-compliant string labels."""
    labels: dict[str, str] = {"project": default_project}
    if not metadata:
        return labels

    for raw_key, raw_val in metadata.items():
        if raw_val is None:
            continue
        key = str(raw_key).strip()
        if not key or not _LABEL_KEY_RE.match(key):
            raise GeniffyValidationError(
                f"Invalid metadata label key {key!r}: only letters, digits, '.', '_', '-' allowed."
            )
        if len(labels) >= _MAX_LABELS and key not in labels:
            raise GeniffyValidationError(
                f"Geniffy supports at most {_MAX_LABELS} labels per memory."
            )
        labels[key] = str(raw_val)[:200]
    return labels


class MemoryItem(BaseModel):
    """Normalized representation of a Geniffy memory fact."""

    id: int
    text: str
    kind: str = "detail"
    about: str | None = None
    status: str = "current"
    said_at: str | None = None
    learned_at: str | None = None
    quote: str | None = None
    source_id: str | None = None
    source_title: str | None = None


class MemoryDetailResult(BaseModel):
    """A single memory with its revision history."""

    memory: MemoryItem
    history: list[MemoryItem] = Field(default_factory=list)


class RememberResult(BaseModel):
    """Result of persisting a verified finding or decision into Geniffy."""

    source_id: str
    status: str
    title: str
    facts_count: int | None = None
    external_id: str | None = None
    labels: dict[str, str] = Field(default_factory=dict)


class SourceStatusResult(BaseModel):
    """Learning status of a persisted Geniffy source."""

    source_id: str
    status: str
    facts_count: int | None = None
    error: str | None = None
    done: bool = False


class SearchResult(BaseModel):
    """Combined search results including learned memories and newly saved passages."""

    query: str
    memories: list[MemoryItem] = Field(default_factory=list)
    saved: list[dict[str, Any]] = Field(default_factory=list)
    lessons: list[dict[str, Any]] = Field(default_factory=list)
    episodes: list[dict[str, Any]] = Field(default_factory=list)
    intentions: list[dict[str, Any]] = Field(default_factory=list)


class CorrectionResult(BaseModel):
    """Result of correcting an inaccurate Geniffy memory."""

    memory_id: int
    corrected_text: str
    raw: dict[str, Any] = Field(default_factory=dict)


class ForgetResult(BaseModel):
    """Result of deleting a Geniffy memory fact or source."""

    target_type: str
    target_id: str
    status: str = "deleted"
    raw: dict[str, Any] = Field(default_factory=dict)


class AskMemoryResult(BaseModel):
    """Memory-only Q&A answer from Geniffy with citations and contradiction flag."""

    question: str
    answer: str | None = None
    memories: list[MemoryItem] = Field(default_factory=list)
    message: str | None = None
    clash: bool = False
    why: str | None = None


def _to_memory_item(mem: Any) -> MemoryItem:
    source = getattr(mem, "source", None)
    return MemoryItem(
        id=int(mem.id),
        text=str(mem.text),
        kind=str(getattr(mem, "kind", "detail")),
        about=getattr(mem, "about", None),
        status=str(getattr(mem, "status", "current")),
        said_at=getattr(mem, "said_at", None),
        learned_at=getattr(mem, "learned_at", None),
        quote=getattr(mem, "quote", None),
        source_id=getattr(source, "id", None) if source else None,
        source_title=getattr(source, "title", None) if source else None,
    )


class GeniffyMemory:
    """High-level interface for Memora's shared Geniffy project memory."""

    def __init__(self, wrapper: GeniffyClientWrapper) -> None:
        self._wrapper = wrapper

    @property
    def space(self) -> str:
        """Configured shared Geniffy space identifier."""
        return self._wrapper.settings.geniffy_project_space

    @property
    def project_id(self) -> str:
        """Logical Memora project identifier."""
        return self._wrapper.settings.memora_project_id

    def verify_auth(self) -> AuthStatus:
        """Verify credentials against Geniffy."""
        return self._wrapper.verify_auth()

    def briefing(
        self,
        task: str,
        *,
        project: str | None = None,
        budget_chars: int = 6000,
        focus_areas: Sequence[str] | None = None,
    ) -> BriefingResult:
        """Retrieve relevant shared project context before starting work."""
        return retrieve_briefing(
            self._wrapper,
            task,
            project=project,
            budget_chars=budget_chars,
            focus_areas=focus_areas,
        )

    def remember(
        self,
        content: str,
        metadata: dict[str, Any] | None = None,
        *,
        title: str | None = None,
        external_id: str | None = None,
        wait_for_learning: bool = False,
        wait_timeout: float = 60.0,
    ) -> RememberResult:
        """Persist verified project knowledge into the shared Geniffy space."""
        cleaned = content.strip()
        if not cleaned:
            raise GeniffyValidationError("Cannot remember empty content.")
        assert_no_secrets(cleaned)

        meta = dict(metadata or {})
        resolved_title = title or (str(meta.pop("title")) if "title" in meta else None)
        resolved_external_id = external_id or (
            str(meta.pop("external_id")) if "external_id" in meta else None
        )
        labels = _build_labels(meta, default_project=self.project_id)

        try:
            source = self._wrapper.client.memories.add(
                cleaned,
                title=resolved_title,
                external_id=resolved_external_id,
                labels=labels,
            )
            if wait_for_learning:
                source = self._wrapper.client.sources.wait(source.id, timeout=wait_timeout)
                if source.status == "reading":
                    raise GeniffyTimeoutError(
                        f"Timed out waiting for Geniffy source {source.id} to finish learning."
                    )
                if source.status == "failed":
                    raise GeniffyValidationError(
                        source.error or f"Geniffy failed to learn source {source.id}."
                    )
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        logger.info(
            "Saved memory source to Geniffy",
            extra={
                "space": self.space,
                "source_id": source.id,
                "status": source.status,
                "facts_count": source.facts,
            },
        )
        return RememberResult(
            source_id=source.id,
            status=source.status,
            title=source.title,
            facts_count=source.facts,
            external_id=source.external_id,
            labels={**labels, **(source.labels or {})},
        )

    def wait_for_source(self, source_id: str, *, timeout: float = 60.0) -> SourceStatusResult:
        """Wait until Geniffy finishes learning from a submitted source."""
        if not source_id.strip():
            raise GeniffyValidationError("source_id cannot be empty.")
        try:
            source = self._wrapper.client.sources.wait(source_id.strip(), timeout=timeout)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        if source.status == "reading":
            raise GeniffyTimeoutError(
                f"Timed out after {timeout}s waiting for source {source.id} to finish learning."
            )
        return SourceStatusResult(
            source_id=source.id,
            status=source.status,
            facts_count=source.facts,
            error=source.error,
            done=source.done,
        )

    def search(
        self,
        query: str,
        *,
        limit: int = 10,
        labels: dict[str, str] | None = None,
    ) -> SearchResult:
        """Search learned memories, saved text passages, lessons, and episodes."""
        cleaned = query.strip()
        if not cleaned:
            raise GeniffyValidationError("Search query cannot be empty.")
        if not (1 <= limit <= 50):
            raise GeniffyValidationError("Search limit must be between 1 and 50.")

        try:
            raw = self._wrapper.client.search_full(cleaned, limit=limit, labels=labels)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        return SearchResult(
            query=cleaned,
            memories=[_to_memory_item(m) for m in raw.get("memories") or []],
            saved=list(raw.get("saved") or []),
            lessons=list(raw.get("lessons") or []),
            episodes=list(raw.get("episodes") or []),
            intentions=list(raw.get("intentions") or []),
        )

    def list_memories(
        self,
        *,
        kind: str = "all",
        limit: int = 20,
        labels: dict[str, str] | None = None,
    ) -> list[MemoryItem]:
        """List memories in the shared project space, newest first."""
        try:
            page = self._wrapper.client.memories.list(kind=kind, limit=limit, labels=labels)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc
        return [_to_memory_item(m) for m in page.memories]

    def iter_memories(
        self,
        *,
        kind: str = "all",
        labels: dict[str, str] | None = None,
    ) -> list[MemoryItem]:
        """Iterate across all paginated memories in the shared project space."""
        try:
            items = list(self._wrapper.client.memories.iter(kind=kind, labels=labels))
        except Exception as exc:
            raise map_geniffy_error(exc) from exc
        return [_to_memory_item(m) for m in items]

    def get_memory(self, memory_id: int | str) -> MemoryDetailResult:
        """Fetch a specific memory and its correction history."""
        parsed_id = _parse_memory_id(memory_id)
        try:
            detail = self._wrapper.client.memories.get(parsed_id)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc
        return MemoryDetailResult(
            memory=_to_memory_item(detail.memory),
            history=[_to_memory_item(item) for item in detail.history],
        )

    def correct(self, memory_id: int | str, corrected_content: str) -> CorrectionResult:
        """Mark an inaccurate memory wrong and record the corrected truth."""
        parsed_id = _parse_memory_id(memory_id)
        cleaned = corrected_content.strip()
        if not cleaned:
            raise GeniffyValidationError("corrected_content cannot be empty.")
        if len(cleaned) > _MAX_CORRECTION_CHARS:
            raise GeniffyValidationError(
                f"corrected_content exceeds Geniffy's {_MAX_CORRECTION_CHARS}-character limit."
            )
        assert_no_secrets(cleaned)

        try:
            raw = self._wrapper.client.memories.correct(parsed_id, cleaned)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        logger.info(
            "Corrected Geniffy memory",
            extra={"space": self.space, "memory_id": parsed_id},
        )
        return CorrectionResult(
            memory_id=parsed_id,
            corrected_text=cleaned,
            raw=dict(raw) if isinstance(raw, dict) else {"result": raw},
        )

    def check_skills_review(self, *, project: str | None = None) -> SkillsReviewStatus:
        """Check whether Geniffy Skills Review ('Approve everything first') is enabled."""
        return self._wrapper.get_skills_review_status(project=project)

    def delete_memory(self, memory_id: int | str) -> ForgetResult:
        """Permanently delete a learned memory fact by ID."""
        parsed_id = _parse_memory_id(memory_id)
        try:
            raw = self._wrapper.client.memories.delete(parsed_id)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        logger.info(
            "Deleted Geniffy memory",
            extra={"space": self.space, "memory_id": parsed_id},
        )
        return ForgetResult(
            target_type="memory",
            target_id=str(parsed_id),
            status="deleted",
            raw=dict(raw) if isinstance(raw, dict) else {"result": raw},
        )

    def delete_source(self, source_id: str) -> ForgetResult:
        """Permanently delete an ingested source by source_id."""
        cleaned = source_id.strip()
        if not cleaned:
            raise GeniffyValidationError("source_id cannot be empty.")
        try:
            raw = self._wrapper.client.sources.delete(cleaned)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        logger.info(
            "Deleted Geniffy source",
            extra={"space": self.space, "source_id": cleaned},
        )
        return ForgetResult(
            target_type="source",
            target_id=cleaned,
            status="deleted",
            raw=dict(raw) if isinstance(raw, dict) else {"result": raw},
        )

    def ask(
        self,
        question: str,
        *,
        labels: dict[str, str] | None = None,
    ) -> AskMemoryResult:
        """Answer a question drawn strictly from shared Geniffy memory."""
        cleaned = question.strip()
        if len(cleaned) < 3:
            raise GeniffyValidationError("Question must be at least 3 characters.")
        assert_no_secrets(cleaned)
        try:
            ans = self._wrapper.client.ask(cleaned, labels=labels)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc

        cited = [_to_memory_item(m) for m in (getattr(ans, "memories", None) or [])]
        return AskMemoryResult(
            question=str(getattr(ans, "question", cleaned)),
            answer=getattr(ans, "answer", None),
            memories=cited,
            message=getattr(ans, "message", None),
            clash=bool(getattr(ans, "clash", False)),
            why=getattr(ans, "why", None),
        )

    def graph(self, *, history: bool = False) -> dict[str, Any]:
        """Return Geniffy's entity/memory knowledge graph."""
        try:
            raw = self._wrapper.client.graph(history=history)
        except Exception as exc:
            raise map_geniffy_error(exc) from exc
        return dict(raw) if isinstance(raw, dict) else {"nodes": [], "edges": []}


AGENT_CONTRIBUTION_KEYS: tuple[str, ...] = (
    "claude",
    "kiro",
    "antigravity",
    "gemini",
    "codex",
    "local_llm",
)


def detect_agent_from_memory(text: str, source_title: str | None) -> str | None:
    """Attribute a Geniffy memory to a coding agent or local LLM using shared rules."""
    haystack = f"{source_title or ''}\n{text}".lower()
    if "ollama" in haystack or "qwen" in haystack or "distilled by" in haystack:
        return "local_llm"
    for name in ("claude", "kiro", "antigravity", "gemini", "codex"):
        if f"agent: {name}" in haystack or f"sess-{name}" in haystack or f"{name}-" in haystack:
            return name
    for name in ("claude", "kiro", "antigravity", "gemini", "codex"):
        if name in haystack:
            return name
    return None


def aggregate_agent_contributions(memories: list[MemoryItem]) -> dict[str, dict[str, int]]:
    """Aggregate memory, verified-fix, and dead-end counts per agent across memories."""
    counts: dict[str, dict[str, int]] = {
        key: {"memories": 0, "fixes": 0, "dead_ends": 0}
        for key in AGENT_CONTRIBUTION_KEYS
    }
    for mem in memories:
        agent_key = detect_agent_from_memory(mem.text, mem.source_title)
        if not agent_key or agent_key not in counts:
            continue
        counts[agent_key]["memories"] += 1
        lower = f"{mem.source_title or ''}\n{mem.text}".lower()
        if "verified_fix" in lower or "fix:" in lower or "resolved" in lower:
            counts[agent_key]["fixes"] += 1
        if (
            "failed_attempt" in lower
            or "dead end" in lower
            or "dead_end" in lower
            or "avoid" in lower
        ):
            counts[agent_key]["dead_ends"] += 1
    return counts
