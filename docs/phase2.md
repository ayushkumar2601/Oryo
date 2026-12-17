# Memora — Phase 2 Implementation Record

**Project:** Memora — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026, PS-05)  
**Phase:** Phase 2 — FastAPI Backend, PostgreSQL Metadata Persistence, Auth & Centralized Memory Service  
**Depends On:** Phase 0 Geniffy Integration Foundation (`phase0.md`) & Phase 1 Core Agent Workflow (`phase1.md`, audited & remediated in `docs/PHASE_1_STATUS.md`)

---

## 1. Objective & Scope

Phase 2 introduces the Memora application backend API and PostgreSQL metadata persistence layer on top of the Phase 0/1 Geniffy foundation, without starting Phase 3 (no Next.js frontend UI):

- Provide a FastAPI HTTP API for users, projects, project members, agents, sessions, attempts, canonical `DONE / NEXT / BROKEN` handoffs, evaluation runs, and Geniffy memory endpoints.
- Persist Memora product metadata and real evaluation observations in PostgreSQL via SQLAlchemy 2.x + Alembic + Psycopg 3, while keeping **Geniffy as the sole persistent shared-memory provider**.
- Enforce Argon2id password hashing, signed HS256 JWT authentication, strict project-isolation RBAC (`owner` vs. `member`), and server-side project-space resolution (`ApplicationMemoryService`).
- Coexist cleanly with the Phase 1 local stdio MCP server (`memora-mcp` / `MemoraWorkflow`).

*(Note: Prior to Phase 2 implementation, the Phase 1 Remediation Gate fixed `P1-AUD-01` through `P1-AUD-04`, including adding `GeniffyClientWrapper.for_space()` so Phase 2 can resolve multiple project spaces without mutating shared client state.)*

---

## 2. Architecture Overview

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

- **Database strategy:** Synchronous SQLAlchemy 2.x + `psycopg` 3 (`postgresql+psycopg://...`) was chosen to match the synchronous `geniffy==0.8.0` SDK cleanly. FastAPI executes sync route handlers in AnyIO's worker threadpool, avoiding mixing sync SDK calls inside async DB sessions or adding extra async database driver dependencies.

---

## 3. Code & Configuration Changes Implemented in Phase 2

### 3.1 Dependencies, Environment, Docker & Migrations

- **`pyproject.toml`**: Added `alembic>=1.14.0`, `email-validator>=2.2.0`, `fastapi>=0.115.0`, `psycopg[binary]>=3.2.0`, `pwdlib[argon2]>=0.2.1`, `pyjwt>=2.10.0`, `sqlalchemy>=2.0.35`, and `uvicorn[standard]>=0.32.0`.
- **`.env.example`**: Added Phase 2 settings (`DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_ECHO`, `MEMORA_AUTH_SECRET`, `MEMORA_ACCESS_TOKEN_TTL_MINUTES`, `MEMORA_CORS_ORIGINS`).
- **`docker-compose.yml`**: Added local `postgres:16-alpine` service (`memora-postgres` on port `5432`) with persistent volume `memora_pgdata` and `pg_isready` healthcheck.
- **`src/memora/config/settings.py` & `src/memora/config/__init__.py`**:
  - Added `BackendSettings` and `load_backend_settings()`:
    - Validates `database_url`, pool settings, CORS origins, and optional `geniffy_api_key`.
    - Requires an explicit `MEMORA_AUTH_SECRET` (`>= 32` chars) in `production`/`staging` (fails closed); generates an ephemeral random secret via `secrets.token_urlsafe(32)` in `development`/`test` if omitted.
    - `to_geniffy_settings(space_name, project_id)` fails closed with `ConfigurationError` if `GENIFFY_API_KEY` is missing when a memory route is called.
- **Alembic (`alembic.ini`, `alembic/env.py`, `alembic/script.py.mako`, `alembic/versions/0001_initial_schema.py`)**:
  - Configured `prepend_sys_path = src` and `path_separator = os` (zero deprecation warnings).
  - Created initial migration `0001_initial_schema` with `upgrade()` and `downgrade()` covering all 9 tables, indexes, foreign keys, and unique constraints.

### 3.2 Database Layer (`src/memora/db/`)

