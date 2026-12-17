# Memora — Phase 4 Security & Project Isolation Audit

- **Audit Date:** 2026-12-17
- **Scope:** FastAPI Backend, PostgreSQL/SQLite RBAC & ORM Layer, Next.js BFF Cookie Proxy, Client Bundles, and Local Stdio MCP Server
- **Disclaimer:** Practical application security verification (not a formal third-party compliance certification).

---

## 1. Authentication & Browser Session Security

| Test Case | Expected Behavior | Actual Behavior | Status | Evidence / Reference |
|---|---|---|---|---|
| Unauthenticated requests to protected endpoints (`/api/auth/me`, `/projects`, `/sessions`, `/handoffs`, `/agents`, `/memory/*`, `/evaluations`, `/audit-events`) | HTTP `401 Unauthorized` | All 13 tested endpoints returned `401` | **PASS** | `tests/test_phase4_security_and_isolation.py` |
| Invalid/forged Bearer JWT | HTTP `401 Unauthorized` | Rejected with `401` | **PASS** | `tests/test_phase4_security_and_isolation.py` |
| Next.js BFF `HttpOnly`, `SameSite=Lax`, `Secure` (HTTPS) cookies | JWT omitted from JSON, written solely in cookie (`Secure` on HTTPS/`x-forwarded-proto: https`) | Verified in Vitest & HTTP smoke (`access_token` absent from `/api/auth/register` JSON) | **PASS** | `frontend/__tests__/bff-security.test.ts` + HTTP E2E |
| Logout invalidates browser session | Clears cookie & subsequent `/api/auth/me` returns `401` | `POST /api/auth/logout` -> `200`, follow-up `/api/auth/me` -> `401` | **PASS** | `PHASE4_HTTP_E2E_SMOKE_PASS` |
| CSRF validation on mutating BFF requests | Rejects `POST`/`PATCH`/`DELETE` missing `X-Memora-CSRF: 1` with `403` | Returned `403` (`code=csrf_rejected`) | **PASS** | `bff-security.test.ts` + `PHASE4_HTTP_E2E_SMOKE_PASS` |
| SSR protected route gate (`/dashboard`) | Redirects unauthenticated browser to `/login` | Returned `307` -> `/login` | **PASS** | `PHASE4_HTTP_E2E_SMOKE_PASS` |

---

## 2. Project Isolation (User A vs. User B)

| Test Case | Expected Behavior | Actual Behavior | Status | Evidence / Reference |
|---|---|---|---|---|
| User B reads/edits User A's project (`GET`/`PATCH /projects/{id}`) | `403 Forbidden` | Returned `403` | **PASS** | `test_full_cross_user_project_isolation_and_no_secret_exposure` |
| User B lists/adds User A's members | `403 Forbidden` | Returned `403` | **PASS** | Same test (`tests/test_phase4_security_and_isolation.py`) |
| User B inspects/updates User A's agents | `403 Forbidden` | Returned `403` | **PASS** | Same test |
| User B reads User A's sessions, attempts, handoffs | `403 Forbidden` | Returned `403` across all 5 endpoints | **PASS** | Same test |
| User B accesses User A's Geniffy memory (`/briefing`, `/context`, `/correct`) | `403 Forbidden` | Returned `403` | **PASS** | Same test |
| User B reads User A's evaluations or audit events | `403 Forbidden` | Returned `403` | **PASS** | Same test |
| Cross-project `session_id` injected into `POST /evaluations` | Rejected (`404 Session not found in this project`) | Returned `404` | **PASS** | Same test |

---

## 3. Secret Handling & Request Integrity

| Test Case | Expected Behavior | Actual Behavior | Status | Evidence / Reference |
|---|---|---|---|---|
| `GENIFFY_API_KEY` and `MEMORA_AUTH_SECRET` never appear in API responses | Absent from JSON responses | Verified absent in `proj`, `briefing`, `eval`, `list` payloads | **PASS** | `tests/test_phase4_security_and_isolation.py` |
| Server credentials absent from built client JS bundles | Zero matches for `gnf_live_`, `postgresql+psycopg`, `MEMORA_AUTH_SECRET`, `DATABASE_URL`, `MEMORA_API_BASE_URL` | Zero matches in `frontend/.next/static/` | **PASS** | `BUNDLE_SECRET_SCAN_CLEAN` |
| Client attempts to inject arbitrary Geniffy space (`geniffy_space_name` in briefing payload) | Rejected with `422` (`extra="forbid"`) | Returned `422` | **PASS** | `test_secret_rejection_and_space_override_blocking` |
| Pre-write secret blocking (`gnf_live_*`, `sk-*`) on PostgreSQL/Geniffy inputs | Rejected before saving | `422` on attempt endpoint; `SecretContentError` in `MemoraWorkflow` | **PASS** | `test_phase4_security_and_isolation.py` |
| Upstream proxy path allowlist (`/api/memora/[...path]`) | Blocks `/api/memora/api/auth/*` and arbitrary paths (`404`) | Returned `404` | **PASS** | `frontend/__tests__/bff-security.test.ts` |

---

## 4. Untrusted Memory & MCP Boundary

| Test Case | Expected Behavior | Actual Behavior | Status | Evidence / Reference |
|---|---|---|---|---|
| XSS `<script>alert(1)</script>` payload returned in Geniffy memory | Rendered strictly as plain text, zero executable `<script>` DOM nodes | Confirmed via React Testing Library (`document.querySelector("script") === null`) | **PASS** | `frontend/__tests__/memory-explorer.test.tsx` |
| Untrusted memory notice banner displayed | Always present alongside recalled memories | Tested in UI and API (`UNTRUSTED_MEMORY_NOTICE`) | **PASS** | `memory-explorer.test.tsx` & `test_api.py` |
| Missing `GENIFFY_API_KEY` fails closed (API & MCP) | HTTP `503 configuration_error`; CLI/MCP `ConfigurationError` / exit `2` | Confirmed in unit tests, `memora-mcp`, `run_phase4_demo.py --check`, and HTTP smoke (`503`) | **PASS** | `run_phase4_demo.py --check` (`exit 2`), HTTP E2E |
| Mismatched `project_id` in `memora_start_session` | Fails closed (`WorkflowValidationError`), no silent personal-space fallback | Verified in `test_mcp_workflow_fail_closed_and_project_boundary` | **PASS** | `tests/test_phase4_security_and_isolation.py` |
| Live Geniffy space-scoped key & Skills Review isolation | Verified against real Geniffy API | Not run (`GENIFFY_API_KEY` unset) | **BLOCKED** | Awaits live `GENIFFY_API_KEY` |
