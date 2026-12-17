# Oryo — Security & Isolation Audit Report

- **Audit Date:** 2026-12-17
- **Regression Suites:** [`tests/test_security_audit.py`](file:///Users/ayush/Desktop/oryo/tests/test_security_audit.py), [`tests/test_phase4_security_and_isolation.py`](file:///Users/ayush/Desktop/oryo/tests/test_phase4_security_and_isolation.py), [`frontend/__tests__/bff-security.test.ts`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/bff-security.test.ts), [`frontend/__tests__/security-and-coverage.test.ts`](file:///Users/ayush/Desktop/oryo/frontend/__tests__/security-and-coverage.test.ts)

---

## 1. Security Audit Matrix

| Control Area | Verification Method & Evidence | Finding / Severity | Current Status |
|---|---|---|---|
| **Password Hashing** | Verified salted `Argon2id` (`$argon2id$`) hashes and `verify_password()` in [`test_security_audit.py`](file:///Users/ayush/Desktop/oryo/tests/test_security_audit.py) | None | **PASS** |
| **JWT Signing & Validation** | Verified HS256 enforcement; rejected `alg="none"`, tampered signatures, expired tokens, wrong secrets, and non-UUID `sub` claims with `401` | None | **PASS** |
| **Project RBAC & Cross-User Isolation** | Tested owner vs `member` vs outsider (`403` on non-member access across projects, agents, sessions, attempts, handoffs, memory, evaluations, audit-events; `403` for member on owner-only `PATCH /projects/{id}`, `POST/PATCH /members`) | None | **PASS** |
| **Cross-Project Geniffy Isolation** | Verified `ApplicationMemoryService.space_for()` derives space strictly from server-side `project.geniffy_space_name`; rejects client space overrides; live scoped key returned `limited: true` | None | **PASS** |
| **MCP Boundary Enforcement** | Verified `memora_start_session` blocks unauthorized `project_id` over real stdio JSON-RPC (`is_error=True`); closed sessions block subsequent writes | None | **PASS** |
| **SQL Injection Exposure** | Sent `'; DROP TABLE projects; --` and `' OR 1=1 --` payloads via API against SQLAlchemy parameterized ORM & Postgres/SQLite; verified tables intact | None | **PASS** |
| **Frontend Untrusted Memory & XSS** | Verified `<script>`/`<img>` payloads in Geniffy memories carry `UNTRUSTED_CONTEXT_ONLY`, render strictly as React plain text (`memory-explorer.test.tsx`), and never run HTML/markdown script injection | None | **PASS** |
| **BFF Auth Cookie & CSRF** | Verified JWT lives exclusively in `HttpOnly`, `SameSite=Lax` cookie (`memora_session`, absent from `localStorage` & JSON body), `X-Memora-CSRF: 1` + same-host `Origin` enforced (`403`), logout clears cookie (`401`) | None | **PASS** |
| **BFF Path Traversal (FIXED)** | Found `isAllowedUpstreamPath` allowed `["api","projects","..","auth","login"]` to resolve upstream to `/api/auth/login` (**MEDIUM**); patched [route.ts](file:///Users/ayush/Desktop/oryo/frontend/app/api/memora/%5B...path%5D/route.ts) to reject `.`, `..`, `/`, `\\` + added regression test | **MEDIUM** -> **FIXED** | **PASS** |
| **CORS & Security Headers** | Verified allowlisted origin (`http://localhost:3000`) allowed, unknown origin (`https://attacker.example.com`) omitted, `X-Content-Type-Options: nosniff` + `X-Request-ID` emitted | None | **PASS** |
| **Secret Leakage & Redaction (ENHANCED)** | Found `redact_secrets` masked Geniffy/Bearer/OpenAI/AWS tokens but left `postgresql+psycopg://user:pass@...` passwords visible (**LOW**); added URI userinfo redaction in [logging.py](file:///Users/ayush/Desktop/oryo/src/memora/utils/logging.py) | **LOW** -> **FIXED** | **PASS** |
| **Secret Persistence Gate** | Verified `assert_no_secrets` rejects `gnf_live_*`, `sk-*`, `AKIA*`, PEM keys, and `password=...` across REST (`422`), MCP (`is_error=True`), and `GeniffyMemory.remember()` | None | **PASS** |
| **Client Bundle & Git Hygiene** | Scanned `frontend/.next/static/` (`BUNDLE_SECRET_SCAN_CLEAN`); verified `.env`, `frontend/.env*`, `.kiro/settings/mcp.json`, `.agents/plugins/*/mcp_config.json` gitignored | None | **PASS** |

---

## 2. Open Governance & Operational Security Reminders

1. **Geniffy Admin Key Rotation (HIGH — User Action):** The user shared an account-level admin key in chat earlier in the session; revoke/rotate that admin key in `https://geniffy.com/app/keys` (the space-scoped key inside `.env` is separate and limited to `memora_studio1`).
2. **Geniffy Skills Review Toggle (MEDIUM — User Action):** `review_first` is currently `false` on `memora_studio1`; enable **"Approve before agents use them"** at `https://geniffy.com/app/skills/review`.
3. **Production Secret Rule:** Remember to set `MEMORA_AUTH_SECRET` (`>=32` chars) and `MEMORA_COOKIE_SECURE=true` (behind HTTPS) before any remote deployment.
