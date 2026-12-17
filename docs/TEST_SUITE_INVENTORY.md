# Oryo — Test Suite Inventory & Coverage Audit

- **Audit Date:** 2026-12-17
- **Repository Root:** `/Users/ayush/Desktop/oryo`
- **Coverage Measurement Tooling:** `coverage` / `pytest-cov` is **NOT INSTALLED** in `.venv` (no fabricated coverage percentage is claimed).

---

## 1. Python Backend, Integration & MCP Test Suite (`tests/` + `demo/`)

| Category | File | Count | Scope & Verified Coverage | Remaining Gap |
|---|---|---|---|---|
| **Config & Redaction** | [`tests/test_settings.py`](file:///Users/ayush/Desktop/oryo/tests/test_settings.py) | 16 | `MemoraSettings` / `load_settings`, placeholder key blocking, invalid spaces/URLs/regions, `redact_secrets` | None |
| **Geniffy Client & MCP HTTP** | [`tests/test_geniffy_client.py`](file:///Users/ayush/Desktop/oryo/tests/test_geniffy_client.py) | 13 | Mocked `verify_auth`, key redaction on error, `.for_space()` non-mutating pool sharing, exception mapping, Skills Review REST, mocked `GeniffyMCPClient` | Mocked transport (live covered in `test_geniffy_integration.py`) |
| **Memory Operations** | [`tests/test_memory_operations.py`](file:///Users/ayush/Desktop/oryo/tests/test_memory_operations.py) | 8 | Mocked `build_task_cue`, `briefing`, `remember` + `sources.wait`, secret blocker, wait timeout, `search` & `correct` validation | Mocked SDK (live covered in `test_geniffy_integration.py`) |
| **App Memory Service** | [`tests/test_memory_service.py`](file:///Users/ayush/Desktop/oryo/tests/test_memory_service.py) | 4 | `ApplicationMemoryService` space isolation, fail-closed missing `GENIFFY_API_KEY`, secret rejection | None |
| **Workflow Orchestration** | [`tests/test_workflows.py`](file:///Users/ayush/Desktop/oryo/tests/test_workflows.py) | 10 | Mocked `MemoraWorkflow` start/search/record/correct/finish, category classification, saved passage preservation, bounded correction reasons | Mocked memory (live covered in `test_mcp_subprocess_e2e.py`) |
| **In-Process MCP Server** | [`tests/test_mcp_server.py`](file:///Users/ayush/Desktop/oryo/tests/test_mcp_server.py) | 3 | 5-tool registration, happy workflow via `call_tool`, invalid project/secret rejection | In-process mocked workflow |
| **Live OS Subprocess MCP (NEW)** | [`tests/test_mcp_subprocess_e2e.py`](file:///Users/ayush/Desktop/oryo/tests/test_mcp_subprocess_e2e.py) | 2 | Real `.venv/bin/python -m memora.mcp.server` fail-closed exit code `2`; live two-subprocess (`antigravity` -> Geniffy -> fresh `kiro`) acceptance flow | Uses deterministic fixture commands rather than interactive GUI chat |
| **Live Geniffy Audit (EXPANDED)** | [`tests/test_geniffy_integration.py`](file:///Users/ayush/Desktop/oryo/tests/test_geniffy_integration.py) | 2 | Live cross-session roundtrip, `/v1/me` `limited=True`, `/v1/review`, Streamable HTTP MCP `tools/list` + `briefing`, write->wait->search->correct, live `404` & invalid-key `401` without leak | Skips cleanly if `GENIFFY_API_KEY` unset |
| **SQLite Models & Alembic** | [`tests/test_db_models.py`](file:///Users/ayush/Desktop/oryo/tests/test_db_models.py) | 2 | SQLite Alembic `0001 -> 0002 -> base` & ORM FK/unique constraints | SQLite only (Postgres covered in `test_postgres_integration.py`) |
| **Live PostgreSQL 16 (NEW)** | [`tests/test_postgres_integration.py`](file:///Users/ayush/Desktop/oryo/tests/test_postgres_integration.py) | 2 | Live Docker `postgres:16-alpine` Alembic downgrade/upgrade, unique/FK rollback behavior, JSONB handoffs, FastAPI CRUD + RBAC against real Postgres | Requires running Docker `memora-postgres` |
| **API Core & Phase 3** | [`tests/test_api.py`](file:///Users/ayush/Desktop/oryo/tests/test_api.py) | 8 | Health/readiness, auth/JWT expiry, RBAC, core Phase 2 CRUD, fail-closed `503`, Phase 3 audit/member-patch/session-handoff endpoints | Mocked Geniffy SDK |
| **API 30-Op Validation (NEW)** | [`tests/test_api_comprehensive.py`](file:///Users/ayush/Desktop/oryo/tests/test_api_comprehensive.py) | 1 | All 30 OpenAPI operations: `422` validation, `401`, `403` member-vs-owner + outsider, `404` missing IDs, `409` conflicts, pagination, `POST /memory/correct`, `429`/`504` Geniffy errors | Mocked Geniffy SDK |
| **Phase 4 Isolation** | [`tests/test_phase4_security_and_isolation.py`](file:///Users/ayush/Desktop/oryo/tests/test_phase4_security_and_isolation.py) | 4 | Unauthenticated rejection across routes, cross-user project isolation, space override blocking, MCP boundary guard | Mocked Geniffy SDK |
| **Deep Security Audit (NEW)** | [`tests/test_security_audit.py`](file:///Users/ayush/Desktop/oryo/tests/test_security_audit.py) | 4 | Argon2id salting, JWT `alg=none`/wrong-secret/malformed `sub`, SQLi strings, XSS rendering safety, CORS origin allowlist, `redact_secrets` (including DB URLs), `assert_no_secrets` | None |
| **Synthetic Pool Fixture** | [`demo/synthetic_pool_app/test_pool_lifecycle.py`](file:///Users/ayush/Desktop/oryo/demo/synthetic_pool_app/test_pool_lifecycle.py) | 3 | Bug reproduction, larger-pool dead end, shutdown close fix | In-memory pool simulator |

**Total Python Tests:** `79` in `tests/` + `3` in `demo/synthetic_pool_app/` = **`82` tests**.

---

## 2. Frontend Test Suite (`frontend/__tests__/`)

| File | Tests | Scope |
|---|---|---|
| [`auth-and-api.test.tsx`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/auth-and-api.test.tsx) | 3 | Register/login validation, redirect without `localStorage` tokens, normalized `ErrorResponse` & 401 callback |
| [`bff-security.test.ts`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/bff-security.test.ts) | 3 | Missing `X-Memora-CSRF` -> `403`, `HttpOnly; SameSite=Lax` cookie (`Secure` on HTTPS), upstream allowlist & Bearer injection |
| [`security-and-coverage.test.ts`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/security-and-coverage.test.ts) *(NEW)* | 3 | `/api/memora/..` traversal -> `404` regression test, cross-origin `403` guard, `401` + logout cookie clearing |
| [`memory-explorer.test.tsx`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/memory-explorer.test.tsx) | 2 | Safe plain-text untrusted memory rendering, briefing/search/correction UI, explicit `GENIFFY_API_KEY` `503` UI banner |
| [`dashboard-workflows.test.tsx`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/dashboard-workflows.test.tsx) | 3 | Project selector switching, session attempts + canonical handoff view, agents/paired evaluations/team/settings views |

**Total Frontend Vitest Tests:** **`14` tests across 5 files**.

---

## 3. Documented Scope Notes & Gaps

- **No REST `POST /memory/remember` Endpoint:** FastAPI exposes `POST /api/projects/{id}/memory/briefing`, `GET /api/projects/{id}/memory/context`, and `POST /api/projects/{id}/memory/correct`; persistent findings and handoffs are written by coding agents through `memora_mcp` (`memora_record_finding`, `memora_finish_session`).
- **Browser Automation Gap:** `playwright` is not installed (`playwright not found`), so real Chromium DOM click-through tests were not run; real HTTP SSR + BFF + API behavior was tested via `httpx` against `next start` + `uvicorn` + PostgreSQL 16 + Geniffy.
- **Interactive Paid CLIs:** `codex` CLI is missing from `PATH`, and `claude` CLI has no `.mcp.json` / paid API key configured (per user's decision to pair free **Kiro <-> Antigravity**).
