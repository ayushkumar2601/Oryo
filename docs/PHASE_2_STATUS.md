# Memora — Phase 2 Status Report (Backend API & Metadata Persistence)

> *Historical Note: Oryo was previously developed under the name Memora. Legacy technical identifiers (`memora`, `memora_mcp`, `memora_*`, `MEMORA_*`) are retained where required for backward compatibility.*

**Date:** 2026-12-17  
**Project:** Oryo (fka Memora) — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026 · PS-05)  
**Phase:** Phase 2 — FastAPI Backend, PostgreSQL Metadata, Auth & Centralized Memory Service

---

## 1. Executive Summary

- **Status:** **Code & Unit/API/Migration Tests Complete; Live PostgreSQL & Live Geniffy Verification Pending**
- **Summary:** Implemented the FastAPI REST API (`src/memora/api/`), SQLAlchemy 2.x PostgreSQL metadata models (`src/memora/db/models/`), Alembic initial migration (`alembic/versions/0001_initial_schema.py`), Argon2 + HS256 JWT authentication & project-isolation RBAC (`src/memora/auth/`), centralized `ApplicationMemoryService` (`src/memora/services/memory.py`), domain services (`src/memora/services/`), and `docker-compose.yml`.
- **Coexistence:** The Phase 1 local stdio MCP server (`memora-mcp` / `MemoraWorkflow`) and Phase 0 Geniffy integration layer remain intact and coexist cleanly with the FastAPI backend.

---

## 2. Implemented Architecture

```text
                  Memora
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
     FastAPI API          Local MCP
   (memora.api.main)     (memora-mcp)
          │                   │
          ▼                   ▼
   Domain Services      MemoraWorkflow
  (services/*.py)        (workflows/*.py)
          │                   │
          └─────────┬─────────┘
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
      PostgreSQL            Geniffy
   (SQLAlchemy 2.x)   (GeniffyClientWrapper)
```

- **Database strategy:** Synchronous SQLAlchemy 2.x + `psycopg` 3 (`postgresql+psycopg://...`). Chosen because the official `geniffy==0.8.0` SDK and `GeniffyClientWrapper` are synchronous; FastAPI executes synchronous route handlers in AnyIO's worker threadpool cleanly without mixing sync SDK calls inside async DB sessions or adding extra async DB driver dependencies.

---

## 3. New Files & Modules

- **Configuration & Infrastructure:** `docker-compose.yml`, `alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_initial_schema.py`, `BackendSettings` in `src/memora/config/settings.py`.
- **Database (`src/memora/db/`):** `base.py`, `session.py`, `models/user.py`, `models/project.py`, `models/agent.py`, `models/session.py`, `models/evaluation.py`, `models/audit.py`.
- **Auth (`src/memora/auth/`):** `password.py` (Argon2id via `pwdlib`), `tokens.py` (HS256 JWT via `pyjwt`), `dependencies.py` (`get_current_user`, `require_project_access`, `require_project_owner`, `require_session_access`).
- **Services (`src/memora/services/`):** `memory.py` (`ApplicationMemoryService`), `project.py`, `agent.py`, `session.py`, `evaluation.py`, `audit.py`.
- **Schemas (`src/memora/schemas/`):** `common.py`, `auth.py`, `project.py`, `agent.py`, `session.py`, `memory.py`, `evaluation.py`.
- **FastAPI (`src/memora/api/`):** `main.py`, `dependencies.py`, `middleware/request_context.py`, `routers/{health,auth,projects,members,agents,sessions,attempts,handoffs,memory,evaluations}.py`.
- **Tests:** `tests/test_db_models.py`, `tests/test_memory_service.py`, `tests/test_api.py`.

---

## 4. Database Schema

9 tables created in `0001_initial_schema`:
- `users` (`id`, `email` unique, `display_name`, `password_hash`, `is_active`, `created_at`)
- `projects` (`id`, `owner_id` FK, `name`, `slug` unique, `description`, `repository_url`, `default_branch`, `stack`, `geniffy_space_name` unique, `created_at`, `updated_at`)
- `project_members` (`id`, `project_id` FK, `user_id` FK nullable, `teammate_identity`, `role`, `key_setup_status`, `created_at`; unique `(project_id, teammate_identity)`)
- `agents` (`id`, `project_id` FK, `member_id` FK nullable, `provider`, `display_name`, `connection_status`, `last_seen_at`, `created_at`)
- `sessions` (`id`, `project_id` FK, `agent_id` FK nullable, `task_title`, `task_description`, `memory_mode`, `started_at`, `ended_at`, `status`, `briefing_requested`, `briefing_status`, `summary`)
- `attempts` (`id`, `session_id` FK, `approach`, `reason`, `outcome`, `evidence`, `created_at`)
- `handoffs` (`id`, `session_id` FK unique, `done` JSON/JSONB, `next` JSON/JSONB, `broken` JSON/JSONB, `created_at`)
- `evaluation_runs` (`id`, `project_id` FK, `task_label`, `memory_mode`, `agent_provider`, `elapsed_seconds`, `steps_count`, `failed_attempts_count`, `token_count`, `repository_revision`, `methodology_notes`, `created_at`)
- `audit_events` (`id`, `project_id` FK, `actor_label`, `event_type`, `metadata` JSON/JSONB, `created_at`)

