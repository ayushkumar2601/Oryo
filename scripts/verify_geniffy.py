"""Real end-to-end Geniffy integration verification for Memora Phase 0.

This script performs live calls against Geniffy (REST SDK + Streamable HTTP MCP).
It never mocks Geniffy and never prints API keys or sensitive credentials.
"""

from __future__ import annotations

import argparse
import os
import sys
import uuid
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from memora.config.settings import MemoraSettings, load_settings  # noqa: E402
from memora.core.exceptions import MemoraError  # noqa: E402
from memora.integrations.geniffy import (  # noqa: E402
    GeniffyClientWrapper,
    GeniffyMCPClient,
    GeniffyMemory,
)
from memora.utils.logging import configure_logging  # noqa: E402


def _resolve_settings(root: Path) -> MemoraSettings:
    has_env_file = (root / ".env").exists()
    use_env_file = has_env_file and not os.environ.get("GENIFFY_API_KEY")
    env_file = root / ".env" if use_env_file else None
    return load_settings(env_file=env_file)


def run_verification(*, test_correction: bool = True) -> int:
    root = Path(__file__).resolve().parent.parent
    configure_logging("INFO")

    print("=== Memora Phase 0: Real Geniffy Verification ===")
    try:
        settings = _resolve_settings(root)
    except MemoraError as exc:
        print(f"[FAIL] Configuration validation failed: {exc}")
        print("Set GENIFFY_API_KEY (in shell or .env) with a valid Geniffy key and retry.")
        return 2

    print("Summary (redacted):", settings.redacted_summary())
    unique_id = uuid.uuid4().hex[:10].upper()
    marker = f"MEMORA_PHASE0_TEST_{unique_id}"

    # 1. Authenticate & check space
    try:
        with GeniffyClientWrapper(settings) as wrapper:
            memory = GeniffyMemory(wrapper)
            auth = memory.verify_auth()
            print(
                f"[PASS] Auth verified via /v1/me: space={auth.space!r}, limited={auth.limited}"
            )

            # 2. Verify MCP endpoint reachability & tool discovery
            with GeniffyMCPClient(settings) as mcp:
                init_info = mcp.initialize()
                tools = mcp.list_tools()
                tool_names = [t.get("name") for t in tools]
                print(
                    f"[PASS] MCP handshake succeeded ({settings.geniffy_mcp_url}): "
                    f"server={init_info.get('serverInfo', {}).get('name')}, "
                    f"tools_count={len(tool_names)}"
                )
                print(f"       Available MCP tools: {', '.join(str(n) for n in tool_names)}")

            # 3. Initial briefing
            task = (
                f"{marker}\n"
                "Task: Investigate a synthetic PostgreSQL connection pool issue.\n"
                "Retrieve any relevant architecture notes, previous attempts, "
                "failed approaches and known project constraints."
            )
            initial_briefing = memory.briefing(task)
            print(
                f"[PASS] Initial briefing succeeded: empty={initial_briefing.is_empty}, "
                f"memories={len(initial_briefing.memories)}, "
                f"attempts={len(initial_briefing.attempts)}"
            )

            # 4. Write synthetic test memory and wait for learning
            synthetic_note = (
                f"{marker}\n\n"
                "Finding:\n"
                "A previous synthetic connection-pool test failed because "
                "the application shutdown lifecycle did not close the pool.\n\n"
                "Status: FAILED APPROACH\n"
                "Reason: Resources remained open after application shutdown.\n\n"
                "Source: Phase 0 integration verification."
            )
            write_res = memory.remember(
                synthetic_note,
                metadata={"type": "phase0_verification", "marker": marker},
                title=f"Phase 0 Verification {marker}",
                wait_for_learning=True,
                wait_timeout=60.0,
            )
            print(
                f"[PASS] Memory write & learning completed: source_id={write_res.source_id}, "
                f"status={write_res.status}, facts={write_res.facts_count}"
            )

            # 5. Check Skills Review configuration
            review = memory.check_skills_review()
            print(
                f"[INFO] Skills Review status: review_first={review.review_first}, "
                f"waiting_lessons={review.waiting_lessons}, "
                f"draft_lessons={review.draft_lessons}, "
                f"open_findings={review.open_findings}"
            )
    except MemoraError as exc:
        print(f"[FAIL] Geniffy verification error during write/setup: {exc}")
        return 1

    # 6. Independent retrieval in a fresh client wrapper (and via MCP)
    try:
        with GeniffyClientWrapper(settings) as fresh_wrapper:
            fresh_memory = GeniffyMemory(fresh_wrapper)
            search_res = fresh_memory.search(marker, limit=10)
            matched_memory_text = any(marker in m.text for m in search_res.memories)
            matched_saved_text = any(
                marker in str(s.get("text", "")) for s in search_res.saved
            )
            if not (matched_memory_text or matched_saved_text):
                print(
                    f"[FAIL] Independent SDK search did not locate marker {marker!r} "
                    f"(memories={len(search_res.memories)}, saved={len(search_res.saved)})."
                )
                return 1
            print(
                f"[PASS] Independent SDK retrieval confirmed {marker}: "
                f"memories={len(search_res.memories)}, saved={len(search_res.saved)}"
            )

            # Verify MCP retrieval too
            with GeniffyMCPClient(settings) as mcp:
                mcp.initialize()
                mcp_args: dict[str, object] = {"query": marker, "limit": 5}
                if not auth.limited:
                    mcp_args["space"] = settings.geniffy_project_space
                mcp_search = mcp.call_tool("search", mcp_args)
                if mcp_search.is_error or marker not in mcp_search.text:
                    print(
                        f"[FAIL] MCP search did not return {marker!r}: "
                        f"is_error={mcp_search.is_error}"
                    )
                    return 1
                print(f"[PASS] MCP search independently retrieved {marker}.")

            # 7. Optional correction test if an atomic memory was extracted
            if test_correction and search_res.memories:
                target_id = search_res.memories[0].id
                corrected = (
                    f"{marker}: Corrected synthetic note — shutdown now closes the "
                    "connection pool cleanly."
                )
                fresh_memory.correct(target_id, corrected)
                detail = fresh_memory.get_memory(target_id)
                print(
                    f"[PASS] Correction check ran on memory:{target_id} "
                    f"(status={detail.memory.status})"
                )
            elif test_correction:
                print(
                    "[INFO] Skipped memory correction test because Geniffy kept the synthetic "
                    "entry in 'saved' passages without extracting a discrete memory id."
                )

    except MemoraError as exc:
        print(f"[FAIL] Independent retrieval/correction failed: {exc}")
        return 1

    print(f"=== ALL LIVE CHECKS PASSED (marker={marker}) ===")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify live Geniffy integration for Memora Phase 0."
    )
    parser.add_argument(
        "--skip-correction",
        action="store_true",
        help="Skip PATCH /v1/memories/{id} correction check.",
    )
    args = parser.parse_args()
    return run_verification(test_correction=not args.skip_correction)


if __name__ == "__main__":
    raise SystemExit(main())
