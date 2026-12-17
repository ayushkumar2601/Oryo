"""Verified finding formatting and Geniffy persistence."""

from __future__ import annotations

from datetime import UTC, datetime

from memora.core.models import (
    ConfidenceLevel,
    FindingCategory,
    RecordFindingResult,
    SessionState,
)
from memora.integrations.geniffy.operations import GeniffyMemory


def format_finding_markdown(
    *,
    session: SessionState,
    category: FindingCategory,
    title: str,
    content: str,
    evidence: str,
    files_affected: list[str],
    confidence: ConfidenceLevel,
    timestamp: str,
) -> str:
    """Format an engineering finding as structured, searchable Markdown for Geniffy."""
    files_block = ", ".join(files_affected) if files_affected else "none"
    evidence_block = evidence if evidence else "none provided"
    lines = [
        f"[{category.value.upper()}] {title}",
        f"Project: {session.project_id}",
        f"Session ID: {session.session_id}",
        f"Agent: {session.agent_name}",
        f"Category: {category.value}",
        f"Confidence: {confidence.value}",
        f"Timestamp: {timestamp}",
        f"Files Affected: {files_block}",
        "",
        "Finding:",
        content,
        "",
        "Evidence:",
        evidence_block,
    ]
    return "\n".join(lines)


def persist_finding(
    memory: GeniffyMemory,
    *,
    session: SessionState,
    category: FindingCategory,
    title: str,
    content: str,
    evidence: str,
    files_affected: list[str],
    confidence: ConfidenceLevel,
    wait_for_learning: bool = False,
    wait_timeout: float = 60.0,
) -> RecordFindingResult:
    """Persist a validated finding into the shared Geniffy project space."""
    timestamp = datetime.now(UTC).isoformat()
    note = format_finding_markdown(
        session=session,
        category=category,
        title=title,
        content=content,
        evidence=evidence,
        files_affected=files_affected,
        confidence=confidence,
        timestamp=timestamp,
    )
    metadata = {
        "record_type": "finding",
        "category": category.value,
        "session_id": session.session_id,
        "agent_name": session.agent_name,
        "confidence": confidence.value,
    }
    res = memory.remember(
        note,
        metadata=metadata,
        title=f"[{category.value}] {title}",
        wait_for_learning=wait_for_learning,
        wait_timeout=wait_timeout,
    )
    return RecordFindingResult(
        session_id=session.session_id,
        category=category,
        title=title,
        source_id=res.source_id,
        status=res.status,
        facts_count=res.facts_count,
        labels=res.labels,
        recorded_at=timestamp,
    )
