"""Centralized application memory service backed exclusively by Geniffy.

Reuses Phase 0/1 GeniffyClientWrapper, GeniffyMemory, retrieve_briefing,
assert_no_secrets, and UNTRUSTED_MEMORY_NOTICE without mutating shared client state.
"""

from __future__ import annotations

from typing import Any

from memora.config.settings import BackendSettings, validate_geniffy_space_name
from memora.core.exceptions import ConfigurationError, GeniffyValidationError
from memora.db.models import Project
from memora.integrations.geniffy import (
    BriefingResult,
    CorrectionResult,
    GeniffyClientWrapper,
    GeniffyMemory,
    RememberResult,
)
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE
from memora.integrations.geniffy.operations import (
    AskMemoryResult,
    ForgetResult,
    aggregate_agent_contributions,
    detect_agent_from_memory,
)
from memora.integrations.ollama import LocalChatResult, local_memory_chat
from memora.utils.logging import get_logger

logger = get_logger(__name__)


class ApplicationMemoryService:
    """Thread-safe, project-isolated Geniffy memory facade for the FastAPI backend."""

    def __init__(
        self,
        settings: BackendSettings,
        *,
        base_wrapper: GeniffyClientWrapper | None = None,
    ) -> None:
        self._settings = settings
        self._base_wrapper = base_wrapper

    def _get_base_wrapper(self) -> GeniffyClientWrapper:
        if self._base_wrapper is None:
            geniffy_settings = self._settings.to_geniffy_settings()
            self._base_wrapper = GeniffyClientWrapper(geniffy_settings)
        return self._base_wrapper

    def close(self) -> None:
        """Close the shared HTTP connection pool if initialized."""
        if self._base_wrapper is not None:
            self._base_wrapper.close()
            self._base_wrapper = None

    @staticmethod
    def space_for(project: Project) -> str:
        """Resolve and validate the trusted Geniffy space for a Project record."""
        if not project.geniffy_space_name or not project.geniffy_space_name.strip():
            raise ConfigurationError(
                f"Project {project.slug!r} does not have a configured Geniffy space."
            )
        try:
            return validate_geniffy_space_name(project.geniffy_space_name)
        except ValueError as exc:
            raise GeniffyValidationError(str(exc)) from exc

    def _memory_for(self, project: Project) -> GeniffyMemory:
        """Bind a non-mutating GeniffyMemory instance to the project's trusted space."""
        space_name = self.space_for(project)
        base = self._get_base_wrapper()
        scoped_wrapper = base.for_space(space_name, project_id=project.slug)
        return GeniffyMemory(scoped_wrapper)

    def recall(
        self,
        project: Project,
        cue: str,
        *,
        budget_chars: int = 6000,
    ) -> BriefingResult:
        """Retrieve a task-specific Geniffy briefing for the project's trusted space."""
        mem = self._memory_for(project)
        return mem.briefing(cue, project=project.slug, budget_chars=budget_chars)

    def remember(
        self,
        project: Project,
        content: str,
        metadata: dict[str, Any] | None = None,
        *,
        title: str | None = None,
        wait_for_learning: bool = False,
    ) -> RememberResult:
        """Persist verified knowledge into the project's trusted Geniffy space."""
        mem = self._memory_for(project)
        return mem.remember(
            content,
            metadata=metadata,
            title=title,
            wait_for_learning=wait_for_learning,
        )

    def correct(
        self,
        project: Project,
        memory_id: str | int,
        corrected_content: str,
        *,
        reason: str | None = None,
    ) -> CorrectionResult:
        """Correct an outdated Geniffy memory in the project's trusted space."""
        mem = self._memory_for(project)
        text = corrected_content.strip()
        if reason and reason.strip():
            suffix = f" (Reason: {reason.strip()})"
            if len(text) + len(suffix) <= 2000:
                text = f"{text}{suffix}"
        return mem.correct(memory_id, text)

    def forget(
        self,
        project: Project,
        target_type: str,
        target_id: str,
    ) -> ForgetResult:
        """Permanently delete a learned Geniffy memory or ingested source."""
        mem = self._memory_for(project)
        if target_type == "memory":
            return mem.delete_memory(target_id)
        if target_type == "source":
            return mem.delete_source(target_id)
        raise GeniffyValidationError(
            f"Unsupported forget target_type {target_type!r}. Allowed: 'memory', 'source'."
        )

    def ask(self, project: Project, question: str) -> AskMemoryResult:
        """Answer a question strictly from the project's Geniffy memory space."""
        mem = self._memory_for(project)
        return mem.ask(question)

    def graph(self, project: Project, *, history: bool = False) -> dict[str, Any]:
        """Retrieve Geniffy's entity/memory knowledge graph for the project."""
        mem = self._memory_for(project)
        raw = mem.graph(history=history)
        return {
            "project_slug": project.slug,
            "geniffy_space": mem.space,
            "nodes": list(raw.get("nodes") or []),
            "edges": list(raw.get("edges") or []),
            "possible_duplicates": list(raw.get("possible_duplicates") or []),
            "typing": bool(raw.get("typing", False)),
            "trust_notice": UNTRUSTED_MEMORY_NOTICE,
        }

    def local_chat(
        self,
        project: Project,
        message: str,
        *,
        history: list[dict[str, str]] | None = None,
        model: str | None = None,
    ) -> LocalChatResult:
        """Fetch live Geniffy briefing + recent memories and chat locally via Ollama."""
        mem = self._memory_for(project)
        briefing = mem.briefing(message, project=project.slug, budget_chars=8000)
        recent = mem.list_memories(limit=15)
        parts: list[str] = []
        if briefing.briefing_text:
            parts.append(briefing.briefing_text)
        if recent:
            parts.append(
                "\n".join(f"[memory:{m.id}] {m.text}" for m in recent)
            )
        combined_context = "\n\n".join(parts)
        return local_memory_chat(
            message,
            combined_context,
            history=history,
            model=model,
        )

    def context(
        self,
        project: Project,
        *,
        query: str | None = None,
        limit: int = 12,
    ) -> dict[str, Any]:
        """Retrieve supported Geniffy project context (memories, saved, lessons, episodes)."""
        mem = self._memory_for(project)
        if query and query.strip():
            search_res = mem.search(query.strip(), limit=limit)
            return {
                "project_id": str(project.id),
                "project_slug": project.slug,
                "geniffy_space": mem.space,
                "query": search_res.query,
                "memories": [m.model_dump(mode="json") for m in search_res.memories],
                "saved": search_res.saved,
                "lessons": search_res.lessons,
                "episodes": search_res.episodes,
                "intentions": search_res.intentions,
                "trust_notice": UNTRUSTED_MEMORY_NOTICE,
            }

        items = mem.list_memories(limit=limit)
        return {
            "project_id": str(project.id),
            "project_slug": project.slug,
            "geniffy_space": mem.space,
            "query": None,
            "memories": [m.model_dump(mode="json") for m in items],
            "saved": [],
            "lessons": [],
            "episodes": [],
            "intentions": [],
            "trust_notice": UNTRUSTED_MEMORY_NOTICE,
        }

    def contributions(self, project: Project) -> dict[str, Any]:
        """Scan all paginated Geniffy memories in the project space and aggregate per agent."""
        mem = self._memory_for(project)
        items = mem.iter_memories()
        counts = aggregate_agent_contributions(items)
        graph_items: list[dict[str, Any]] = []
        for item in items:
            agent_key = detect_agent_from_memory(item.text, item.source_title) or "geniffy"
            lower = f"{item.source_title or ''}\n{item.text}".lower()
            kind = "memory"
            if (
                "failed_attempt" in lower
                or "dead end" in lower
                or "dead_end" in lower
                or "blocked" in lower
            ):
                kind = "dead_end"
            elif "verified_fix" in lower or "fix:" in lower or "resolved" in lower:
                kind = "fix"
            snippet = (item.source_title or item.text.splitlines()[0] or "").strip()[:72]
            graph_items.append(
                {
                    "id": item.id,
                    "agent": agent_key,
                    "kind": kind,
                    "title": snippet,
                }
            )
        return {
            "project_id": str(project.id),
            "project_slug": project.slug,
            "geniffy_space": mem.space,
            "total_memories": len(items),
            "attributed_memories": sum(entry["memories"] for entry in counts.values()),
            "agents": counts,
            "items": graph_items,
        }
