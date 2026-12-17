"""Structured DONE / NEXT / BROKEN handoff formatting and Geniffy persistence."""

from __future__ import annotations

from datetime import UTC, datetime

from memora.core.models import FinishSessionResult, HandoffPayload, SessionState
from memora.integrations.geniffy.operations import GeniffyMemory


def _format_bullets(items: list[str]) -> list[str]:
    if not items:
        return ["- (empty)"]
    return [f"- {item}" for item in items]


def format_handoff_markdown(
    *,
    session: SessionState,
    handoff: HandoffPayload,
    finished_at: str,
) -> str:
    """Render a deterministic handoff with explicit DONE, NEXT, and BROKEN sections."""
    lines: list[str] = [
        f"[HANDOFF] Session {session.session_id} ({session.agent_name})",
        f"Project: {session.project_id}",
        f"Task: {session.task}",
        f"Agent: {session.agent_name}",
        f"Started At: {session.started_at}",
        f"Finished At: {finished_at}",
    ]
    if handoff.summary:
        lines.extend(["", "Summary:", handoff.summary])
    if handoff.files_changed:
        lines.extend(["", f"Files Changed: {', '.join(handoff.files_changed)}"])
    if handoff.tests_run:
        lines.extend(["", f"Tests Run: {', '.join(handoff.tests_run)}"])
    if session.recorded_finding_ids:
        lines.extend(
            ["", f"Recorded Findings: {', '.join(session.recorded_finding_ids)}"]
        )

    lines.extend(["", "## DONE", *_format_bullets(handoff.done)])
    lines.extend(["", "## NEXT", *_format_bullets(handoff.next)])
    lines.extend(["", "## BROKEN", *_format_bullets(handoff.broken)])
    return "\n".join(lines)


def persist_handoff(
    memory: GeniffyMemory,
    *,
    session: SessionState,
    handoff: HandoffPayload,
    wait_for_learning: bool = False,
    wait_timeout: float = 60.0,
) -> FinishSessionResult:
    """Save a structured DONE/NEXT/BROKEN handoff to Geniffy."""
    finished_at = datetime.now(UTC).isoformat()
    markdown = format_handoff_markdown(
        session=session,
        handoff=handoff,
        finished_at=finished_at,
    )
    metadata = {
        "record_type": "handoff",
        "session_id": session.session_id,
        "agent_name": session.agent_name,
    }
    res = memory.remember(
        markdown,
        metadata=metadata,
        title=f"Handoff {session.session_id} ({session.agent_name})",
        external_id=f"handoff-{session.session_id}",
        wait_for_learning=wait_for_learning,
        wait_timeout=wait_timeout,
    )
    return FinishSessionResult(
        session_id=session.session_id,
        agent_name=session.agent_name,
        project_id=session.project_id,
        handoff_markdown=markdown,
        source_id=res.source_id,
        status=res.status,
        facts_count=res.facts_count,
        persisted=True,
        finished_at=finished_at,
    )
