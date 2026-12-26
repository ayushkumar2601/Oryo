"""Tests for `memora_forget` (Geniffy operations + workflow + FastAPI endpoint)."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from memora.core.exceptions import GeniffyValidationError, WorkflowValidationError
from memora.integrations.geniffy.operations import GeniffyMemory
from memora.workflows.session import MemoraWorkflow


def _build_mock_memory() -> tuple[GeniffyMemory, MagicMock]:
    wrapper = MagicMock()
    wrapper.settings.geniffy_project_space = "memora_studio1"
    wrapper.settings.memora_project_id = "memora_studio1"
    wrapper.client.memories.delete.return_value = {"deleted": True}
    wrapper.client.sources.delete.return_value = {"deleted": True}
    return GeniffyMemory(wrapper), wrapper


def test_delete_memory_accepts_int_and_prefixed_id() -> None:
    mem, wrapper = _build_mock_memory()
    r1 = mem.delete_memory(42)
    r2 = mem.delete_memory("memory:99")
    assert r1.target_type == "memory" and r1.target_id == "42"
    assert r2.target_type == "memory" and r2.target_id == "99"
    wrapper.client.memories.delete.assert_any_call(42)
    wrapper.client.memories.delete.assert_any_call(99)


def test_delete_memory_rejects_invalid_ids() -> None:
    mem, _ = _build_mock_memory()
    for bad in (True, -1, 0, "abc", ""):
        with pytest.raises(GeniffyValidationError):
            mem.delete_memory(bad)  # type: ignore[arg-type]


def test_delete_source_and_workflow_reason_validation() -> None:
    mem, wrapper = _build_mock_memory()
    wf = MemoraWorkflow(mem)

    res = wf.forget_memory(
        target_type="source",
        target_id="src-abc-123",
        reason="Superseded obsolete note",
    )
    assert res.status == "deleted"
    wrapper.client.sources.delete.assert_called_once_with("src-abc-123")

    with pytest.raises(WorkflowValidationError):
        wf.forget_memory(target_type="memory", target_id="1", reason="no")
