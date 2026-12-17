# Oryo — Multi-Agent Acceptance Test & Evaluation Report

- **Audit Date:** 2026-12-17
- **Target Synthetic Problem:** [`demo/synthetic_pool_app/`](file:///Users/ayush/Desktop/oryo/demo/synthetic_pool_app/pool_service.py) — `SyntheticAppLifecycle` connection pool exhaustion caused by `shutdown()` failing to call `pool.close()` (`close_pool_on_shutdown=False`). Raising `max_connections=5` / lowering `idle_timeout_seconds` is a verified dead end (`PoolExhaustedError`).
- **Shared Geniffy Space:** `memora_studio1`

---

## 1. Real Two-Subprocess Stdio MCP Acceptance Test (PASS)

Executed in [`tests/test_mcp_subprocess_e2e.py::test_live_stdio_mcp_two_subprocess_cross_agent_acceptance`](file:///Users/ayush/Desktop/oryo/tests/test_mcp_subprocess_e2e.py) using **two genuinely separate OS processes** spawning `.venv/bin/python -m memora.mcp.server` over MCP `stdio` JSON-RPC pipes:

1. **Subprocess A (`agent_name="antigravity"`):**
   - Connected over stdio JSON-RPC, discovered all 5 tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`).
   - Started session, executed `verify_demo_app.py --mode larger-pool-dead-end` (exit `1`, confirmed `PoolExhaustedError`) and `--mode fixed` (exit `0`).
   - Recorded both `failed_attempt` and `successful_fix` via `memora_record_finding` + closed session with `DONE/NEXT/BROKEN` via `memora_finish_session` (`persisted=True`).
   - Verified post-close `memora_record_finding` fails closed (`is_error=True`).
   - Exited Subprocess A completely (zero shared in-process memory).
2. **Geniffy Learning Wait Gate:** Test runner waited solely on Geniffy `sources.wait(source_id)` (`memora.wait_for_source`) for Subprocess A's persisted source IDs; zero findings text passed to Subprocess B.
3. **Subprocess B (`agent_name="kiro"`):**
   - Spawned fresh OS subprocess, blocked unauthorized project boundary (`project_id="unauthorized_other_project"`, `is_error=True`).
   - Called `memora_start_session` + `memora_search_history` on `memora_studio1` and **retrieved Subprocess A's unique run tag from Geniffy**.
   - **Demonstrated changed behavior:** Skipped `larger-pool-dead-end`, executed `verify_demo_app.py --mode fixed` (exit `0`), and closed cleanly via `memora_finish_session` (`persisted=True`).

**CLI Integration Status:**
- **Subprocess `memora_mcp` stdio protocol:** **PASS** (exact same server command configured in `.kiro/settings/mcp.json` and `.agents/plugins/oryo-memora/mcp_config.json`).
- **Interactive GUI Agents (Kiro IDE <-> Antigravity IDE):** Configs provisioned and launch commands validated (`exit 0` on EOF, exit `2` fail-closed without key); full human-driven GUI chat handoff in Kiro IDE remains for interactive demo execution.
- **Codex CLI / Claude Code CLI:** `codex` CLI is not installed on `PATH`; `claude` CLI (`2.1.181`) has only global `devrelay-gateway` (`claude mcp list`) and no Oryo `.mcp.json` / paid API billing configured.

---

## 2. Controlled Memory-OFF vs Memory-ON Evaluation (`n=3` vs `n=3`)

Executed against live FastAPI + Docker PostgreSQL (`memora_audit_eval`) + live stdio `memora-mcp` subprocesses + Geniffy `memora_studio1`, logging 6 real `EvaluationRun` rows (`db_evaluations_total: 6`):

| Trial | Mode | Elapsed (s) | Steps | Repeated Dead Ends (`failed_attempts_count`) | Relevant Findings Retrieved | Irrelevant Retrieved | Synthetic Tests Passed |
|---|---|---|---|---|---|---|---|
| 1 | `off` | `0.2155` | `3` | `1` | `0` | `0` | `True` (3/3) |
| 2 | `off` | `0.1742` | `3` | `1` | `0` | `0` | `True` (3/3) |
| 3 | `off` | `0.1715` | `3` | `1` | `0` | `0` | `True` (3/3) |
| **OFF Mean** | **`off`** | **`0.1871`** | **`3.0`** | **`1.0` (100% repeated)** | **`0.0`** | **`0.0`** | **`100%`** |
| 1 | `on` | `2.4772` | `4` | `0` | `18` | `0` | `True` (3/3) |
| 2 | `on` | `1.9435` | `4` | `0` | `18` | `0` | `True` (3/3) |
| 3 | `on` | `1.5478` | `4` | `0` | `18` | `0` | `True` (3/3) |
| **ON Mean** | **`on`** | **`1.9895`** | **`4.0`** | **`0.0` (0% repeated)** | **`18.0`** | **`0.0`** | **`100%`** |

### Honest Interpretation & Limitations
- **What improved deterministically:** Repeated dead-end attempts dropped from **`1.0` per trial (3/3) to `0.0` per trial (0/3)**, with **`18` relevant prior findings** (`0` irrelevant matching outside pool/shutdown keywords) retrieved across fresh `memora-mcp` subprocesses.
- **Wall-clock latency trade-off in non-LLM harness:** Memory-ON took longer wall-clock time (`~1.99s` vs `~0.19s`) because spawning a Python MCP subprocess + two HTTPS roundtrips to `api.geniffy.com` exceeds a `~0.04s` local Python script check.
- **Methodological caveat:** This automated experiment executes deterministic fixture commands rather than stochastic LLM reasoning loops; real LLM token & turn-latency savings during interactive human/AI debugging should be logged during live **Kiro <-> Antigravity** sessions.
