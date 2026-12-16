# Phase 1 Status — Memora

- **Phase:** Phase 1 (Core Agent Workflow & Local MCP Server)
- **Status:** **COMPLETE WITH LIMITATIONS (Code & Audit Complete / Blocked on Live Credentials & Cross-Agent Run)**
- **Target Shared Space:** `memora_studio1`
- **Last Verified:** 2026-12-17
- **Detailed Audit Report:** [docs/PHASE_1_STATUS.md](docs/PHASE_1_STATUS.md)
- **Implementation Summary:** [phase1.md](phase1.md)

## Checklist

- [x] Phase 0 Geniffy integration layer reused (`GeniffyClientWrapper`, `GeniffyMemory`, `retrieve_briefing`, `build_task_cue`, settings, exceptions, secret-redacting logging).
- [x] Core workflow and data models implemented (`src/memora/core/models.py`, `src/memora/workflows/session.py`, `findings.py`, `handoff.py`, `context.py`, `validators.py`).
- [x] Local stdio Memora MCP server implemented on `mcp==2.3.0` (`src/memora/mcp/`) exposing 5 tools: `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`.
- [x] Phase 1 audit remediation applied (`P1-AUD-01`..`P1-AUD-04`: removed search `labels=` filter suppressing Geniffy `saved`/`lessons`/`episodes`/`intentions`, unified classification in `context.py` with SHA-256 fallback IDs, bounded correction reasons preserved in `MemoraWorkflow.correct_memory()`, added non-mutating `GeniffyClientWrapper.for_space()`).
- [x] Project-level agent operating instructions and MCP config templates added (`AGENTS.md`, `CLAUDE.md`, `.mcp.json.example`, `.codex/config.toml.example`).
- [x] Synthetic connection-pool bug fixture & demo runner implemented (`demo/synthetic_pool_app/`, `scripts/run_demo_workflow.py`) with 3/3 synthetic lifecycle tests passing.
- [x] Static checks, unit tests, and fail-closed startup verified locally (`compileall` PASS, `ruff check` PASS, Phase 0/1 unit tests PASS under mocked Geniffy, `.venv/bin/memora-mcp` exits `2` without `GENIFFY_API_KEY`).
- [ ] Live Geniffy persistence verified end-to-end (`tests/test_geniffy_integration.py` skipped: `GENIFFY_API_KEY is not set`; `scripts/run_demo_workflow.py` exits `2` `[BLOCKED]`).
- [ ] Live interactive cross-agent handoff verified (`Codex` -> `Geniffy` -> `Claude Code` and reverse).
- [ ] `codex` CLI verified in local shell (`codex` CLI not present on `PATH`; `claude` `2.1.181` found at `/Users/ayush/.local/bin/claude`).
- [ ] Geniffy Skills Review (`Approve everything first`) verified against live `memora_studio1` space.

## Transparency: Verified vs. Mocked vs. Blocked

| Area | What Is Verified | What Remains Mocked or Blocked |
|---|---|---|
| **Workflow & MCP Server** | `compileall`, `ruff check`, fail-closed `memora-mcp` exit `2` without key, `MemoraWorkflow` & 5 MCP tool handlers. | Geniffy SDK calls in unit tests are mocked (`tests/test_geniffy_integration.py` skipped). |
| **Synthetic Demo** | `demo/synthetic_pool_app/test_pool_lifecycle.py` (`3 passed in 0.01s`). | `scripts/run_demo_workflow.py` cannot write/retrieve against real Geniffy until `GENIFFY_API_KEY` is provided. |
| **Cross-Agent Execution** | Project-scoped `.mcp.json.example`, `.codex/config.toml.example`, `AGENTS.md`, `CLAUDE.md` align on `memora_studio1`. | No live interactive Codex or Claude Code session against real Geniffy has run yet. |
