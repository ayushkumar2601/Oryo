"""Real OS subprocess stdio MCP server & live multi-agent acceptance tests.

Spawns genuinely separate `.venv/bin/python -m memora.mcp.server` child processes
communicating exclusively over MCP stdio JSON-RPC (no in-process shared memory).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from memora.config.settings import load_settings
from memora.integrations.geniffy import GeniffyClientWrapper, GeniffyMemory

_ROOT = Path(__file__).resolve().parents[1]
_PYTHON = sys.executable
_VERIFY_SCRIPT = _ROOT / "demo" / "synthetic_pool_app" / "verify_demo_app.py"
_HAS_GENIFFY_KEY = bool(os.environ.get("GENIFFY_API_KEY", "").strip())


def test_mcp_subprocess_fails_closed_without_geniffy_key(tmp_path: Path) -> None:
    clean_env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"GENIFFY_API_KEY", "GENIFFY_PROJECT_SPACE", "MEMORA_PROJECT_ID"}
    }
    clean_env["HOME"] = str(tmp_path)
    clean_env["ORYO_CREDENTIALS_FILE"] = str(tmp_path / "missing_credentials.env")
    proc = subprocess.run(
        [_PYTHON, "-m", "memora.mcp.server"],
        cwd=str(tmp_path),  # ensure root .env is not picked up
        env=clean_env,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert proc.returncode == 2
    assert "blocked" in proc.stderr.lower() or "geniffy_api_key" in proc.stderr.lower()


@pytest.mark.skipif(
    not _HAS_GENIFFY_KEY,
    reason="GENIFFY_API_KEY is not set; skipping live stdio MCP subprocess test.",
)
@pytest.mark.asyncio
async def test_live_stdio_mcp_two_subprocess_cross_agent_acceptance() -> None:
    tag = f"MCP_E2E_{uuid.uuid4().hex[:8].upper()}"
    task = f"[{tag}] Resolve synthetic connection pool exhaustion across restarts."

    server_env = {
        **os.environ,
        "GENIFFY_PROJECT_SPACE": os.environ.get("GENIFFY_PROJECT_SPACE", "memora_studio1"),
        "MEMORA_PROJECT_ID": os.environ.get("MEMORA_PROJECT_ID", "memora_studio1"),
    }
    params = StdioServerParameters(
        command=_PYTHON,
        args=["-m", "memora.mcp.server"],
        env=server_env,
        cwd=str(_ROOT),
    )

    # --- SUBPROCESS A: Antigravity discovers dead end + fix & persists handoff ---
    source_ids_to_wait: list[str] = []
    async with stdio_client(params) as (read_a, write_a), ClientSession(
        read_a, write_a
    ) as sess_a:
        await sess_a.initialize()
        tools = await sess_a.list_tools()
        assert {t.name for t in tools.tools} == {
            "memora_start_session",
            "memora_search_history",
            "memora_record_finding",
            "memora_correct_memory",
            "memora_finish_session",
        }

        start_a = await sess_a.call_tool(
            "memora_start_session",
            {
                "task": task,
                "agent_name": "antigravity",
                "project_id": server_env["MEMORA_PROJECT_ID"],
            },
        )
        assert start_a.is_error is False
        sa_data = json.loads(start_a.content[0].text)
        sid_a = sa_data["session_id"]

        dead_proc = subprocess.run(
            [_PYTHON, str(_VERIFY_SCRIPT), "--mode", "larger-pool-dead-end"],
            cwd=str(_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert dead_proc.returncode == 1

        fixed_proc = subprocess.run(
            [_PYTHON, str(_VERIFY_SCRIPT), "--mode", "fixed"],
            cwd=str(_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert fixed_proc.returncode == 0

        rec_dead = await sess_a.call_tool(
            "memora_record_finding",
            {
                "session_id": sid_a,
                "category": "failed_attempt",
                "title": f"{tag} Increasing max_connections=5 still leaks on restart",
                "content": (
                    f"{tag}: Raising max_connections=5 without pool.close() in "
                    "SyntheticAppLifecycle.shutdown() still hits PoolExhaustedError."
                ),
                "evidence": dead_proc.stdout.strip(),
                "files_affected": ["demo/synthetic_pool_app/pool_service.py"],
                "confidence": "verified",
            },
        )
        assert rec_dead.is_error is False
        source_ids_to_wait.append(json.loads(rec_dead.content[0].text)["source_id"])

        rec_fix = await sess_a.call_tool(
            "memora_record_finding",
            {
                "session_id": sid_a,
                "category": "successful_fix",
                "title": f"{tag} Close synthetic pool in shutdown()",
                "content": (
                    f"{tag}: Setting close_pool_on_shutdown=True invokes pool.close()."
                ),
                "evidence": fixed_proc.stdout.strip(),
                "files_affected": ["demo/synthetic_pool_app/pool_service.py"],
                "confidence": "verified",
            },
        )
        assert rec_fix.is_error is False
        source_ids_to_wait.append(json.loads(rec_fix.content[0].text)["source_id"])

        fin_a = await sess_a.call_tool(
            "memora_finish_session",
            {
                "session_id": sid_a,
                "done": [f"[{tag}] Confirmed max_connections dead end & shutdown close fix."],
                "next": [f"[{tag}] Fresh Kiro agent should verify fixed mode safely."],
                "broken": [],
            },
        )
        assert fin_a.is_error is False
        fa_data = json.loads(fin_a.content[0].text)
        assert fa_data["persisted"] is True
        source_ids_to_wait.append(fa_data["source_id"])

        # Closed session cannot accept new recordings
        reused = await sess_a.call_tool(
            "memora_record_finding",
            {
                "session_id": sid_a,
                "category": "learning",
                "title": "Post-close write must fail",
                "content": "Should be rejected because session is already closed.",
                "evidence": "test",
                "files_affected": [],
            },
        )
        assert reused.is_error is True

    # Wait on Geniffy background learning for Subprocess A sources (zero state shared to B)
    with GeniffyClientWrapper(load_settings()) as wait_wrapper:
        wait_mem = GeniffyMemory(wait_wrapper)
        for sid in source_ids_to_wait:
            wait_mem.wait_for_source(sid, timeout=120.0)

    # --- SUBPROCESS B: Fresh Kiro process with zero shared memory ---
    async with stdio_client(params) as (read_b, write_b), ClientSession(
        read_b, write_b
    ) as sess_b:
        await sess_b.initialize()

        # Verify cross-project access blocked at MCP boundary
        bad_proj = await sess_b.call_tool(
            "memora_start_session",
            {"task": task, "agent_name": "kiro", "project_id": "unauthorized_other_project"},
        )
        assert bad_proj.is_error is True

        start_b = await sess_b.call_tool(
            "memora_start_session",
            {
                "task": task,
                "agent_name": "kiro",
                "project_id": server_env["MEMORA_PROJECT_ID"],
            },
        )
        assert start_b.is_error is False
        sb_data = json.loads(start_b.content[0].text)
        sid_b = sb_data["session_id"]

        search_b = await sess_b.call_tool(
            "memora_search_history",
            {"query": tag, "session_id": sid_b, "limit": 15},
        )
        assert search_b.is_error is False
        sh_data = json.loads(search_b.content[0].text)

        combined = json.dumps({"start": sb_data, "search": sh_data})
        assert tag in combined

        # Behavior change: retrieved finding warns off dead end, verify fixed mode directly
        verify_b = subprocess.run(
            [_PYTHON, str(_VERIFY_SCRIPT), "--mode", "fixed"],
            cwd=str(_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        assert verify_b.returncode == 0

        fin_b = await sess_b.call_tool(
            "memora_finish_session",
            {
                "session_id": sid_b,
                "done": [
                    f"[{tag}] Fresh stdio subprocess retrieved finding and verified fixed mode."
                ],
                "next": [],
                "broken": [],
            },
        )
        assert fin_b.is_error is False
        assert json.loads(fin_b.content[0].text)["persisted"] is True
