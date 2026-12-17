"""Live Geniffy integration tests for Oryo (Phases 0-4).

Skipped automatically when GENIFFY_API_KEY is not configured in the environment.
Never mocks Geniffy; executes real SDK & Streamable HTTP MCP calls against memora_studio1.
Does not delete user/project memories; operates only on uniquely tagged test records.
"""

from __future__ import annotations

import os
import uuid

import pytest

from memora.config.settings import load_settings
from memora.core.exceptions import GeniffyAuthError, GeniffyNotFoundError
from memora.core.models import ConfidenceLevel, FindingCategory
from memora.integrations.geniffy import (
    GeniffyClientWrapper,
    GeniffyMCPClient,
    GeniffyMemory,
)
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
        wf_a = MemoraWorkflow(
            GeniffyMemory(wrapper_a), wait_for_learning=True, wait_timeout=120.0
        )
        sess_a = wf_a.start_session(
            task=task,
            agent_name="antigravity",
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
            next_items=["Apply pool.close() in shutdown."],
            broken=["Connections still leak on restart."],
        )
        assert handoff.persisted is True

    with GeniffyClientWrapper(settings) as wrapper_b:
        wf_b = MemoraWorkflow(
            GeniffyMemory(wrapper_b), wait_for_learning=True, wait_timeout=120.0
        )
        sess_b = wf_b.start_session(
            task=task,
            agent_name="kiro",
            project_id=settings.memora_project_id,
        )
        found = wf_b.search_history(query=marker, session_id=sess_b.session_id)
        combined_text = "\n".join(
            [sess_b.briefing_text, *(item.content for item in found.findings)]
        )
        assert marker in combined_text


def test_live_geniffy_auth_skills_review_mcp_correction_and_error_handling() -> None:
    settings = load_settings()

    # 1. Valid auth, space verification & Skills Review inspection
    with GeniffyClientWrapper(settings) as wrapper:
        auth = wrapper.verify_auth()
        assert auth.authenticated is True
        assert auth.space == settings.geniffy_project_space
        assert auth.limited is True

        review = wrapper.get_skills_review_status()
        assert review.project == settings.memora_project_id

        # 2. Streamable HTTP MCP endpoint live handshake, tools/list, briefing, search
        with GeniffyMCPClient(settings) as mcp:
            init_info = mcp.initialize()
            assert "serverInfo" in init_info
            tools = mcp.list_tools()
            tool_names = {t.get("name") for t in tools}
            assert {"briefing", "search", "remember", "correct"}.issubset(tool_names)

            brief = mcp.call_tool("briefing", {"cue": "connection pool shutdown"})
            assert brief.is_error is False

        # 3. Missing memory ID correction returns safe GeniffyNotFoundError
        memory = GeniffyMemory(wrapper)
        with pytest.raises(GeniffyNotFoundError):
            memory.correct(999_999_999, "Nonexistent memory test correction.")

        # 4. Write uniquely marked test memory, wait, search, and test correction if atomic memory
        marker = f"ORYO_LIVE_AUDIT_{uuid.uuid4().hex[:8].upper()}"
        written = memory.remember(
            f"{marker}: Verified shutdown close prevents synthetic pool exhaustion.",
            metadata={"type": "live_audit", "marker": marker},
            title=f"Live Audit {marker}",
            wait_for_learning=True,
            wait_timeout=120.0,
        )
        assert written.source_id
        search_res = memory.search(marker, limit=10)
        assert any(marker in m.text for m in search_res.memories) or any(
            marker in str(s.get("text", "")) for s in search_res.saved
        )
        if search_res.memories:
            corr = memory.correct(
                search_res.memories[0].id,
                f"{marker}: Corrected synthetic audit entry after verification.",
            )
            assert corr.memory_id == search_res.memories[0].id

    # 5. Invalid credentials fail safely with GeniffyAuthError without leaking fake key
    bad_key = "gnf_live_invalid_audit_key_000000000"
    bad_settings = load_settings(
        overrides={
            "geniffy_api_key": bad_key,
            "geniffy_project_space": settings.geniffy_project_space,
            "memora_project_id": settings.memora_project_id,
        }
    )
    with GeniffyClientWrapper(bad_settings) as bad_wrapper:
        with pytest.raises(GeniffyAuthError) as exc_info:
            bad_wrapper.verify_auth()
        assert bad_key not in str(exc_info.value)
