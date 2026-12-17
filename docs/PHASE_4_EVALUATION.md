# Memora — Phase 4 Memory-OFF vs. Memory-ON Evaluation Report

- **Evaluation Date:** 2026-12-17
- **Target Project Space:** `memora_studio1`
- **Synthetic Benchmark Fixture:** [`demo/synthetic_pool_app/`](../demo/synthetic_pool_app/README.md) (`pool_service.py`, `verify_demo_app.py`)
- **Evaluation API Endpoint:** `POST / GET /api/projects/{project_id}/evaluations` (`EvaluationRun`, migration `0002_evaluation_trial_fields`)
- **Current Live Trial Status:** **`BLOCKED` on missing `GENIFFY_API_KEY` and stopped Docker PostgreSQL daemon**

---

## 1. Experimental Design

To evaluate whether shared project memory changes coding-agent behavior without relying on simulated numbers, Memora isolates the comparison to the deterministic connection-pool shutdown task (`SyntheticAppLifecycle`):

### Condition A — Memory OFF (Baseline)
- **Setup:** Fresh coding agent receives the repository and task specification (`Resolve SyntheticAppLifecycle PoolExhaustedError across restarts`) with shared historical memory disabled (`memory_mode = "off"`).
- **Expected baseline behavior:** Agent inspects the code without prior findings and may attempt non-viable parameter tweaks (such as increasing `max_connections=5`) before discovering `close_pool_on_shutdown=True`.

### Condition B — Memory ON (Memora + Geniffy)
- **Setup:** Fresh coding agent in a separate session/tool (`memory_mode = "on"`) starts cleanly via `memora_start_session` and calls `memora_search_history`, retrieving Agent A's saved `failed_attempt` (`Larger pool dead-end`) and `successful_fix` (`pool.close()` on shutdown).
- **Hypothesis:** Retrieving prior dead-end findings eliminates repeated failed attempts and shortens steps to resolution.

### Controlled Variables
- Same fixture code (`demo/synthetic_pool_app/pool_service.py` @ repository HEAD)
- Same deterministic verification suite (`pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` and `verify_demo_app.py --mode fixed`)
- Fresh conversation boundary between every trial (zero shared context leakage)

---

## 2. Measured Metrics Schema (`EvaluationRun`)

Phase 4 extends `evaluation_runs` (`alembic/versions/0002_evaluation_trial_fields.py`) so every real trial records:

| Field | Type | Description |
|---|---|---|
| `task_label` | `string` | Shared task identifier pairing `off` vs. `on` runs |
| `memory_mode` | `"off" \| "on"` | Experimental condition |
| `agent_provider` | `CODEX \| CLAUDE_CODE \| ...` | Coding agent executing the trial |
| `session_id` | `UUID \| null` | Optional linked `sessions.id` row |
| `outcome` | `"succeeded" \| "failed" \| "inconclusive" \| null` | Observed test/task result |
| `memory_retrieved` | `bool \| null` | Whether Agent A's prior finding came back from Geniffy |
| `elapsed_seconds` | `float \| null` | Actual observed wall-clock duration |
| `steps_count` | `int \| null` | Actual recorded tool/execution steps |
| `failed_attempts_count` | `int \| null` | Repeated dead ends attempted during the trial |
| `token_count` | `int \| null` | Observed token usage if exposed by agent telemetry |
| `repository_revision` | `string \| null` | Git SHA of trial run |
| `methodology_notes` | `text` | Explicit notes / caveats per run |

---

## 3. Observed Trial Results

| Trial | `task_label` | `memory_mode` | `agent_provider` | `memory_retrieved` | `failed_attempts_count` | `elapsed_seconds` | `outcome` | Status |
|---|---|---|---|---|---|---|---|---|
| Condition A (Baseline) | `synthetic-pool-shutdown` | `off` | `CLAUDE_CODE` / `CODEX` | `false` | *(not run)* | *(not run)* | *(not run)* | **BLOCKED (`GENIFFY_API_KEY` & PostgreSQL missing)** |
| Condition B (Memora) | `synthetic-pool-shutdown` | `on` | `CLAUDE_CODE` | *(pending live key)* | *(pending live key)* | *(pending live key)* | *(pending live key)* | **BLOCKED (`GENIFFY_API_KEY` & PostgreSQL missing)** |

> **Methodology & Honesty Disclosure:** Memora does **not** fabricate synthetic speedup percentages, estimated token savings, or simulated trial rows. Once live `GENIFFY_API_KEY` and Docker PostgreSQL are configured, running `.venv/bin/python scripts/run_phase4_demo.py --run --api-url http://127.0.0.1:8000 ...` plus interactive Condition A (`memory_mode="off"`) vs. Condition B (`memory_mode="on"`) trials will populate real measurements in `EvaluationsClient` (`frontend/features/evaluations/evaluations-client.tsx`), which pairs records strictly by matching `task_label`. Any single-trial comparison should still be labeled a preliminary demonstration rather than a statistically significant benchmark.
