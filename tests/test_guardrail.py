"""Tests for PR/diff dead-end guardrail (`oryo check` / `memora_check_diff`)."""

from __future__ import annotations

import pytest

from memora.core.exceptions import WorkflowValidationError
from memora.integrations.geniffy.operations import MemoryItem
from memora.workflows.guardrail import (
    MAX_DIFF_BYTES,
    check_diff_against_memory,
    format_diff_report_markdown,
    parse_unified_diff,
)


def _sample_memories() -> list[MemoryItem]:
    return [
        MemoryItem(
            id=101,
            text=(
                "[FAILED_ATTEMPT] Naive float multiplication for paise\n"
                "Files Affected: worker.py\n"
                "Finding: parse_inr_to_paise using float multiply truncates 19.99 to 1998."
            ),
        ),
        MemoryItem(
            id=102,
            text=(
                "STALE: disable_sqlite_wal_mode causes concurrent overdraft race "
                "under refund_processor threads."
            ),
        ),
    ]


def test_parse_unified_diff_extracts_added_lines_only() -> None:
    diff = """diff --git a/worker.py b/worker.py
--- a/worker.py
+++ b/worker.py
@@ -1,3 +1,3 @@
-return int(Decimal(amount) * 100)
+return int(float(amount) * 100)
"""
    parsed = parse_unified_diff(diff)
    assert parsed.files == ["worker.py"]
    assert parsed.added_lines == ["return int(float(amount) * 100)"]


def test_parse_unified_diff_rejects_oversized_patch() -> None:
    huge = "+" + ("x" * (MAX_DIFF_BYTES + 10))
    with pytest.raises(WorkflowValidationError):
        parse_unified_diff(huge)


def test_check_diff_blocks_reintroduced_failed_attempt() -> None:
    diff = """diff --git a/worker.py b/worker.py
--- a/worker.py
+++ b/worker.py
@@ -10,1 +10,2 @@
+def parse_inr_to_paise(val):
+    return int(float(val) * 100)  # truncates
"""
    res = check_diff_against_memory(diff, _sample_memories())
    assert res.status == "blocked"
    assert len(res.warnings) == 1
    assert res.warnings[0].memory_id == "101"
    assert res.warnings[0].severity == "blocked"
    md = format_diff_report_markdown(res)
    assert "BLOCKED" in md
    assert "worker.py" in md


def test_check_diff_warns_on_stale_pattern_without_file_match() -> None:
    diff = """diff --git a/other.py b/other.py
--- a/other.py
+++ b/other.py
@@ -1,1 +1,1 @@
+disable_sqlite_wal_mode()  # refund_processor
"""
    res = check_diff_against_memory(diff, _sample_memories())
    assert res.status == "warn"
    assert res.warnings[0].kind == "stale"
    assert res.warnings[0].memory_id == "102"


def test_check_diff_clean_for_unrelated_or_empty_diff() -> None:
    assert check_diff_against_memory("", _sample_memories()).status == "clean"
    unrelated = """diff --git a/docs.md b/docs.md
--- a/docs.md
+++ b/docs.md
@@ -1,1 +1,1 @@
+Updated readme typo.
"""
    res = check_diff_against_memory(unrelated, _sample_memories())
    assert res.status == "clean"
    assert res.warnings == []
