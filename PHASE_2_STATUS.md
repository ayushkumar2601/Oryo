# Phase 2 Status — Memora

- **Phase:** Phase 2 (Backend API & PostgreSQL Metadata Persistence)
- **Status:** **Code Complete / Pending Live PostgreSQL & Geniffy Verification**
- **Target Shared Space:** `memora_studio1`
- **Last Verified:** 2026-12-17
- **Detailed Status Report:** [docs/PHASE_2_STATUS.md](docs/PHASE_2_STATUS.md)
- **Implementation Summary:** [phase2.md](phase2.md)

## Checklist

- [x] Phase 2 backend dependencies, settings, and PostgreSQL Compose definition added (`pyproject.toml`, `.env.example`, `docker-compose.yml` with `postgres:16-alpine`, `BackendSettings` / `load_backend_settings`).
- [x] SQLAlchemy 2.x ORM schema and Alembic initial migration implemented (9 tables: `User`, `Project`, `ProjectMember`, `Agent`, `Session`, `Attempt`, `Handoff`, `EvaluationRun`, `AuditEvent`; migration `0001_initial_schema`).
- [x] Authentication & project RBAC implemented (`src/memora/auth/`: Argon2id password hashing, HS256 JWT tokens, owner/member authorization guards).
- [x] Centralized application memory service implemented (`src/memora/services/memory.py`: `ApplicationMemoryService`, using `GeniffyClientWrapper.for_space()` without cross-request state mutation or personal-memory fallback).
- [x] FastAPI application, middleware, schemas, domain services, and 10 routers implemented (`health`, `auth`, `projects`, `members`, `agents`, `sessions`, `attempts`, `handoffs`, `memory`, `evaluations`; `from memora.api.main import app` loads `Memora API`, `14` routes).
- [x] Phase 1 stdio MCP server preserved alongside FastAPI backend (zero regressions across Phase 0/1 unit tests).
- [x] Static checks and full automated test suite verified locally (`compileall` PASS, `ruff check` PASS, `pytest -v` -> `63 passed, 1 skipped` with `0` warnings including `13` new Phase 2 tests; synthetic demo `3 passed`).
- [ ] Live PostgreSQL 16 verification (`docker compose up -d postgres`, `alembic upgrade head` against PostgreSQL) — local Docker daemon stopped/unavailable and `psql`/`postgres` not installed; Phase 2 DB/API tests ran on SQLite.
- [ ] Live Geniffy verification through FastAPI `/api/projects/{project_id}/memory/*` endpoints (`GENIFFY_API_KEY` unset; memory endpoint tests used mocked Geniffy SDK).
- [ ] Live `uvicorn memora.api.main:app` manual end-to-end verification against PostgreSQL + Geniffy.

## Transparency: Verified vs. Mocked vs. Blocked

| Area | What Is Verified | What Remains SQLite, Mocked, or Blocked |
|---|---|---|
| **Database & Migrations** | `tests/test_db_models.py` (`2` tests: Alembic upgrade + ORM FK/slug uniqueness/constraints), `tests/test_api.py` (`7` tests: auth, RBAC, isolation, CRUD, evaluations). | Ran on **SQLite** rather than live PostgreSQL 16 because the local Docker daemon was stopped/unavailable and `psql`/`postgres` binaries are absent. |
| **Memory Service & Routes** | `tests/test_memory_service.py` (`4` tests) + `/api/projects/{id}/memory/*` route integration tests (space resolution, secret guard, error mapping). | Ran with **mocked Geniffy SDK** (`GENIFFY_API_KEY` unset; `tests/test_geniffy_integration.py` skipped). |
| **Test Suite Total** | `pytest -v`: `63 passed, 1 skipped in 2.20s` (0 warnings); `demo/synthetic_pool_app/test_pool_lifecycle.py`: `3 passed`. | Live PostgreSQL + live `uvicorn` + live Geniffy integration not yet executed. |
