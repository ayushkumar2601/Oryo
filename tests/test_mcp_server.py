"""Unit tests for the Memora Phase 1 MCP server and tool validation."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from memora.config.settings import MemoraSettings
from memora.integrations.geniffy.client import GeniffyClientWrapper
from memora.integrations.geniffy.operations import GeniffyMemory
from memora.mcp.server import create_memora_server
from memora.workflows.session import MemoraWorkflow


def _make_server() -> tuple[object, MagicMock]:
    sdk = MagicMock()
    sdk.briefing_full.return_value = {
        "project": "memora_studio1",
        "briefing": "Prior pool investigation context.",
        "now": [],
        "due": [],
        "lessons": [],
        "episodes": [],
        "attempts": [{"id": 1, "line": "Idle timeout change failed."}],
        "memories": [],
        "cursor": 1,
    }
    sdk.search_full.return_value = {
        "memories": [],
        "saved": [],
        "lessons": [],
        "episodes": [],
        "intentions": [],
    }
    sdk.memories.add.return_value = SimpleNamespace(
        id="source:mcp_001",
        status="reading",
        title="MCP Note",
        facts=None,
        external_id=None,
        labels={"project": "memora_studio1"},
    )
    sdk.memories.correct.return_value = {"id": 5, "status": "corrected"}

    settings = MemoraSettings(
        _env_file=None,
        geniffy_api_key="gnf_live_mcp_secret_999888777",
        geniffy_project_space="memora_studio1",
        memora_project_id="memora_studio1",
    )
    wf = MemoraWorkflow(GeniffyMemory(GeniffyClientWrapper(settings, sdk_client=sdk)))
    return create_memora_server(workflow=wf), sdk


@pytest.mark.asyncio
async def test_mcp_server_registers_all_five_phase1_tools() -> None:
    server, _ = _make_server()
    tools = await server.list_tools()
    names = {t.name for t in tools}
    assert names == {
        "memora_start_session",
        "memora_search_history",
        "memora_record_finding",
        "memora_correct_memory",
        "memora_finish_session",
        "memora_forget",
        "memora_check_diff",
        "memora_local_brief",
    }


@pytest.mark.asyncio
async def test_mcp_server_full_agent_workflow_via_call_tool() -> None:
    server, _ = _make_server()

    start_res = await server.call_tool(
        "memora_start_session",
        {
            "task": "Fix synthetic connection pool leak",
            "agent_name": "codex",
            "project_id": "memora_studio1",
        },
    )
    assert start_res.is_error is False
    start_payload = json.loads(start_res.content[0].text)
    session_id = start_payload["session_id"]
    assert len(start_payload["context"]["failed_attempts"]) == 1

    search_res = await server.call_tool(
        "memora_search_history",
        {"query": "connection pool", "session_id": session_id},
    )
    assert search_res.is_error is False

    rec_res = await server.call_tool(
        "memora_record_finding",
        {
            "session_id": session_id,
            "category": "successful_fix",
            "title": "Close pool on shutdown",
            "content": "Calling pool.close() during app shutdown prevents exhaustion.",
            "evidence": "pytest test_pool_lifecycle.py passed (3/3)",
            "files_affected": ["demo/synthetic_pool_app/pool_service.py"],
            "confidence": "verified",
        },
    )
    assert rec_res.is_error is False
    rec_payload = json.loads(rec_res.content[0].text)
    assert rec_payload["source_id"] == "source:mcp_001"

    corr_res = await server.call_tool(
        "memora_correct_memory",
        {
            "memory_id": "memory:5",
            "corrected_content": "Pool closes cleanly on shutdown.",
            "reason": "Fix verified by tests",
        },
    )
    assert corr_res.is_error is False

    fin_res = await server.call_tool(
        "memora_finish_session",
        {
            "session_id": session_id,
            "done": ["Fixed shutdown pool leak."],
            "next": ["Run independent verification in Claude Code."],
            "broken": [],
        },
    )
    assert fin_res.is_error is False
    fin_payload = json.loads(fin_res.content[0].text)
    assert fin_payload["persisted"] is True
    assert "## BROKEN\n- (empty)" in fin_payload["handoff_markdown"]


@pytest.mark.asyncio
async def test_mcp_server_rejects_invalid_inputs_and_secrets_without_leaking() -> None:
    server, _ = _make_server()

    with pytest.raises(ToolError):
        await server.call_tool(
            "memora_start_session",
            {
                "task": "Fix bug",
                "agent_name": "codex",
                "project_id": "unauthorized_space",
            },
        )

    start_res = await server.call_tool(
        "memora_start_session",
        {
            "task": "Fix synthetic bug",
            "agent_name": "codex",
            "project_id": "memora_studio1",
        },
    )
    session_id = json.loads(start_res.content[0].text)["session_id"]

    with pytest.raises(ToolError, match="Refusing to persist memory"):
        await server.call_tool(
            "memora_record_finding",
            {
                "session_id": session_id,
                "category": "learning",
                "title": "Secret key check",
                "content": "Found key gnf_live_mcp_secret_999888777 in logs.",
                "evidence": "test",
            },
        )
