"""Unit tests for Phase 1 MemoraWorkflow (with mocked Geniffy SDK)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from geniffy import APIConnectionError, AuthenticationError

from memora.config.settings import MemoraSettings
from memora.core.exceptions import (
    GeniffyAuthError,
    GeniffyConnectionError,
    GeniffyTimeoutError,
    SecretContentError,
    SessionConflictError,
    WorkflowValidationError,
)
from memora.core.models import ConfidenceLevel, FindingCategory
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import GeniffyMemory
from memora.workflows.session import MemoraWorkflow


def _build_workflow(mock_sdk: MagicMock | None = None) -> tuple[MemoraWorkflow, MagicMock]:
    sdk = mock_sdk or MagicMock()
    sdk.briefing_full.return_value = {
        "project": "memora_studio1",
        "briefing": "## Where things stand\nPool leak active.",
        "now": [{"summary": "Investigating shutdown leak"}],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [{"id": 7, "line": "Tried increasing max_connections; still exhausted"}],
        "memories": [
            {"id": 11, "text": "[ARCHITECTURE_DECISION] Close asyncpg pool in lifespan."}
        ],
        "cursor": 101,
    }
    sdk.search_full.return_value = {
        "memories": [],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }
    sdk.memories.add.return_value = SimpleNamespace(
        id="source:src_001",
        status="reading",
        title="Test",
        facts=None,
        external_id=None,
        labels={"project": "memora_studio1"},
    )
    sdk.memories.correct.return_value = {"id": 11, "status": "corrected"}

    settings = MemoraSettings(
        _env_file=None,
        geniffy_api_key="gnf_live_test_key_000111222",
        geniffy_project_space="memora_studio1",
        memora_project_id="memora_studio1",
    )
    wrapper = GeniffyClientWrapper(settings, sdk_client=sdk)
    return MemoraWorkflow(GeniffyMemory(wrapper)), sdk


def test_start_session_retrieves_briefing_and_categorizes_context() -> None:
    wf, sdk = _build_workflow()
    result = wf.start_session(
        task="Fix connection pool exhaustion on shutdown",
        agent_name="codex",
        project_id="memora_studio1",
        developer_id="ayush",
    )

    assert result.session_id.startswith("sess-codex-")
    assert result.project_id == "memora_studio1"
    assert result.is_empty is False
    assert len(result.context.failed_attempts) == 1
    assert len(result.context.architecture_decisions) == 1
    assert len(result.context.outstanding_work) == 1
    sdk.briefing_full.assert_called_once()


def test_start_session_rejects_mismatched_project_and_invalid_task() -> None:
    wf, _ = _build_workflow()
    with pytest.raises(WorkflowValidationError, match="does not match"):
        wf.start_session(
            task="Investigate bug",
            agent_name="codex",
            project_id="other_team_space",
        )

    with pytest.raises(WorkflowValidationError):
        wf.start_session(task="ab", agent_name="codex", project_id="memora_studio1")


def test_search_history_highlights_failed_and_successful_items() -> None:
    wf, sdk = _build_workflow()
    session = wf.start_session(
        task="Debug pool exhaustion",
        agent_name="claude-code",
        project_id="memora_studio1",
    )
    sdk.search_full.return_value = {
        "memories": [
            SimpleNamespace(
                id=21,
                text="[FAILED_ATTEMPT] Raising max_connections failed after 5 restarts.",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-16T10:00:00Z",
                learned_at="2026-12-16T10:00:05Z",
                quote=None,
                source=SimpleNamespace(id="source:s21", title="[failed_attempt] Pool size"),
            ),
            SimpleNamespace(
                id=22,
                text="[SUCCESSFUL_FIX] Closing pool in shutdown fixed the leak.",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-16T10:05:00Z",
                learned_at="2026-12-16T10:05:05Z",
                quote=None,
                source=SimpleNamespace(id="source:s22", title="[successful_fix] Shutdown close"),
            ),
        ],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }

    res = wf.search_history(query="pool shutdown", session_id=session.session_id)
    assert res.total_matches == 2
    assert len(res.failed_attempts) == 1
    assert len(res.successful_fixes) == 1


def test_search_history_rejects_unknown_session_or_invalid_category() -> None:
    wf, _ = _build_workflow()
    with pytest.raises(SessionConflictError):
        wf.search_history(query="pool", session_id="sess-missing-12345")

    session = wf.start_session(
        task="Debug pool", agent_name="codex", project_id="memora_studio1"
    )
    with pytest.raises(WorkflowValidationError):
        wf.search_history(
            query="pool", session_id=session.session_id, category="nonexistent"
        )


def test_record_finding_validates_failed_attempt_and_successful_fix() -> None:
    wf, sdk = _build_workflow()
    session = wf.start_session(
        task="Fix pool shutdown", agent_name="codex", project_id="memora_studio1"
    )

    with pytest.raises(WorkflowValidationError, match="Failed attempts must include evidence"):
        wf.record_finding(
            session_id=session.session_id,
            category=FindingCategory.FAILED_ATTEMPT,
            title="Idle timeout tuning",
            content="Reduced idle_timeout_seconds from 30 to 5.",
            evidence="",
            files_affected=["pool_service.py"],
        )

    with pytest.raises(WorkflowValidationError, match="Successful fixes must include"):
        wf.record_finding(
            session_id=session.session_id,
            category=FindingCategory.SUCCESSFUL_FIX,
            title="Shutdown hook fix",
            content="Added pool.close() inside shutdown lifecycle.",
            evidence="",
            files_affected=["pool_service.py"],
        )

    with pytest.raises(WorkflowValidationError, match="meaningful"):
        wf.record_finding(
            session_id=session.session_id,
            category=FindingCategory.LEARNING,
            title="Short",
            content="todo",
            evidence="none",
            files_affected=[],
        )

    with pytest.raises(SecretContentError):
        wf.record_finding(
            session_id=session.session_id,
            category=FindingCategory.LEARNING,
            title="Secret leak test",
            content="Attempted using token gnf_live_secret_1234567890 in config.",
            evidence="reproduced",
            files_affected=[],
        )

    ok_fail = wf.record_finding(
        session_id=session.session_id,
        category=FindingCategory.FAILED_ATTEMPT,
        title="Increasing max_connections failed",
        content="Increasing max_connections to 5 only delayed PoolExhaustedError.",
        evidence="test_dead_end_larger_pool_still_exhausts_on_restarts failed at 5/5.",
        files_affected=["demo/synthetic_pool_app/pool_service.py"],
        confidence=ConfidenceLevel.VERIFIED,
    )
    assert ok_fail.source_id == "source:src_001"
    assert ok_fail.labels["category"] == "failed_attempt"

    ok_fix = wf.record_finding(
        session_id=session.session_id,
        category=FindingCategory.SUCCESSFUL_FIX,
        title="Close pool in shutdown()",
        content="Closing pool in SyntheticAppLifecycle.shutdown() prevents exhaustion.",
        evidence="3 passed in test_pool_lifecycle.py",
        files_affected=["demo/synthetic_pool_app/pool_service.py"],
        confidence=ConfidenceLevel.VERIFIED,
    )
    assert ok_fix.category == FindingCategory.SUCCESSFUL_FIX
    assert sdk.memories.add.call_count == 2


def test_correct_memory_requires_reason_and_delegates_to_geniffy() -> None:
    wf, sdk = _build_workflow()
    with pytest.raises(WorkflowValidationError, match="reason"):
        wf.correct_memory(memory_id="memory:11", corrected_content="New fact", reason="x")

    res = wf.correct_memory(
        memory_id="memory:11",
        corrected_content="Pool closes cleanly in lifespan shutdown.",
        reason="Fix merged and verified.",
    )
    assert res.memory_id == 11
    assert "Fix merged and verified." in res.corrected_content
    sdk.memories.correct.assert_called_once()


def test_finish_session_persists_done_next_broken_and_closes_session() -> None:
    wf, sdk = _build_workflow()
    session = wf.start_session(
        task="Fix pool shutdown", agent_name="codex", project_id="memora_studio1"
    )

    with pytest.raises(WorkflowValidationError, match="cannot be completely blank"):
        wf.finish_session(
            session_id=session.session_id,
            done=[],
            next_items=[],
            broken=[],
        )

    res = wf.finish_session(
        session_id=session.session_id,
        done=["Closed pool in shutdown()."],
        next_items=["Verify in fresh Claude Code session."],
        broken=[],
        files_changed=["demo/synthetic_pool_app/pool_service.py"],
        tests_run=["pytest demo/synthetic_pool_app/test_pool_lifecycle.py -> 3 passed"],
    )
    assert res.persisted is True
    assert "## DONE" in res.handoff_markdown
    assert "## NEXT" in res.handoff_markdown
    assert "## BROKEN\n- (empty)" in res.handoff_markdown
    sdk.memories.add.assert_called_once()

    # Duplicate finish on closed session must raise SessionConflictError
    with pytest.raises(SessionConflictError, match="already finished"):
        wf.finish_session(
            session_id=session.session_id,
            done=["Duplicate finish"],
            next_items=[],
            broken=[],
        )


def test_geniffy_auth_timeout_and_persistence_errors_propagate_cleanly() -> None:
    wf, sdk = _build_workflow()
    sdk.briefing_full.side_effect = AuthenticationError(
        "Invalid Bearer gnf_live_test_key_000111222", status=401
    )
    with pytest.raises(GeniffyAuthError) as auth_err:
        wf.start_session(
            task="Investigate auth failure",
            agent_name="codex",
            project_id="memora_studio1",
        )
    assert "000111222" not in str(auth_err.value)

    wf2, sdk2 = _build_workflow()
    session = wf2.start_session(
        task="Investigate timeout", agent_name="codex", project_id="memora_studio1"
    )
    sdk2.memories.add.side_effect = APIConnectionError("Request timed out after 60s")
    with pytest.raises(GeniffyTimeoutError):
        wf2.finish_session(
            session_id=session.session_id,
            done=["Attempted handoff"],
            next_items=[],
            broken=[],
        )

    sdk2.memories.add.side_effect = APIConnectionError("Connection refused")
    with pytest.raises(GeniffyConnectionError):
        wf2.record_finding(
            session_id=session.session_id,
            category=FindingCategory.LEARNING,
            title="Network failure test",
            content="Simulated persistence network error.",
            evidence="unit test",
            files_affected=[],
        )


def test_search_history_preserves_saved_passages_and_all_categories() -> None:
    """Regression for P1-AUD-01 and P1-AUD-02: no label filter suppresses saved/lessons."""
    wf, sdk = _build_workflow()
    session = wf.start_session(
        task="Inspect newly saved pool findings",
        agent_name="claude-code",
        project_id="memora_studio1",
    )

    # Confirm start_session did not pass labels= to search_full so Geniffy returns saved/lessons.
    for call in sdk.search_full.call_args_list:
        assert call.kwargs.get("labels") is None

    sdk.search_full.reset_mock()
    sdk.search_full.return_value = {
        "memories": [
            SimpleNamespace(
                id=31,
                text="[ARCHITECTURE_DECISION] Centralize memory calls in services/memory.py.",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-17T00:00:00Z",
                learned_at="2026-12-17T00:00:02Z",
                quote=None,
                source=SimpleNamespace(id="source:s31", title="Architecture"),
            )
        ],
        "saved": [
            {
                "text": "[FAILED_ATTEMPT] Increasing pool timeout failed to stop leak.",
                "source": {
                    "id": "source:s32",
                    "title": "[failed_attempt] Timeout tuning",
                    "labels": {"project": "memora_studio1", "category": "failed_attempt"},
                },
            },
            {
                "text": "Unrelated project note should be filtered client-side.",
                "source": {
                    "id": "source:s33",
                    "title": "Other",
                    "labels": {"project": "other_project"},
                },
            },
        ],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }

    res = wf.search_history(query="pool", session_id=session.session_id)
    assert sdk.search_full.call_args.kwargs.get("labels") is None
    assert res.total_matches == 2
    assert len(res.failed_attempts) == 1
    assert any(item.category == "architecture_decision" for item in res.findings)

    filtered = wf.search_history(
        query="pool",
        session_id=session.session_id,
        category=FindingCategory.ARCHITECTURE_DECISION,
    )
    assert filtered.total_matches == 1
    assert filtered.findings[0].category == "architecture_decision"


def test_correct_memory_preserves_bounded_reason_near_limit() -> None:
    """Regression for P1-AUD-03: reason is truncated cleanly instead of silently dropped."""
    wf, sdk = _build_workflow()
    long_content = "x" * 1950
    res = wf.correct_memory(
        memory_id="memory:11",
        corrected_content=long_content,
        reason="Updated after verifying pool lifecycle behavior in tests",
    )
    assert len(res.corrected_content) <= 2000
    assert "(Reason:" in res.corrected_content
    sdk.memories.correct.assert_called_once()
