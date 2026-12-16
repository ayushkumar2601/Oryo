"""Input and boundary validators for Memora Phase 1 workflows."""

from __future__ import annotations

import re
from collections.abc import Sequence

from memora.core.exceptions import WorkflowValidationError
from memora.core.models import ConfidenceLevel, FindingCategory, HandoffPayload
from memora.integrations.geniffy.operations import assert_no_secrets

_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{6,128}$")
_AGENT_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{2,64}$")
_TRIVIAL_PLACEHOLDERS = {"todo", "tbd", "n/a", "na", "none", "test", "..."}


def validate_task(task: str) -> str:
    """Validate a non-empty, secret-free task description."""
    cleaned = task.strip()
    if len(cleaned) < 3:
        raise WorkflowValidationError(
            "Task description must be at least 3 non-whitespace characters."
        )
    if len(cleaned) > 4000:
        raise WorkflowValidationError("Task description must not exceed 4000 characters.")
    assert_no_secrets(cleaned)
    return cleaned


def validate_agent_name(agent_name: str) -> str:
    """Validate an agent identifier (e.g., 'codex', 'claude-code')."""
    cleaned = agent_name.strip()
    if not _AGENT_NAME_RE.match(cleaned):
        raise WorkflowValidationError(
            "agent_name must be 2-64 characters ([A-Za-z0-9._-])."
        )
    return cleaned


def validate_session_id(session_id: str) -> str:
    """Validate session identifier format."""
    cleaned = session_id.strip()
    if not _SESSION_ID_RE.match(cleaned):
        raise WorkflowValidationError(
            "session_id must be 6-128 characters ([A-Za-z0-9._:-])."
        )
    return cleaned


def validate_project_id(requested_project_id: str, trusted_project_id: str) -> str:
    """Enforce project isolation against the server's trusted project configuration."""
    cleaned = requested_project_id.strip()
    if not cleaned:
        raise WorkflowValidationError("project_id cannot be empty.")
    if cleaned != trusted_project_id:
        raise WorkflowValidationError(
            f"project_id {cleaned!r} does not match configured trusted project "
            f"{trusted_project_id!r}."
        )
    return cleaned


def validate_query(query: str) -> str:
    """Validate a search query."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        raise WorkflowValidationError("Search query must be at least 2 characters.")
    if len(cleaned) > 2000:
        raise WorkflowValidationError("Search query must not exceed 2000 characters.")
    assert_no_secrets(cleaned)
    return cleaned


def _clean_string_list(items: Sequence[str] | None, *, field_name: str) -> list[str]:
    if items is None:
        raise WorkflowValidationError(f"{field_name} must be provided (use [] if empty).")
    cleaned: list[str] = []
    for item in items:
        entry = str(item).strip()
        if not entry:
            continue
        if "\x00" in entry:
            raise WorkflowValidationError(f"{field_name} contains invalid null byte.")
        assert_no_secrets(entry)
        cleaned.append(entry)
    return cleaned


def validate_finding(
    *,
    category: FindingCategory | str,
    title: str,
    content: str,
    evidence: str,
    files_affected: Sequence[str] | None,
    confidence: ConfidenceLevel | str,
) -> tuple[FindingCategory, str, str, str, list[str], ConfidenceLevel]:
    """Validate finding payload, enforcing evidence for failed attempts and fixes."""
    try:
        parsed_category = FindingCategory(category)
    except ValueError as exc:
        allowed = ", ".join(c.value for c in FindingCategory)
        raise WorkflowValidationError(
            f"Invalid category {category!r}. Allowed: {allowed}."
        ) from exc

    try:
        parsed_confidence = ConfidenceLevel(confidence)
    except ValueError as exc:
        allowed = ", ".join(c.value for c in ConfidenceLevel)
        raise WorkflowValidationError(
            f"Invalid confidence {confidence!r}. Allowed: {allowed}."
        ) from exc

    clean_title = title.strip()
    if len(clean_title) < 4 or len(clean_title) > 240:
        raise WorkflowValidationError("Finding title must be between 4 and 240 characters.")
    assert_no_secrets(clean_title)

    clean_content = content.strip()
    if len(clean_content) < 10 or clean_content.lower() in _TRIVIAL_PLACEHOLDERS:
        raise WorkflowValidationError(
            "Finding content must be meaningful and at least 10 characters."
        )
    assert_no_secrets(clean_content)

    clean_evidence = evidence.strip()
    assert_no_secrets(clean_evidence)
    if parsed_category == FindingCategory.FAILED_ATTEMPT and len(clean_evidence) < 5:
        raise WorkflowValidationError(
            "Failed attempts must include evidence explaining why the approach failed."
        )
    if parsed_category == FindingCategory.SUCCESSFUL_FIX and len(clean_evidence) < 5:
        raise WorkflowValidationError(
            "Successful fixes must include verification evidence (e.g., passing test output)."
        )

    clean_files = _clean_string_list(
        list(files_affected) if files_affected is not None else [],
        field_name="files_affected",
    )

    return (
        parsed_category,
        clean_title,
        clean_content,
        clean_evidence,
        clean_files,
        parsed_confidence,
    )


def validate_handoff(
    *,
    done: Sequence[str] | None,
    next_items: Sequence[str] | None,
    broken: Sequence[str] | None,
    summary: str | None = None,
    files_changed: Sequence[str] | None = None,
    tests_run: Sequence[str] | None = None,
) -> HandoffPayload:
    """Validate DONE, NEXT, and BROKEN handoff sections."""
    clean_done = _clean_string_list(done, field_name="done")
    clean_next = _clean_string_list(next_items, field_name="next")
    clean_broken = _clean_string_list(broken, field_name="broken")
    clean_files = _clean_string_list(
        list(files_changed) if files_changed is not None else [],
        field_name="files_changed",
    )
    clean_tests = _clean_string_list(
        list(tests_run) if tests_run is not None else [],
        field_name="tests_run",
    )

    clean_summary: str | None = None
    if summary is not None and summary.strip():
        clean_summary = summary.strip()
        assert_no_secrets(clean_summary)

    if not any([clean_done, clean_next, clean_broken, clean_summary]):
        raise WorkflowValidationError(
            "Handoff cannot be completely blank; provide items in done, next, broken, or summary."
        )

    return HandoffPayload(
        done=clean_done,
        next=clean_next,
        broken=clean_broken,
        summary=clean_summary,
        files_changed=clean_files,
        tests_run=clean_tests,
    )
