"""Verified finding formatting and Geniffy persistence."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime

from memora.core.exceptions import WorkflowValidationError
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
    verification_command: str | None = None,
    exit_code: int | None = None,
    commit_sha: str | None = None,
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
    ]
    if verification_command:
        lines.append(f"Verification Command: {verification_command}")
    if exit_code is not None:
        lines.append(f"Exit Code: {exit_code}")
    if commit_sha:
        lines.append(f"Commit SHA: {commit_sha}")
    lines.extend([
        "",
        "Finding:",
        content,
        "",
        "Evidence:",
        evidence_block,
    ])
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
    verification_command: str | None = None,
    exit_code: int | None = None,
    commit_sha: str | None = None,
    wait_for_learning: bool = False,
    wait_timeout: float = 60.0,
) -> RecordFindingResult:
    """Persist a validated finding into the shared Geniffy project space."""
    clean_cmd = verification_command.strip() if verification_command else None
    clean_sha = commit_sha.strip() if commit_sha else None

    if category == FindingCategory.SUCCESSFUL_FIX and (
        clean_cmd is not None or exit_code is not None
    ):
        if not clean_cmd:
            raise WorkflowValidationError(
                "successful_fix requires a non-empty verification_command."
            )
        if type(exit_code) is not int or exit_code != 0:
            raise WorkflowValidationError(
                "Proof-gate rejected successful_fix: exit_code must be integer 0 (not bool)."
            )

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
        verification_command=clean_cmd,
        exit_code=exit_code,
        commit_sha=clean_sha,
    )
    metadata: dict[str, str] = {
        "record_type": "finding",
        "category": category.value,
        "session_id": session.session_id,
        "agent_name": session.agent_name,
        "confidence": confidence.value,
    }
    if clean_cmd and type(exit_code) is int and exit_code == 0:
        cmd_hash = hashlib.sha256(clean_cmd.encode("utf-8")).hexdigest()[:12]
        metadata["has_proof"] = "true"
        metadata["exit_code"] = "0"
        metadata["verify_cmd_hash"] = cmd_hash
        if clean_sha:
            metadata["commit_sha"] = clean_sha[:40]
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
        verification_command=clean_cmd,
        exit_code=exit_code,
        commit_sha=clean_sha,
    )
