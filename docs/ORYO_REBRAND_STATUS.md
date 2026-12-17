# Oryo — Rebranding Status & Compatibility Report

- **Date:** 2026-12-17
- **Final Verdict:** **`COMPLETE`** *(all user-facing UI, API metadata, package descriptions, and documentation rebranded to Oryo; 100% of MCP tools, Python imports, database schemas, REST contracts, and environment variables remain backward-compatible and all automated verification checks pass)*

---

## 1. Rebranding Objective & Identity Transition

- **Previous Identity:** Memora
- **Official Product Identity:** **Oryo** (`Oryo`, `Oryo Dashboard`, `Oryo API`)
- **Pre-Rename Audit Reference:** [`docs/ORYO_REBRAND_AUDIT.md`](ORYO_REBRAND_AUDIT.md)

## 2. Scope of Files Inspected & Modified

- **Files inspected:** `312` non-build repository files (`150` contained case-insensitive `memora` prior to changes: `382 Memora`, `988 memora`, `65 MEMORA`).
- **Existing files modified:** `48` files across `frontend/`, `src/memora/api/`, `tests/`, `config/`, `.claude/`, `.codex/`, `docs/`, and root documentation/manifests (plus `2` new audit/status files: `docs/ORYO_REBRAND_AUDIT.md` and `docs/ORYO_REBRAND_STATUS.md`).

## 3. Frontend Branding Changes

- Updated HTML metadata, title template, and Open Graph tags in `frontend/app/layout.tsx` (`Oryo — Shared Memory Control Plane`) plus per-page titles on `login/page.tsx` (`Sign in | Oryo`) and `register/page.tsx` (`Create account | Oryo`).
- Updated sidebar emblem (`M` -> `O`), brand label, and root breadcrumb in `frontend/components/app-shell.tsx`.
- Updated login/registration card header & headings (`Create Oryo account`, `Sign in to Oryo`) in `frontend/features/auth/auth-form.tsx`.
- Updated copy across `overview-client.tsx`, `evaluations-client.tsx`, `settings-client.tsx`, `team-client.tsx`, and `project-create-client.tsx` (`Oryo Studio1`, `oryo-studio1`).
- Updated user-facing BFF unreachable error copy (`Unable to reach Oryo backend API`) in `frontend/app/api/{auth/login,auth/register,auth/me,memora/[...path]}/route.ts` without changing `/api/memora/*` paths or `memora_session` cookies.
- Added package description in `frontend/package.json` (preserving `"name": "memora-frontend"` so `package-lock.json` stays valid) and rebranded `frontend/README.md`.
- Updated Vitest assertions in `frontend/__tests__/auth-and-api.test.tsx` and `dashboard-workflows.test.tsx`.

## 4. Backend Metadata Changes

- Updated FastAPI `title="Oryo API"` and `description` in `src/memora/api/main.py` and verified `/openapi.json` serves `"Oryo API"` (added regression assertion in `tests/test_api.py`).
- Updated package description in `pyproject.toml` and `"display_name"` in `config/project.example.json`.
- Preserved `HealthResponse.service = "memora-api"` in `src/memora/schemas/common.py` so existing consumers are unaffected.

## 5. Documentation Changes

- Rebranded root `README.md`, `technicaldocumentation.md`, `AGENTS.md`, `CLAUDE.md`, `.claude/README.md`, `.codex/README.md`, `demo/synthetic_pool_app/README.md`, `docs/AGENT_ONBOARDING.md`, `docs/GENIFFY_SETUP.md`, `docs/MCP_INTEGRATION.md`, `docs/PHASE_1_WORKFLOW.md`, `docs/PHASE_3_API_CONTRACT.md`, `docs/PHASE_3_STATUS.md`, `PHASE_3_STATUS.md`, `phase3.md`, `docs/PHASE_4_{DEMO_GUIDE,EVALUATION,SECURITY_AUDIT,SUBMISSION_CHECKLIST,VIDEO_SCRIPT,STATUS}.md`, `PHASE_4_STATUS.md`, and `phase4.md`.
- Added explicit compatibility & historical notes to `README.md`, `technicaldocumentation.md`, `docs/AGENT_ONBOARDING.md`, `docs/PHASE_1_STATUS.md`, and `docs/PHASE_2_STATUS.md` explaining that Oryo was previously developed under the name Memora.