- **`src/memora/db/base.py`**: SQLAlchemy 2.x `DeclarativeBase` with deterministic `MetaData` constraint naming conventions (`pk`, `uq`, `fk`, `ix`, `ck`) and `utc_now()`.
- **`src/memora/db/session.py`**: `create_db_engine()`, `create_engine_from_settings()`, `create_session_factory()`, `check_db_health()` (`SELECT 1`), and transactional `session_scope()` with automatic rollback on errors.
- **`src/memora/db/models/`** (9 tables using `JSON().with_variant(JSONB(), "postgresql")` where structured lists/dicts are stored):
  - **`user.py`**: `User` (`id`, `email` unique indexed, `display_name`, `password_hash`, `is_active`, `created_at`).
  - **`project.py`**:
    - `Project` (`id`, `owner_id` FK, `name`, `slug` unique indexed, `description`, `repository_url`, `default_branch`, `stack`, `geniffy_space_name` unique indexed, `created_at`, `updated_at`). Never stores API keys.
    - `ProjectMember` (`id`, `project_id` FK, `user_id` FK nullable, `teammate_identity`, `role` `owner|member`, `key_setup_status` `pending|configured|revoked`, `created_at`; unique `(project_id, teammate_identity)`). Never stores plaintext keys.
  - **`agent.py`**: `Agent` (`id`, `project_id` FK, `member_id` FK nullable, `provider` `CODEX|CLAUDE_CODE|CURSOR|OPENCODE|OTHER`, `display_name`, `connection_status` defaulting to `registered`, `last_seen_at`, `created_at`).
  - **`session.py`**:
    - `Session` (`id`, `project_id` FK, `agent_id` FK nullable, `task_title`, `task_description`, `memory_mode` `on|off`, `started_at`, `ended_at`, `status` `active|completed|abandoned|failed`, `briefing_requested`, `briefing_status` `pending|retrieved|empty|failed`, `summary`).
    - `Attempt` (`id`, `session_id` FK, `approach`, `reason`, `outcome` `failed|succeeded|inconclusive`, `evidence`, `created_at`).
    - `Handoff` (`id`, `session_id` FK unique -> enforces one canonical handoff per session, `done`, `next`, `broken`, `created_at`).
  - **`evaluation.py`**: `EvaluationRun` (`id`, `project_id` FK, `task_label`, `memory_mode`, `agent_provider`, nullable observed metrics `elapsed_seconds`, `steps_count`, `failed_attempts_count`, `token_count`, `repository_revision`, `methodology_notes`, `created_at`).
  - **`audit.py`**: `AuditEvent` (`id`, `project_id` FK, `actor_label`, `event_type`, `metadata` JSON/JSONB, `created_at`).

### 3.3 Authentication & Authorization (`src/memora/auth/`)

- **`password.py`**: `hash_password()` and `verify_password()` using Argon2id (`pwdlib.PasswordHash.recommended()`).
- **`tokens.py`**: `create_access_token()` and `decode_access_token()` using HS256 JWT (`pyjwt`) with `sub`, `email`, `iat`, `exp`, `jti`. Rejects expired, malformed, or tampered tokens.
- **`dependencies.py`**:
  - `get_db`, `get_backend_settings`, `get_current_user` (Bearer JWT only — never trusts client-supplied user ID headers).
  - `resolve_project_membership()`, `require_project_access()` (404 if missing, 403 if not owner/member), `require_project_owner()` (403 unless `owner`), and `require_session_access()`.

### 3.4 Centralized Memory Service & Domain Services (`src/memora/services/`)

- **`memory.py`**: `ApplicationMemoryService`:
  - `space_for(project)`: Resolves and validates `project.geniffy_space_name` strictly from the trusted PostgreSQL `Project` row.
  - `_memory_for(project)`: Uses `GeniffyClientWrapper.for_space()` so concurrent project requests never mutate shared client state.
  - `recall(project, cue, budget_chars=6000)`: Retrieves task-specific Geniffy briefing with `UNTRUSTED_MEMORY_NOTICE`.
  - `remember(project, content, metadata=None, title=None, wait_for_learning=False)`: Persists verified notes with secret guard.
  - `correct(project, memory_id, corrected_content, reason=None)`: Calls Geniffy correction API within 2000-char limits.
  - `context(project, query=None, limit=12)`: Retrieves supported Geniffy context/memories (`search` or `list_memories`) — never fabricates records from PostgreSQL.
- **`audit.py`**: `record_audit_event()` sanitizing sensitive keys (`key`, `token`, `secret`, `password`) and applying `redact_secrets()`.
- **`project.py`**: Project creation/listing/updating, member addition/listing, slug validation, and `build_scoped_key_instructions()` (explicit Geniffy dashboard/API instructions instead of fake key provisioning).
- **`agent.py`**: Agent registration (defaults to `registered`) and status updates (`last_seen_at` updated on `connected`).
- **`session.py`**: Session creation/listing/updating, attempt recording (`assert_no_secrets` guarded), canonical handoff creation (409 on duplicate handoff, auto-completes active session), and project handoff listing.
- **`evaluation.py`**: Records and filters real observed `EvaluationRun` entries.

### 3.5 Schemas, Middleware & FastAPI Endpoints (`src/memora/schemas/`, `src/memora/api/`)

