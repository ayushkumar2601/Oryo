"""Live Geniffy integration tests for Memora Phase 1.

Skipped automatically when GENIFFY_API_KEY is not configured in the environment.
Never mocks Geniffy; executes real SDK persistence and cross-session retrieval.
"""

from __future__ import annotations

import os
import uuid

import pytest

from memora.config.settings import load_settings
from memora.core.models import ConfidenceLevel, FindingCategory
from memora.integrations.geniffy import GeniffyClientWrapper, GeniffyMemory
from memora.workflows.session import MemoraWorkflow

_HAS_GENIFFY_KEY = bool(os.environ.get("GENIFFY_API_KEY", "").strip())

pytestmark = pytest.mark.skipif(
    not _HAS_GENIFFY_KEY,
    reason="GENIFFY_API_KEY is not set; skipping live Geniffy integration tests.",
)


def test_live_phase1_cross_session_finding_and_handoff_roundtrip() -> None:
    settings = load_settings()
    marker = f"MEMORA_P1_INT_{uuid.uuid4().hex[:8].upper()}"
    task = f"[{marker}] Investigate synthetic PostgreSQL pool shutdown exhaustion."

    with GeniffyClientWrapper(settings) as wrapper_a:
        wf_a = MemoraWorkflow(GeniffyMemory(wrapper_a), wait_for_learning=True)
        sess_a = wf_a.start_session(
            task=task,
            agent_name="codex",
            project_id=settings.memora_project_id,
        )
        rec = wf_a.record_finding(
            session_id=sess_a.session_id,
            category=FindingCategory.FAILED_ATTEMPT,
            title=f"{marker} Larger pool still exhausted",
            content=(
                "Raising max_connections delayed exhaustion without closing leaked connections."
            ),
            evidence="Synthetic pool test hit PoolExhaustedError at 5/5.",
            files_affected=["demo/synthetic_pool_app/pool_service.py"],
            confidence=ConfidenceLevel.VERIFIED,
        )
        assert rec.source_id

        handoff = wf_a.finish_session(
            session_id=sess_a.session_id,
            done=[f"[{marker}] Recorded failed approach."],
            next=["Apply pool.close() in shutdown."],
            broken=["Connections still leak on restart."],
        )
        assert handoff.persisted is True

    with GeniffyClientWrapper(settings) as wrapper_b:
        wf_b = MemoraWorkflow(GeniffyMemory(wrapper_b), wait_for_learning=True)
        sess_b = wf_b.start_session(
            task=task,
            agent_name="claude-code",
            project_id=settings.memora_project_id,
        )
        found = wf_b.search_history(query=marker, session_id=sess_b.session_id)
        combined_text = "\n".join(item.content for item in found.findings)
        assert marker in combined_text or marker in sess_b.briefing_text