## 6. Preserved Identifiers & Compatibility Status

| Compatibility Layer | Preserved Identifier(s) | Status |
|---|---|---|
| **Python Package & Imports** | `name = "memora"`, `src/memora/**`, `from memora...`, script `memora-mcp` | Preserved & tested (`compileall`, `ruff`, `pytest`) |
| **MCP Server & Tool Names** | `memora_mcp`, `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session` | Preserved & verified (`5` tools registered on `MCPServer`) |
| **Codex & Claude Configs** | `.mcp.json.example`, `.codex/config.toml.example` (`memora` server key, `memora_studio1`) | Preserved cleanly |
| **Environment Variables** | `MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_LOG_LEVEL`, `MEMORA_AUTH_SECRET`, `MEMORA_CORS_ORIGINS`, `MEMORA_API_BASE_URL`, `MEMORA_COOKIE_SECURE`, `GENIFFY_*`, `DATABASE_URL` | Preserved cleanly in `.env.example` & `settings.py` |
| **Database & Migrations** | Tables (`users`, `projects`, ..., `audit_events`), `alembic/versions/0001..0002`, `docker-compose.yml` (`postgres`, `memora`, `memora_pgdata`) | Untouched; upgrade/downgrade tests pass |
| **REST & BFF Proxy Paths** | `/health`, `/api/auth/*`, `/api/projects/*`, `/api/memora/[...path]` | Preserved & verified over live HTTP |

## 7. Regression & Compatibility Verification Results

- `.venv/bin/python -m compileall -q src tests scripts demo alembic` -> **PASS** (exit `0`)
- `.venv/bin/ruff check src tests scripts demo alembic` -> **PASS** (`All checks passed!`)
- `.venv/bin/pytest -v` -> **`68 passed, 1 skipped`** (`test_geniffy_integration.py` skipped: `GENIFFY_API_KEY` unset; DB/API/security tests ran on SQLite + mocked Geniffy)
- `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` -> **`3 passed`**
- Python FastAPI + MCP compatibility check -> `ASGI_TITLE: Oryo API`, `MCP_TOOLS: 5`
- `cd frontend && npm run typecheck && npm run lint && npm run test && npm run build` -> **PASS** (`4` Vitest files, `11` tests passed; `20` Next.js routes compiled)
- Live HTTP smoke (`next start :13002` <-> `uvicorn :18002` on SQLite) -> **`ORYO_REBRAND_HTTP_VERIFIED`** (verified OpenAPI `Oryo API`, `/api/memora/health` `service="memora-api"`, `/login` `"Sign in | Oryo"` & `"Sign in to Oryo"`, registration & authenticated `/dashboard` `200`).

## 8. Remaining `Memora` References Classification

Post-rebrand scan across `frontend/`, `README.md`, `AGENTS.md`, `CLAUDE.md`, `config/`, and active docs confirmed **zero unintentional UI/branding leftovers**. Remaining occurrences fall strictly into:
1. **Intentional compatibility headers/routes/tools:** `X-Memora-CSRF`, `/api/memora/*`, `memora_mcp`, `memora_*`, `MEMORA_*`, `memora_studio1`.
2. **Mock fixture strings in existing tests:** `name: "Memora"` / `"Memora never generates..."` inside `frontend/__tests__/dashboard-workflows.test.tsx`.
3. **Explicit historical/compatibility notices:** Notes clarifying Oryo's earlier name in `README.md`, `technicaldocumentation.md`, `docs/ORYO_REBRAND_AUDIT.md`, and `docs/PHASE_*_STATUS.md`.

## 9. Known Limitations

- Live external execution against PostgreSQL 16 Docker container and live Geniffy `memora_studio1` still depends on starting Docker Desktop and setting `GENIFFY_API_KEY` in `.env` (unchanged from Phase 4).