---

## 5. API Endpoint Inventory

- **Health:** `GET /health`, `GET /health/ready`
- **Auth:** `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- **Projects:** `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{project_id}`, `PATCH /api/projects/{project_id}`
- **Members:** `POST /api/projects/{project_id}/members`, `GET /api/projects/{project_id}/members`
- **Agents:** `GET /api/projects/{project_id}/agents`, `POST /api/projects/{project_id}/agents`, `PATCH /api/agents/{agent_id}`
- **Sessions:** `POST /api/projects/{project_id}/sessions`, `GET /api/projects/{project_id}/sessions`, `GET /api/sessions/{session_id}`, `PATCH /api/sessions/{session_id}`
- **Attempts:** `POST /api/sessions/{session_id}/attempts`, `GET /api/sessions/{session_id}/attempts`
- **Handoffs:** `POST /api/sessions/{session_id}/handoff`, `GET /api/projects/{project_id}/handoffs`
- **Memory (Geniffy):** `POST /api/projects/{project_id}/memory/briefing`, `GET /api/projects/{project_id}/memory/context`, `POST /api/projects/{project_id}/memory/correct`
- **Evaluations:** `POST /api/projects/{project_id}/evaluations`, `GET /api/projects/{project_id}/evaluations`

---

## 6. Authentication & Authorization

- Local MVP registration/login using Argon2id password hashing (`pwdlib`) and signed HS256 JWT bearer tokens (`pyjwt`), keeping a clean `get_current_user` dependency boundary for future external IdP support.
- `BackendSettings` requires an explicit `MEMORA_AUTH_SECRET` (`>=32` chars) in `production`/`staging` (fails closed on startup).
- All project/session/memory/evaluation endpoints verify `Project` ownership or `ProjectMember` membership; owner-only mutations (`PATCH /api/projects/{id}`, `POST /api/projects/{id}/members`) enforce `role == "owner"`.

---

## 7. Geniffy Integration Approach

- Centralized in `src/memora/services/memory.py` (`ApplicationMemoryService`), reusing `GeniffyClientWrapper.for_space()`, `GeniffyMemory`, `retrieve_briefing()`, `assert_no_secrets()`, and `UNTRUSTED_MEMORY_NOTICE`.
- Resolves `geniffy_space_name` exclusively from the trusted PostgreSQL `Project` row; Pydantic schemas use `extra="forbid"` so request bodies cannot inject arbitrary `space` overrides.
- Fails closed with HTTP `503` (`configuration_error`) when `GENIFFY_API_KEY` is absent.

---

## 8. Security Review

- No Geniffy keys stored in `projects` or `project_members` or returned in HTTP responses.
- `RequestContextMiddleware` attaches `X-Request-ID`, security headers (`nosniff`, `DENY`, `strict-origin-when-cross-origin`), and redacts secrets in logs.
- `AuditEvent` sanitizes sensitive keys (`key`, `token`, `secret`, `password`) and applies `redact_secrets()`.
- Centralized exception handlers prevent stack-trace or secret leakage.

---

## 9. Migration Instructions

```bash
docker compose up -d postgres
.venv/bin/alembic upgrade head
.venv/bin/uvicorn memora.api.main:app --reload
```

---

## 10. Test Results

| Check | Command | Result | Notes |
|---|---|---|---|
| Compilation | `.venv/bin/python -m compileall -q src tests scripts demo alembic` | **PASS** (exit 0) | Clean across all packages & migrations |
| Lint | `.venv/bin/ruff check src tests scripts demo alembic` | **PASS** (`All checks passed!`) | Zero issues |
| Main test suite | `.venv/bin/pytest -v` | **63 passed, 1 skipped** (0 warnings) | Includes Phase 0 (36), Phase 1 + remediation (14), Phase 2 DB/Alembic (2), memory service (4), FastAPI/auth/isolation (7); `test_geniffy_integration.py` skipped (`GENIFFY_API_KEY` unset) |
| Synthetic demo fixture | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` | **3 passed** | Local connection-pool bug & fix |
| ASGI app import | `.venv/bin/python -c "from memora.api.main import app"` | **PASS** | `Memora API` initialized cleanly |
| MCP fail-closed startup | `.venv/bin/memora-mcp` (no key) | **Exit 2** | Fails closed cleanly without key |

---

## 11. Known Limitations & Remaining Manual Actions

- Docker daemon was unavailable in this environment during execution (`docker_daemon=stopped_or_unavailable`), so live PostgreSQL migration execution was tested via SQLite in `test_db_models.py`; live PostgreSQL verification must be run once Docker Desktop / PostgreSQL is started (`docker compose up -d postgres && .venv/bin/alembic upgrade head`).
- Live Geniffy verification (`verify_geniffy.py`, `test_geniffy_integration.py`, `run_demo_workflow.py`, and Codex/Claude Code sessions) remains blocked pending `GENIFFY_API_KEY`.

---

## 12. Phase 3 Readiness

**Ready for Phase 3 (Next.js Dashboard) at the backend code/test level**, once the developer starts local PostgreSQL to run `alembic upgrade head` and supplies `GENIFFY_API_KEY` for live end-to-end verification.
