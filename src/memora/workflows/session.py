"""High-level Phase 1 coding-agent workflow orchestration backed by Geniffy."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from memora.core.exceptions import SessionConflictError, WorkflowValidationError
from memora.core.models import (
    CategorizedMemoryItem,
    ConfidenceLevel,
    CorrectMemoryResult,
    FindingCategory,
    FinishSessionResult,
    RecordFindingResult,
    SearchHistoryResult,
    SessionState,
    StartSessionResult,
)
from memora.integrations.geniffy.operations import GeniffyMemory, SearchResult, assert_no_secrets
from memora.utils.logging import get_logger

from .context import build_categorized_context, extract_outstanding_handoffs
from .findings import persist_finding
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
    ) -> None:
        self._memory = memory
        self._wait_for_learning = wait_for_learning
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

        briefing = self._memory.briefing(clean_task, project=clean_project)
        attempts_search: SearchResult | None = self._memory.search(
            clean_task,
            limit=10,
            labels={"project": clean_project},
        )
        handoff_search: SearchResult | None = self._memory.search(
            "HANDOFF DONE NEXT BROKEN",
            limit=5,
            labels={"project": clean_project, "record_type": "handoff"},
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
        labels: dict[str, str] = {"project": session.project_id}
        if category is not None:
            try:
                parsed_category = FindingCategory(category)
            except ValueError as exc:
                allowed = ", ".join(c.value for c in FindingCategory)
                raise WorkflowValidationError(
                    f"Invalid category {category!r}. Allowed: {allowed}."
                ) from exc
            labels["category"] = parsed_category.value

        raw = self._memory.search(clean_query, limit=limit, labels=labels)
        failed_attempts: list[CategorizedMemoryItem] = []
        successful_fixes: list[CategorizedMemoryItem] = []
        findings: list[CategorizedMemoryItem] = []

        for mem in raw.memories:
            text_upper = mem.text.upper()
            title_upper = (mem.source_title or "").upper()
            if (
                "[FAILED_ATTEMPT]" in text_upper
                or "[FAILED_ATTEMPT]" in title_upper
                or "FAILED_ATTEMPT" in title_upper
                or "FAILED APPROACH" in text_upper
            ):
                cat = FindingCategory.FAILED_ATTEMPT.value
            elif (
                "[SUCCESSFUL_FIX]" in text_upper
                or "[SUCCESSFUL_FIX]" in title_upper
                or "SUCCESSFUL_FIX" in title_upper
            ):
                cat = FindingCategory.SUCCESSFUL_FIX.value
            else:
                cat = parsed_category.value if parsed_category else "general"

            item = CategorizedMemoryItem(
                id=f"memory:{mem.id}",
                title=mem.source_title or "",
                content=mem.text,
                category=cat,
                source_id=mem.source_id,
                said_at=mem.said_at,
                status=mem.status,
                provenance="geniffy:search.memories",
            )
            findings.append(item)
            if cat == FindingCategory.FAILED_ATTEMPT.value:
                failed_attempts.append(item)
            elif cat == FindingCategory.SUCCESSFUL_FIX.value:
                successful_fixes.append(item)

        for saved in raw.saved:
            source = saved.get("source") if isinstance(saved.get("source"), dict) else {}
            title = str(source.get("title") or "")
            text = str(saved.get("text") or "")
            upper = f"{title}\n{text}".upper()
            if "FAILED_ATTEMPT" in upper or "FAILED APPROACH" in upper:
                cat = FindingCategory.FAILED_ATTEMPT.value
            elif "SUCCESSFUL_FIX" in upper:
                cat = FindingCategory.SUCCESSFUL_FIX.value
            else:
                cat = parsed_category.value if parsed_category else "unverified"
            item = CategorizedMemoryItem(
                id=str(source.get("id") or f"saved:{len(findings)}"),
                title=title,
                content=text,
                category=cat,
                source_id=str(source.get("id")) if source.get("id") else None,
                status="saved",
                provenance="geniffy:search.saved",
            )
            findings.append(item)
            if cat == FindingCategory.FAILED_ATTEMPT.value:
                failed_attempts.append(item)
            elif cat == FindingCategory.SUCCESSFUL_FIX.value:
                successful_fixes.append(item)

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
            wait_for_learning=self._wait_for_learning,
        )
        session.recorded_finding_ids.append(result.source_id)
        return result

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
        assert_no_secrets(clean_reason)
        assert_no_secrets(corrected_content)

        # Preserve correction reason while staying within Geniffy's 2000-char limit.
        combined = f"{corrected_content.strip()} (Correction reason: {clean_reason})"
        if len(combined) > 2000:
            combined = corrected_content.strip()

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
        )
        session.is_closed = True
        session.finished_at = result.finished_at
        return result
