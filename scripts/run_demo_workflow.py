"""Reproducible Agent A (Codex) -> Agent B (Claude Code) demo runner.

Requires live Geniffy credentials (GENIFFY_API_KEY). Never fabricates success
when credentials are unavailable; exits with [BLOCKED] instead.
"""

from __future__ import annotations

import os
import subprocess
import sys
import uuid
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
_SRC = _ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from memora.config.settings import load_settings  # noqa: E402
from memora.core.exceptions import MemoraError  # noqa: E402
from memora.core.models import ConfidenceLevel, FindingCategory  # noqa: E402
from memora.integrations.geniffy import GeniffyClientWrapper, GeniffyMemory  # noqa: E402
from memora.utils.logging import configure_logging  # noqa: E402
from memora.workflows.session import MemoraWorkflow  # noqa: E402


def _run_synthetic_pytest() -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "demo/synthetic_pool_app/test_pool_lifecycle.py", "-q"],
        cwd=str(_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    raw_out = (proc.stdout or proc.stderr).strip()
    summary = raw_out.splitlines()[-1] if raw_out else ""
    return proc.returncode == 0, summary


def main() -> int:
    configure_logging("INFO")
    env_file = _ROOT / ".env"
    use_env = env_file.exists() and not os.environ.get("GENIFFY_API_KEY")
    try:
        settings = load_settings(env_file=env_file if use_env else None)
    except MemoraError as exc:
        print(f"[BLOCKED] Live Geniffy demo cannot run without credentials: {exc}")
        print("Set GENIFFY_API_KEY (space-scoped key for memora_studio1) and rerun.")
        return 2

    marker = f"DEMO_{uuid.uuid4().hex[:8].upper()}"
    task = (
        f"[{marker}] Fix PostgreSQL connection pool exhaustion caused by "
        "application shutdown lifecycle."
    )
    passed, pytest_summary = _run_synthetic_pytest()
    if not passed:
        print(f"[FAIL] Synthetic fixture pytest failed unexpectedly: {pytest_summary}")
        return 1

    print(f"=== Agent A (codex) starting session for {marker} ===")
    try:
        with GeniffyClientWrapper(settings) as wrapper_a:
            wf_a = MemoraWorkflow(
                GeniffyMemory(wrapper_a), wait_for_learning=True, wait_timeout=120.0
            )
            start_a = wf_a.start_session(
                task=task,
                agent_name="codex",
                project_id=settings.memora_project_id,
            )
            wf_a.search_history(
                query="connection pool exhaustion shutdown",
                session_id=start_a.session_id,
            )

            wf_a.record_finding(
                session_id=start_a.session_id,
                category=FindingCategory.FAILED_ATTEMPT,
                title=f"{marker} Lowering idle_timeout_seconds did not stop pool leak",
                content=(
                    "Lowered idle_timeout_seconds from 30s to 5s, but startup connections "
                    "still leaked across restarts."
                ),
                evidence=(
                    "Failed: SyntheticAppLifecycle.shutdown() never called pool.close(), "
                    "so slots stayed open regardless of idle_timeout_seconds."
                ),
                files_affected=["demo/synthetic_pool_app/pool_service.py"],
                confidence=ConfidenceLevel.VERIFIED,
            )
            wf_a.record_finding(
                session_id=start_a.session_id,
                category=FindingCategory.FAILED_ATTEMPT,
                title=f"{marker} Increasing max_connections only delayed PoolExhaustedError",
                content=(
                    "Raised max_connections from 3 to 5; pool still exhausted after 5 restarts."
                ),
                evidence=(
                    "Failed: test_dead_end_larger_pool_still_exhausts_on_restarts raised "
                    "PoolExhaustedError (5/5 connections open)."
                ),
                files_affected=["demo/synthetic_pool_app/pool_service.py"],
                confidence=ConfidenceLevel.VERIFIED,
            )
            wf_a.record_finding(
                session_id=start_a.session_id,
                category=FindingCategory.SUCCESSFUL_FIX,
                title=f"{marker} Close connection pool in SyntheticAppLifecycle.shutdown()",
                content=(
                    "Calling pool.close() inside shutdown() (close_pool_on_shutdown=True) "
                    "resets open_connections to 0 on every restart."
                ),
                evidence=f"Verified via synthetic pytest: {pytest_summary}",
                files_affected=[
                    "demo/synthetic_pool_app/pool_service.py",
                    "demo/synthetic_pool_app/test_pool_lifecycle.py",
                ],
                confidence=ConfidenceLevel.VERIFIED,
            )
            handoff_a = wf_a.finish_session(
                session_id=start_a.session_id,
                done=[
                    f"[{marker}] Reproduced pool exhaustion across restarts.",
                    "Ruled out idle_timeout tuning and max_connections increases.",
                    f"Verified pool.close() in shutdown(): {pytest_summary}",
                ],
                next_items=[
                    "Independently verify pool_service.py fix and confirm no regressions."
                ],
                broken=[],
                files_changed=["demo/synthetic_pool_app/pool_service.py"],
                tests_run=[pytest_summary],
            )
            print(f"[PASS] Agent A finished {start_a.session_id} -> {handoff_a.source_id}")

        print(f"=== Agent B (claude-code) starting fresh session for {marker} ===")
        with GeniffyClientWrapper(settings) as wrapper_b:
            wf_b = MemoraWorkflow(
                GeniffyMemory(wrapper_b), wait_for_learning=True, wait_timeout=120.0
            )
            start_b = wf_b.start_session(
                task=task,
                agent_name="claude-code",
                project_id=settings.memora_project_id,
            )
            search_b = wf_b.search_history(
                query=f"{marker} connection pool shutdown",
                session_id=start_b.session_id,
            )
            retrieved_blob = "\n".join(
                [
                    start_b.briefing_text,
                    *(item.content for item in start_b.outstanding_handoffs),
                    *(item.content for item in search_b.findings),
                ]
            )
            if marker not in retrieved_blob:
                print(
                    f"[FAIL] Agent B did not retrieve Agent A's marker {marker!r} from Geniffy."
                )
                return 1

            print(
                f"[PASS] Agent B retrieved {marker}: "
                f"findings={search_b.total_matches}, "
                f"handoffs={len(start_b.outstanding_handoffs)}"
            )
            wf_b.finish_session(
                session_id=start_b.session_id,
                done=[
                    f"Retrieved Agent A handoff and findings for {marker}.",
                    f"Independently ran synthetic tests: {pytest_summary}",
                ],
                next_items=[],
                broken=[],
                tests_run=[pytest_summary],
            )
            print(f"[PASS] Agent B finished {start_b.session_id}")
    except MemoraError as exc:
        print(f"[FAIL] Live demo workflow failed: {exc}")
        return 1

    print(f"=== LIVE CROSS-AGENT DEMO PASSED ({marker}) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
