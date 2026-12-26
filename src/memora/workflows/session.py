"""High-level Phase 1 coding-agent workflow orchestration backed by Geniffy."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from memora.core.exceptions import SessionConflictError, WorkflowValidationError
from memora.core.models import (
    ConfidenceLevel,
    CorrectMemoryResult,
    DiffCheckResult,
    FindingCategory,
    FinishSessionResult,
    ForgetMemoryResult,
    RecordFindingResult,
    SearchHistoryResult,
    SessionState,
    StartSessionResult,
)
from memora.integrations.geniffy.operations import GeniffyMemory, SearchResult, assert_no_secrets
from memora.utils.logging import get_logger

from .context import (
    build_categorized_context,
    classify_search_results,
    extract_outstanding_handoffs,
)
from .findings import persist_finding
from .guardrail import check_diff_against_memory
from .handoff import persist_handoff
from .validators import (
    validate_agent_name,
    validate_finding,
    validate_handoff,
    validate_project_id,
    validate_query,
    validate_session_id,
    validate_task,
)

logger = get_logger(__name__)


class MemoraWorkflow:
    """Orchestrates Memora agent sessions, findings, search, corrections, and handoffs."""

    def __init__(
        self,
        memory: GeniffyMemory,
        *,
        wait_for_learning: bool = False,
        wait_timeout: float = 60.0,
    ) -> None:
        self._memory = memory
        self._wait_for_learning = wait_for_learning
        self._wait_timeout = wait_timeout
        self._sessions: dict[str, SessionState] = {}

    @property
    def trusted_project_id(self) -> str:
        """Trusted project ID configured on the server."""
        return self._memory.project_id

    def get_session(self, session_id: str) -> SessionState:
        """Retrieve and validate an active (non-closed) session."""
        clean_id = validate_session_id(session_id)
        state = self._sessions.get(clean_id)
        if state is None:
            raise SessionConflictError(
                f"Unknown session_id {clean_id!r}. Call memora_start_session first."
            )
        if state.is_closed:
            raise SessionConflictError(
                f"Session {clean_id!r} is already finished and cannot accept new operations."
            )
        return state

    def start_session(
        self,
        *,
        task: str,
        agent_name: str,
        project_id: str,
        developer_id: str | None = None,
    ) -> StartSessionResult:
        """Start a new Memora session and retrieve task briefing, attempts, and handoffs."""
        clean_task = validate_task(task)
        clean_agent = validate_agent_name(agent_name)
        clean_project = validate_project_id(project_id, self.trusted_project_id)
        clean_dev = developer_id.strip() if developer_id and developer_id.strip() else None
        if clean_dev:
            assert_no_secrets(clean_dev)

        session_id = f"sess-{clean_agent}-{uuid.uuid4().hex[:10]}"
        if session_id in self._sessions:
            raise SessionConflictError(f"Duplicate session_id generated: {session_id!r}.")

        # Search without Geniffy label filters so `saved`, `lessons`, `episodes`, and `intentions`
        # are preserved alongside `memories` (space isolation is enforced via X-Geniffy-Space).
        briefing = self._memory.briefing(clean_task, project=clean_project)
        attempts_search: SearchResult | None = self._memory.search(clean_task, limit=10)
        handoff_search: SearchResult | None = self._memory.search(
            "HANDOFF DONE NEXT BROKEN",
            limit=5,
        )

        context = build_categorized_context(briefing, attempts_search)
        handoffs = extract_outstanding_handoffs(handoff_search)
        if not handoffs:
            handoffs = extract_outstanding_handoffs(attempts_search)

        state = SessionState(
            session_id=session_id,
            task=clean_task,
            agent_name=clean_agent,
            project_id=clean_project,
            developer_id=clean_dev,
            started_at=datetime.now(UTC).isoformat(),
        )
        self._sessions[session_id] = state

        logger.info(
            "Started Memora session",
            extra={
                "session_id": session_id,
                "agent_name": clean_agent,
                "project_id": clean_project,
                "briefing_empty": briefing.is_empty,
            },
        )
        has_search_hits = bool(attempts_search.memories or attempts_search.saved)
        return StartSessionResult(
            session_id=session_id,
            project_id=clean_project,
            agent_name=clean_agent,
            task=clean_task,
            briefing_text=briefing.briefing_text,
            context=context,
            outstanding_handoffs=handoffs,
            is_empty=briefing.is_empty and not handoffs and not has_search_hits,
        )

    def search_history(
        self,
        *,
        query: str,
        session_id: str,
        category: FindingCategory | str | None = None,
        limit: int = 10,
    ) -> SearchHistoryResult:
        """Search shared project history, highlighting failed attempts and verified fixes."""
        session = self.get_session(session_id)
        clean_query = validate_query(query)

        parsed_category: FindingCategory | None = None
        if category is not None:
            try:
                parsed_category = FindingCategory(category)
            except ValueError as exc:
                allowed = ", ".join(c.value for c in FindingCategory)
                raise WorkflowValidationError(
                    f"Invalid category {category!r}. Allowed: {allowed}."
                ) from exc

        raw = self._memory.search(clean_query, limit=limit)
        findings, failed_attempts, successful_fixes = classify_search_results(
            raw,
            category_filter=parsed_category,
            project_filter=session.project_id,
        )

        return SearchHistoryResult(
            session_id=session.session_id,
            query=clean_query,
            category=parsed_category,
            total_matches=len(findings),
            failed_attempts=failed_attempts,
            successful_fixes=successful_fixes,
            findings=findings,
        )

    def record_finding(
        self,
        *,
        session_id: str,
        category: FindingCategory | str,
        title: str,
        content: str,
        evidence: str,
        files_affected: Sequence[str] | None,
        confidence: ConfidenceLevel | str = ConfidenceLevel.VERIFIED,
        verification_command: str | None = None,
        exit_code: int | None = None,
        commit_sha: str | None = None,
    ) -> RecordFindingResult:
        """Validate and persist a verified engineering finding into Geniffy."""
        session = self.get_session(session_id)
        (
            parsed_category,
            clean_title,
            clean_content,
            clean_evidence,
            clean_files,
            parsed_confidence,
        ) = validate_finding(
            category=category,
            title=title,
            content=content,
            evidence=evidence,
            files_affected=files_affected,
            confidence=confidence,
        )

        result = persist_finding(
            self._memory,
            session=session,
            category=parsed_category,
            title=clean_title,
            content=clean_content,
            evidence=clean_evidence,
            files_affected=clean_files,
            confidence=parsed_confidence,
            verification_command=verification_command,
            exit_code=exit_code,
            commit_sha=commit_sha,
            wait_for_learning=self._wait_for_learning,
            wait_timeout=self._wait_timeout,
        )
        session.recorded_finding_ids.append(result.source_id)
        return result

    def forget_memory(
        self,
        *,
        target_type: str,
        target_id: str,
        reason: str,
    ) -> ForgetMemoryResult:
        """Permanently delete a learned Geniffy memory or ingested source."""
        clean_reason = reason.strip()
        if len(clean_reason) < 4:
            raise WorkflowValidationError("Forget reason must be at least 4 characters.")
        if target_type == "memory":
            res = self._memory.delete_memory(target_id)
        elif target_type == "source":
            res = self._memory.delete_source(target_id)
        else:
            raise WorkflowValidationError(
                f"Invalid target_type {target_type!r}. Allowed: 'memory', 'source'."
            )
        return ForgetMemoryResult(
            target_type=res.target_type,
            target_id=res.target_id,
            reason=clean_reason,
            status=res.status,
        )

    def check_diff(
        self,
        *,
        session_id: str,
        diff_text: str,
        limit: int = 50,
    ) -> DiffCheckResult:
        """Check a unified git diff against recorded failed_attempt and STALE memories."""
        self.get_session(session_id)
        capped = max(1, min(limit, 100))
        memories = list(self._memory.list_memories(limit=capped))
        try:
            search_res = self._memory.search("FAILED_ATTEMPT dead end STALE", limit=min(50, capped))
            memories.extend(search_res.memories)
            for idx, passage in enumerate(search_res.saved):
                text = str(passage.get("text") or passage.get("content") or "").strip()
                if text:
                    from memora.integrations.geniffy.operations import MemoryItem

                    memories.append(
                        MemoryItem(
                            id=-(idx + 1),
                            text=text,
                            kind="saved",
                            source_id=str(passage.get("source_id") or "") or None,
                        )
                    )
        except Exception:
            pass
        return check_diff_against_memory(diff_text, memories)

    def correct_memory(
        self,
        *,
        memory_id: int | str,
        corrected_content: str,
        reason: str,
    ) -> CorrectMemoryResult:
        """Correct an outdated or inaccurate Geniffy memory with an explicit reason."""
        clean_reason = reason.strip()
        if len(clean_reason) < 4:
            raise WorkflowValidationError(
                "Correction reason must be at least 4 characters."
            )
        clean_content = corrected_content.strip()
        if not clean_content:
            raise WorkflowValidationError("corrected_content cannot be empty.")
        if len(clean_content) > 2000:
            raise WorkflowValidationError("corrected_content cannot exceed 2000 characters.")
        assert_no_secrets(clean_reason)
        assert_no_secrets(clean_content)

        # Preserve correction reason within Geniffy's 2000-char PATCH /v1/memories/{id} limit.
        suffix = f" (Correction reason: {clean_reason})"
        if len(clean_content) + len(suffix) <= 2000:
            combined = f"{clean_content}{suffix}"
        else:
            prefix = " (Reason: "
            avail = 2000 - len(clean_content) - len(prefix) - 4  # "...)"
            if avail > 0:
                combined = f"{clean_content}{prefix}{clean_reason[:avail]}...)"
            else:
                combined = clean_content

        res = self._memory.correct(memory_id, combined)
        return CorrectMemoryResult(
            memory_id=res.memory_id,
            corrected_content=res.corrected_text,
            reason=clean_reason,
            status=str(res.raw.get("status") or "corrected"),
        )

    def finish_session(
        self,
        *,
        session_id: str,
        done: Sequence[str] | None,
        next_items: Sequence[str] | None,
        broken: Sequence[str] | None,
        summary: str | None = None,
        files_changed: Sequence[str] | None = None,
        tests_run: Sequence[str] | None = None,
    ) -> FinishSessionResult:
        """Validate, save a structured DONE/NEXT/BROKEN handoff, and close the session."""
        session = self.get_session(session_id)
        handoff = validate_handoff(
            done=done,
            next_items=next_items,
            broken=broken,
            summary=summary,
            files_changed=files_changed,
            tests_run=tests_run,
        )

        result = persist_handoff(
            self._memory,
            session=session,
            handoff=handoff,
            wait_for_learning=self._wait_for_learning,
            wait_timeout=self._wait_timeout,
        )
        session.is_closed = True
        session.finished_at = result.finished_at
        return result
