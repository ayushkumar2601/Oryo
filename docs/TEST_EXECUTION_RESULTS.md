# Oryo — Test & Verification Execution Results

- **Execution Date:** 2026-12-17
- **Environment:** Python `3.12.16` (`.venv`), Node `v24.15.0`, npm `11.12.1`, Docker `memora-postgres` (`postgres:16-alpine`), live Geniffy space `memora_studio1`.

---

## 1. Authoritative Command Results

| Check | Exact Command | Exit Code | Result | Observed Evidence |
|---|---|---|---|---|
| **Python Bytecode Compile** | `.venv/bin/python -m compileall -q src tests scripts demo alembic` | `0` | **PASS** | Clean exit across all modules |
| **Ruff Static Lint** | `.venv/bin/ruff check src tests scripts demo alembic` | `0` | **PASS** | `All checks passed!` |
| **Unified Backend + Postgres + API + Security + Live Geniffy + Live MCP Subprocess Suite** | `set -a && source .env && set +a && .venv/bin/pytest -v` | `0` | **79 passed, 0 failed, 0 skipped** (`167.17s`) | Includes unit, API (30 ops), security, live Docker Postgres (`2`), live Geniffy (`2`), and live stdio MCP subprocess (`2`) |
| **Synthetic Pool Fixture** | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` | `0` | **3 passed** (`0.00s`) | Bug reproduction, dead-end, and shutdown fix verified |
| **Phase 0 Live Geniffy E2E** | `.venv/bin/python scripts/verify_geniffy.py` | `0` | **PASS** | `/v1/me` `limited=True`, MCP `13` tools, write->learn (`f3748651...`), SDK & MCP search, correction (`memory:19692`) |
| **Phase 1 Live Cross-Agent Workflow** | `set -a && source .env && set +a && .venv/bin/python scripts/run_demo_workflow.py` | `0` | **PASS** | `LIVE CROSS-AGENT DEMO PASSED (DEMO_6125A763)` (`findings=16`, `handoffs=8`) |
| **Phase 4 Preflight** | `set -a && source .env && set +a && .venv/bin/python scripts/run_phase4_demo.py --check` | `0` | **PASS** | `preflight_ok: true`, `geniffy_auth: "ok"`, `geniffy_limited: true`, `postgres_reachable: true`, `review_first: false` |
| **Phase 4 Live Demo + Postgres Sync** | `.venv/bin/python scripts/run_phase4_demo.py --run --api-url http://127.0.0.1:18002 ...` | `0` | **PASS** | `run_tag=PHASE4_85621852`, `cross_agent_retrieved=true`, synced Project/Sessions/Evaluation into `memora_audit_eval` Postgres DB |
| **Controlled Memory-OFF vs Memory-ON Eval** | `n=3` OFF vs `n=3` ON Python harness -> `memora_audit_eval` Postgres + `memora-mcp` | `0` | **PASS** | OFF: `3/3` repeated dead end (`1` fail/trial, `~0.19s` mean); ON: `0/3` repeated dead end (`18` relevant findings/trial, `~1.99s` mean); `6` rows saved in Postgres |
| **Frontend Typecheck** | `cd frontend && npm run typecheck` | `0` | **PASS** | `tsc --noEmit` (`0` errors) |
| **Frontend ESLint** | `cd frontend && npm run lint` | `0` | **PASS** | `eslint .` (`0` errors, `0` warnings) |
| **Frontend Vitest + RTL** | `cd frontend && npm run test` | `0` | **14 passed across 5 files** (`1.22s`) | Includes new path-traversal & CSRF regression tests |
| **Frontend Production Build** | `cd frontend && npm run build` | `0` | **PASS** | 20 Next.js 16.5.2 routes + BFF endpoints built |
| **Frontend Client Bundle Secret Scan** | `! grep -rnE "gnf_live_\|gnf_test_\|postgresql\+psycopg\|MEMORA_AUTH_SECRET" frontend/.next/static/` | `0` | **PASS** | `BUNDLE_SECRET_SCAN_CLEAN` |
| **Full-Stack Live HTTP E2E** | `uvicorn :18001` <-> `next start :13001` (`memora_e2e_smoke` Postgres DB + Geniffy) | `0` | **PASS** | `/health/ready`, SSR `307`, CSRF `403`, HttpOnly cookie auth, Postgres CRUD, live Geniffy briefing (`1046` chars) & context (`memories=5`, `saved=3`), `audit-events` (`8`), cross-user `403`, logout `401` |
| **Stdio MCP Live Startup** | `.venv/bin/memora-mcp` (with `.env` on EOF) | `0` | **PASS** | Exits `0` cleanly when `.env` present; exits `2` fail-closed without key |

---

## 2. Bugs Found & Fixed During This Audit

1. **BFF `/api/memora/[...path]` Path-Traversal Bypass ([route.ts](file:///Users/ayush/Desktop/oryo/frontend/app/api/memora/%5B...path%5D/route.ts#L11-L29)):** `isAllowedUpstreamPath` previously checked `pathSegments[1] !== "auth"` without rejecting `.` / `..`, allowing `["api", "projects", "..", "auth", "login"]` to resolve to `/api/auth/login`. Fixed and regression-tested in [`security-and-coverage.test.ts`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/security-and-coverage.test.ts).
2. **DB Password Leakage in `redact_secrets` ([logging.py](file:///Users/ayush/Desktop/oryo/src/memora/utils/logging.py#L11-L30)):** `postgresql+psycopg://user:pass@localhost:5432/db` credentials were previously unmasked in string logs. Added URI userinfo redaction pattern and regression test in [`test_security_audit.py`](file:///Users/ayush/Desktop/oryo/tests/test_security_audit.py).
3. **`finish_session(..., next=...)` & `wait_timeout` Live Issues:** Fixed `next=` -> `next_items=` in [`test_geniffy_integration.py`](file:///Users/ayush/Desktop/oryo/tests/test_geniffy_integration.py) and [`run_demo_workflow.py`](file:///Users/ayush/Desktop/oryo/scripts/run_demo_workflow.py); added `wait_timeout=120.0` headroom for back-to-back Geniffy learning waits; fixed `AuthStatus`/`SkillsReviewStatus`/`SearchHistoryResult` mismatches in [`run_phase4_demo.py`](file:///Users/ayush/Desktop/oryo/scripts/run_phase4_demo.py); single-quoted `MEMORA_CORS_ORIGINS` in [`.env.example`](file:///Users/ayush/Desktop/oryo/.env.example#L41) and isolated [`test_api.py`](file:///Users/ayush/Desktop/oryo/tests/test_api.py) / [`test_phase4_security_and_isolation.py`](file:///Users/ayush/Desktop/oryo/tests/test_phase4_security_and_isolation.py) from on-disk `.env`.

---

## 3. Unverified / Unavailable Items (Transparent Record)

- **Headless Browser DOM Automation (Playwright):** `NOT VERIFIED` (`playwright` not installed).
- **Interactive Kiro GUI <-> Antigravity GUI Chat Demo:** `NOT VERIFIED` automatically here (`kiro` GUI + Antigravity GUI require interactive human prompts in their UI windows; automated two-subprocess stdio MCP acceptance test passed end-to-end).
- **Codex CLI & Claude Code CLI Live Agent Execution:** `NOT APPLICABLE / NOT VERIFIED` (`codex` missing from `PATH`; `claude` lacks Oryo `.mcp.json` / paid API billing per user's Kiro <-> Antigravity choice).
- **Python Test Coverage Percentage:** `Not measured` (`coverage` / `pytest-cov` not installed).
