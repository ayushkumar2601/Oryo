"""Unit tests for Geniffy briefing and verified memory operations."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from geniffy import APIConnectionError, NotFoundError

from memora.config.settings import MemoraSettings
from memora.core.exceptions import (
    GeniffyConnectionError,
    GeniffyNotFoundError,
    GeniffyTimeoutError,
    GeniffyValidationError,
    SecretContentError,
)
from memora.integrations.geniffy.briefing import UNTRUSTED_MEMORY_NOTICE, build_task_cue
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import GeniffyMemory


def _make_memory(mock_sdk: MagicMock) -> GeniffyMemory:
    settings = MemoraSettings(
        _env_file=None,
        geniffy_api_key="gnf_live_test_key_000111222",
        geniffy_project_space="memora_studio1",
        memora_project_id="memora_studio1",
    )
    wrapper = GeniffyClientWrapper(settings, sdk_client=mock_sdk)
    return GeniffyMemory(wrapper)


def test_build_task_cue_validation_and_truncation() -> None:
    with pytest.raises(GeniffyValidationError):
        build_task_cue("   ")

    cue = build_task_cue("Fix connection pool leak")
    assert "Task: Fix connection pool leak" in cue
    assert "Failed approaches" in cue or "failed approaches" in cue

    long_cue = build_task_cue("x" * 5000)
    assert len(long_cue) <= 4000


def test_briefing_returns_structured_context_with_trust_notice() -> None:
    mock_sdk = MagicMock()
    mock_sdk.briefing_full.return_value = {
        "project": "memora_studio1",
        "briefing": "## Where things stand\nPool leak fixed in shutdown hook.",
        "now": [{"summary": "Pool fix verified"}],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [{"statement": "Tried increasing pool size; failed"}],
        "memories": [{"id": 10, "text": "Close pool in FastAPI lifespan."}],
        "cursor": 42,
    }
    mem = _make_memory(mock_sdk)

    result = mem.briefing("Fix PostgreSQL pool exhaustion")
    assert result.is_empty is False
    assert result.cursor == 42
    assert len(result.attempts) == 1
    assert result.trust_notice == UNTRUSTED_MEMORY_NOTICE
    mock_sdk.briefing_full.assert_called_once()


def test_briefing_validates_budget_and_propagates_network_errors() -> None:
    mock_sdk = MagicMock()
    mem = _make_memory(mock_sdk)

    with pytest.raises(GeniffyValidationError):
        mem.briefing("Valid task", budget_chars=100)

    mock_sdk.briefing_full.side_effect = APIConnectionError("network down")
    with pytest.raises(GeniffyConnectionError):
        mem.briefing("Valid task")


def test_remember_persists_with_project_label_and_optional_wait() -> None:
    mock_sdk = MagicMock()
    mock_sdk.memories.add.return_value = SimpleNamespace(
        id="source:abc123",
        status="reading",
        title="Pool fix",
        facts=None,
        external_id="ext-1",
        labels={"project": "memora_studio1", "kind": "fix"},
    )
    mock_sdk.sources.wait.return_value = SimpleNamespace(
        id="source:abc123",
        status="learned",
        title="Pool fix",
        facts=2,
        external_id="ext-1",
        labels={"project": "memora_studio1", "kind": "fix"},
        error=None,
        done=True,
    )
    mem = _make_memory(mock_sdk)

    res = mem.remember(
        "Closing asyncpg pool in lifespan fixed leak.",
        metadata={"kind": "fix"},
        title="Pool fix",
        external_id="ext-1",
        wait_for_learning=True,
    )
    assert res.source_id == "source:abc123"
    assert res.status == "learned"
    assert res.facts_count == 2
    mock_sdk.memories.add.assert_called_once()
    mock_sdk.sources.wait.assert_called_once_with("source:abc123", timeout=60.0)


def test_remember_rejects_empty_invalid_labels_and_secrets() -> None:
    mock_sdk = MagicMock()
    mem = _make_memory(mock_sdk)

    with pytest.raises(GeniffyValidationError):
        mem.remember("   ")

    with pytest.raises(SecretContentError):
        mem.remember("Do not commit gnf_live_abc123def4567890")

    with pytest.raises(GeniffyValidationError):
        mem.remember("Valid finding", metadata={"invalid key!": "value"})


def test_remember_raises_timeout_if_still_reading_after_wait() -> None:
    mock_sdk = MagicMock()
    mock_sdk.memories.add.return_value = SimpleNamespace(
        id="source:xyz",
        status="reading",
        title="Slow note",
        facts=None,
        external_id=None,
        labels={},
    )
    mock_sdk.sources.wait.return_value = SimpleNamespace(
        id="source:xyz",
        status="reading",
        title="Slow note",
        facts=None,
        external_id=None,
        labels={},
        error=None,
        done=False,
    )
    mem = _make_memory(mock_sdk)

    with pytest.raises(GeniffyTimeoutError):
        mem.remember("Some finding", wait_for_learning=True, wait_timeout=5.0)


def test_search_and_correct_operations() -> None:
    mock_sdk = MagicMock()
    mock_sdk.search_full.return_value = {
        "memories": [
            SimpleNamespace(
                id=42,
                text="Pool was left open on shutdown.",
                kind="detail",
                about=None,
                status="current",
                said_at="2026-12-16T00:00:00Z",
                learned_at="2026-12-16T00:00:05Z",
                quote=None,
                source=SimpleNamespace(id="source:1", title="Test note"),
            )
        ],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }
    mock_sdk.memories.correct.return_value = {"id": 42, "status": "corrected"}
    mem = _make_memory(mock_sdk)

    found = mem.search("Pool shutdown")
    assert len(found.memories) == 1
    assert found.memories[0].id == 42

    corr = mem.correct("memory:42", "Pool is now closed cleanly during shutdown.")
    assert corr.memory_id == 42
    mock_sdk.memories.correct.assert_called_once_with(
        42, "Pool is now closed cleanly during shutdown."
    )


def test_correct_validation_and_not_found_handling() -> None:
    mock_sdk = MagicMock()
    mem = _make_memory(mock_sdk)

    with pytest.raises(GeniffyValidationError):
        mem.correct("not-an-id", "Valid text")

    with pytest.raises(GeniffyValidationError):
        mem.correct(42, "   ")

    with pytest.raises(SecretContentError):
        mem.correct(42, "password=super_secret_value_123")

    mock_sdk.memories.correct.side_effect = NotFoundError("No such memory", status=404)
    with pytest.raises(GeniffyNotFoundError):
        mem.correct(999, "Corrected statement")
