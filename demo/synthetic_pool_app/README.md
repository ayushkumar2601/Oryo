# Synthetic Connection Pool Demo Fixture (`demo/synthetic_pool_app/`)

A self-contained, deterministic Python bug fixture simulating **PostgreSQL connection pool exhaustion caused by an unclosed shutdown lifecycle** across repeated application restarts. It requires no real database credentials and is safe for cross-agent verification and buildathon demos.

## 1. Repository Purpose & Initial Failure

- **File:** [`pool_service.py`](pool_service.py) (`SyntheticConnectionPool`, `SyntheticAppLifecycle`, `PoolExhaustedError`).
- **Initial failure:** By default (`close_pool_on_shutdown=False`), `SyntheticAppLifecycle.shutdown()` sets `self.running = False` without calling `self.pool.close()`. After `max_connections` startup/shutdown cycles (e.g., 3 test runs or app reloads), `acquire_startup_connection()` raises `PoolExhaustedError: Pool exhausted: 3/3 connections open.`

## 2. Two-Agent Scenario

### Agent A Task (Codex / Discovery Agent)
1. Start a Memora session (`memora_start_session`) and check Geniffy briefing/history.
2. Reproduce the bug via `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` and `.venv/bin/python demo/synthetic_pool_app/verify_demo_app.py --mode buggy`.
3. Investigate why bumping `max_connections=5` and lowering `idle_timeout_seconds=5.0` fails (`verify_demo_app.py --mode larger-pool-dead-end` still fails on the 6th cycle).
4. Verify the fix (`close_pool_on_shutdown=True` calls `self.pool.close()` during shutdown, releasing connections back to `0` across 10+ cycles).
5. Record both the failed approach (`failed_attempt`) and working fix (`successful_fix` with pytest evidence) via `memora_record_finding`, then finish with `memora_finish_session` (`DONE` / `NEXT` / `BROKEN`).

### Agent B Task (Claude Code / Fresh Session)
1. Start a genuinely fresh session with zero conversation history from Agent A.
2. Call `memora_start_session` and `memora_search_history` for the connection pool shutdown issue.
3. **Expected retrieved memory:** Agent A's `failed_attempt` warning that increasing `max_connections` / tweaking `idle_timeout_seconds` only delays exhaustion and fails after `N` restarts, plus the verified `close_pool_on_shutdown=True` / `self.pool.close()` fix and handoff.
4. **Expected behavior change:** Agent B immediately skips the `max_connections` dead end (zero repeated failure), applies/verifies `self.pool.close()` in lifecycle teardown, confirms tests pass, and finishes its session.

## 3. Verification Commands

```bash
# Deterministic pytest suite (3 scenarios: bug, dead-end, fix)
.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v

# CLI runner demonstrating all 3 lifecycle modes explicitly
.venv/bin/python demo/synthetic_pool_app/verify_demo_app.py --mode all
```
