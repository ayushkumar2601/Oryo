# Memora — Phase 4 Pre-Implementation Repository & Environment Audit

- **Audit Date:** 2026-12-17
- **Repository Root:** `/Users/ayush/Desktop/oryo`
- **Problem Statement:** Studio1 Buildathon 2026 — PS-05 (Shared Memory for Coding Agents)
- **Target Shared Geniffy Space:** `memora_studio1`

---

## 1. Existing Architecture Summary

- **Phase 0 (`src/memora/integrations/geniffy/`, `src/memora/config/`, `src/memora/core/`, `src/memora/utils/`):** Geniffy Python SDK (`geniffy==0.8.0`) wrapper (`GeniffyClientWrapper`), non-mutating `.for_space()`, task briefing retrieval (`retrieve_briefing`, `UNTRUSTED_MEMORY_NOTICE`), secret-guarded memory read/write/correct ops (`GeniffyMemory`, `assert_no_secrets`), remote MCP probe (`GeniffyMCPClient`), secret-redacting structured stderr logs, and `MemoraSettings` / `BackendSettings`.
- **Phase 1 (`src/memora/workflows/`, `src/memora/mcp/`):** Transport-independent `MemoraWorkflow`, deterministic `DONE / NEXT / BROKEN` handoff persistence, 5 stdio MCP tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`) on `mcp==2.3.0`, `AGENTS.md`/`CLAUDE.md`, `.mcp.json.example`/`.codex/config.toml.example`, and synthetic connection-pool demo (`demo/synthetic_pool_app/`).
- **Phase 2 (`src/memora/db/`, `src/memora/auth/`, `src/memora/services/`, `src/memora/schemas/`, `src/memora/api/`, `alembic/`):** FastAPI application (`memora.api.main:app`, 10 routers, 31 endpoints), 9 SQLAlchemy 2.x PostgreSQL tables + Alembic migration `0001_initial_schema`, Argon2id + HS256 JWT auth & RBAC, centralized `ApplicationMemoryService`, and `docker-compose.yml` (`postgres:16-alpine`).
- **Phase 3 (`frontend/`):** Next.js 16.5.2 App Router dashboard (React 19, TypeScript strict, Tailwind CSS 4, TanStack Query v5, RHF+Zod) with `HttpOnly` `SameSite=Lax` cookie BFF (`/api/auth/*`, CSRF-checked allowlisted `/api/memora/[...path]`), Overview, Projects, Memory Explorer, Sessions/Attempts, Handoffs, Agents, Evaluations, Team, and Settings.

---

## 2. Environment & External Dependency Audit (Observed at Audit Start)

| Dependency / Env Check | Observed State | Notes |
|---|---|---|
| Python Runtime | `Python 3.12.16` (`.venv`) | Present & functional |
| Node / npm | `v24.15.0` / `11.12.1` | Present & functional |
| `.env` file | **Missing** (`False`) | Copy `.env.example` -> `.env` required |
| `.gitignore` excludes `.env` | **True** | Safe |
| `GENIFFY_API_KEY` | **Unset** (`env=False`, `dotenv=False`) | **Blocker** for live Geniffy & cross-agent verification |
| `GENIFFY_PROJECT_SPACE` | Unset (defaults to `memora_studio1`) | Configure explicitly in `.env` |
| `DATABASE_URL` | Unset (defaults to local `memora` Postgres URL) | Needed for live PostgreSQL / Alembic |
| `MEMORA_AUTH_SECRET` | Unset (ephemeral dev secret fallback; required `>=32` chars in prod/staging) | Set explicitly for repeatable sessions |
| Docker Desktop | Binary at `/usr/local/bin/docker`; **daemon stopped/unavailable** | **Blocker** for live PostgreSQL 16 verification |
| `psql` CLI | Not installed on `PATH` | Use `docker compose exec postgres psql` once Docker runs |
| Claude Code CLI | Present (`/Users/ayush/.local/bin/claude`, `2.1.181`) | Needs `.mcp.json` + live `GENIFFY_API_KEY` to test live MCP |
| Codex CLI | **Not found on `PATH`** | Interactive Codex verification requires installing Codex CLI |
| Playwright | **Not installed** | Browser E2E covered via Vitest + live HTTP BFF smoke script unless installed |

---

## 3. Existing Test Coverage & Scripts

- **Backend tests (`tests/`):** 65 collected (`64 passed, 1 skipped` in baseline before Phase 4): `test_api.py`, `test_db_models.py`, `test_geniffy_client.py`, `test_geniffy_integration.py` (skipped when `GENIFFY_API_KEY` unset), `test_mcp_server.py`, `test_memory_operations.py`, `test_memory_service.py`, `test_settings.py`, `test_workflows.py`.
- **Synthetic fixture (`demo/synthetic_pool_app/test_pool_lifecycle.py`):** 3 passing tests modeling connection-pool leak, dead-end pool sizing, and shutdown close fix.
- **Frontend (`frontend/__tests__/`):** 4 files, 11 passing Vitest/RTL tests (`auth-and-api.test.tsx`, `bff-security.test.ts`, `memory-explorer.test.tsx`, `dashboard-workflows.test.tsx`).
- **Existing scripts (`scripts/`):** `check_environment.py`, `verify_geniffy.py`, `run_demo_workflow.py`.

---

## 4. Identified Phase 4 Gaps & Hardening Actions

1. **Evaluation Schema Enrichment (`EvaluationRun`):** Add optional `session_id` (FK -> `sessions.id`, `SET NULL`), `outcome` (`succeeded` / `failed` / `inconclusive`), and `memory_retrieved` (`bool | None`) via Alembic migration `0002_evaluation_trial_fields` so experimental `memory-off` vs `memory-on` trials capture full comparable evidence cleanly.
2. **Phase 4 Repeatable Orchestrator (`scripts/run_phase4_demo.py`):** Provide a structured script supporting `--check` (preflight without simulating), `--run` (real Geniffy Agent A -> end session -> fresh Agent B workflow + optional backend metadata sync), without ever fabricating Geniffy outputs when `GENIFFY_API_KEY` is missing.
3. **Dedicated Security & Isolation Regression Suite (`tests/test_phase4_security_and_isolation.py`):** Systematically verify every Step 6 requirement (auth rejection, cross-user project isolation across every endpoint, no leaked secrets/space overrides, MCP fail-closed behavior).
4. **Submission Readiness Deliverables:** Add `docs/PHASE_4_EVALUATION.md`, `docs/PHASE_4_SECURITY_AUDIT.md`, `docs/PHASE_4_DEMO_GUIDE.md`, `docs/PHASE_4_VIDEO_SCRIPT.md`, `docs/PHASE_4_SUBMISSION_CHECKLIST.md` (referencing feedback form `https://forms.gle/mLqomeCAViCzQPEN7`), `docs/PHASE_4_STATUS.md`, root `PHASE_4_STATUS.md`, `phase4.md`, and update `README.md` + `technicaldocumentation.md`.

---

## 5. Exact System Startup Commands

```bash
# 1. Start PostgreSQL & run migrations (requires Docker Desktop running)
docker compose up -d postgres
.venv/bin/alembic upgrade head

# 2. Start FastAPI backend
.venv/bin/uvicorn memora.api.main:app --reload

# 3. Start Next.js dashboard
cd frontend && npm run dev

# 4. Run Memora local stdio MCP server
.venv/bin/memora-mcp
```