- **`src/memora/schemas/`**: Strict Pydantic v2 input models (`extra="forbid"`, `str_strip_whitespace=True`) and `from_attributes=True` response models across `common.py` (PEP 695 `PaginatedResponse[T]`, `HealthResponse`, `ReadinessResponse`, `ErrorResponse`), `auth.py`, `project.py`, `agent.py`, `session.py`, `memory.py`, `evaluation.py`.
- **`src/memora/api/middleware/request_context.py`**: Attaches `X-Request-ID`, security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`), and redacted structured request logs.
- **`src/memora/api/main.py`**: `create_app()` and `app` ASGI entrypoint with CORS (`memora_cors_origins`), lifespan cleanup, and centralized exception handlers mapping `ConfigurationError`, `SecretContentError`, `Geniffy*Error`, and `SQLAlchemyError` to structured `ErrorResponse` JSON without leaking secrets or stack traces.
- **`src/memora/api/routers/`** (10 routers):
  - `health.py`: `GET /health`, `GET /health/ready` (returns `503` if DB unreachable)
  - `auth.py`: `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
  - `projects.py`: `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{project_id}`, `PATCH /api/projects/{project_id}`
  - `members.py`: `POST /api/projects/{project_id}/members`, `GET /api/projects/{project_id}/members`
  - `agents.py`: `GET /api/projects/{project_id}/agents`, `POST /api/projects/{project_id}/agents`, `PATCH /api/agents/{agent_id}`
  - `sessions.py`: `POST /api/projects/{project_id}/sessions`, `GET /api/projects/{project_id}/sessions`, `GET /api/sessions/{session_id}`, `PATCH /api/sessions/{session_id}`
  - `attempts.py`: `POST /api/sessions/{session_id}/attempts`, `GET /api/sessions/{session_id}/attempts`
  - `handoffs.py`: `POST /api/sessions/{session_id}/handoff`, `GET /api/projects/{project_id}/handoffs`
  - `memory.py`: `POST /api/projects/{project_id}/memory/briefing`, `GET /api/projects/{project_id}/memory/context`, `POST /api/projects/{project_id}/memory/correct`
  - `evaluations.py`: `POST /api/projects/{project_id}/evaluations`, `GET /api/projects/{project_id}/evaluations`

### 3.6 Documentation

- **`docs/PHASE_2_STATUS.md`**: Comprehensive Phase 2 status, schema, endpoint, security, and verification report.
- **`README.md`** & **`technicaldocumentation.md`**: Updated with Phase 2 architecture, Docker/PostgreSQL setup, Alembic migration commands, FastAPI startup, and verification matrix.

---

## 4. Phase 2 Tests & Verification Results

### 4.1 New Phase 2 Tests Added

- **`tests/test_db_models.py`** (2 tests): Executes real Alembic `upgrade head` and `downgrade base` against temporary SQLite DB, verifies all 9 tables, relationships, unique project slugs, and unique canonical handoffs per session.
- **`tests/test_memory_service.py`** (4 tests): Validates `space_for()`, fail-closed missing `GENIFFY_API_KEY` handling, non-mutating multi-project `.for_space()` isolation, secret rejection, and Geniffy auth error mapping without key leakage.
- **`tests/test_api.py`** (7 tests): Validates `production` fail-closed `MEMORA_AUTH_SECRET`, `/health`, `/health/ready` (`200` and `503` on unreachable DB), auth register/login/me + expired/tampered JWT rejection, project isolation & owner vs. member RBAC, pagination, full CRUD across agents/sessions/attempts/canonical handoffs/evaluations, memory endpoints (`extra="forbid"` rejecting arbitrary `space` overrides, `503` without key), and security headers.

### 4.2 Executed Checks (After Final Phase 2 Code Edit)

| Check | Command | Observed Result |
|---|---|---|
| Bytecode compilation | `.venv/bin/python -m compileall -q src tests scripts demo alembic` | **PASS** (exit 0) |
| Linter | `.venv/bin/ruff check src tests scripts demo alembic` | **PASS** (`All checks passed!`) |
| Full test suite | `.venv/bin/pytest -v` | **63 passed, 1 skipped** (0 warnings; `test_geniffy_integration.py` skipped because `GENIFFY_API_KEY` is unset) |
| Synthetic demo fixture | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` | **3 passed** |
| ASGI app import | `.venv/bin/python -c "from memora.api.main import app; print('ASGI app:', app.title, 'routes:', len(app.routes))"` | **PASS** (`ASGI app: Memora API routes: 14`) |
| Fail-closed MCP startup | `.venv/bin/memora-mcp` (without key) | **Exit 2** (`Memora MCP startup blocked: Invalid Memora configuration: geniffy_api_key: Field required`) |

---

## 5. Remaining Manual Actions Before Phase 3

1. Start Docker Desktop / PostgreSQL and verify migrations against real PostgreSQL:
   ```bash
   docker compose up -d postgres
   .venv/bin/alembic upgrade head
   .venv/bin/uvicorn memora.api.main:app --reload
   ```
2. Supply a space-scoped `GENIFFY_API_KEY` for `memora_studio1` in `.env` and enable **"Approve everything first"** at `https://geniffy.com/app/skills/review`.
3. Run live Geniffy verification (`scripts/verify_geniffy.py`, `tests/test_geniffy_integration.py`, `scripts/run_demo_workflow.py`) and interactive Codex <-> Claude Code sessions.
