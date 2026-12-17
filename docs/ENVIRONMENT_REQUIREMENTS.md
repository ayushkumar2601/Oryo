# Oryo — Complete Environment Variable & External Dependency Inventory

> **Scope:** Audit-verified inventory of every environment variable, configuration file, runtime, external service, and dependency traced directly from Oryo source code (`src/memora/`, `frontend/`, `alembic/`, `scripts/`, `docker-compose.yml`, `.mcp.json.example`, `.codex/config.toml.example`).
> **Product Identity Note:** Oryo was previously developed under the name Memora. Legacy compatibility package/env identifiers (`memora`, `MEMORA_*`) remain in use to avoid breaking existing configurations.

---

## 1. Environment Variable Master Inventory

| Variable | Required? | Purpose | Used By | Where to Get It | Example Format | Secret? | Tests Depending On It |
|---|---|---|---|---|---|---|---|
| `GENIFFY_API_KEY` | **Required** for MCP & live memory (`MemoraSettings`); Optional at backend boot (`BackendSettings`, fails closed with HTTP `503` on memory routes) | Authenticates SDK and MCP requests to Geniffy | `MemoraSettings`, `BackendSettings` ([settings.py](file:///Users/ayush/Desktop/oryo/src/memora/config/settings.py)), `memora.mcp.server`, `GeniffyClientWrapper`, `GeniffyMCPClient`, `scripts/check_environment.py`, `scripts/verify_geniffy.py`, `scripts/run_demo_workflow.py`, `scripts/run_phase4_demo.py`, `.mcp.json.example`, `.codex/config.toml.example` | Geniffy dashboard (`https://geniffy.com/app/keys`) or `POST https://api.geniffy.com/v1/keys` for a space-scoped key | `gnf_live_example_space_scoped_key` | **Yes** (never expose to browser) | `test_geniffy_integration.py` (live); unit tests mock SDK / test missing-key fail-closed behavior |
| `GENIFFY_PROJECT_SPACE` | Optional (default: `memora_studio1`) | Shared Geniffy space isolated from personal memory | `MemoraSettings`, `BackendSettings`, `GeniffyClientWrapper`, `.mcp.json.example`, `.codex/config.toml.example` | Choose project space identifier (default `memora_studio1`; 1–128 chars `[A-Za-z0-9._@+-]`) | `memora_studio1` | No | `test_settings.py`, `test_api.py`, `test_phase4_security_and_isolation.py`, live scripts |
| `GENIFFY_REGION` | Optional (default: `in`) | Selects default Geniffy API region endpoint (`in` -> `https://api.geniffy.com`, `eu` -> `https://eu.api.geniffy.com`) | `MemoraSettings`, `BackendSettings`, `GeniffyClientWrapper` | Match the region where your Geniffy account was created (`in` or `eu`) | `in` | No | `test_settings.py` |
| `GENIFFY_BASE_URL` | Optional (default: `None` -> resolved from `GENIFFY_REGION`) | Overrides regional Geniffy REST API base URL | `MemoraSettings`, `BackendSettings`, `GeniffyClientWrapper` | Set only for custom gateway/staging endpoints; omit for normal use | `https://api.geniffy.com` | No | `test_settings.py` |
| `GENIFFY_MCP_URL` | Optional (default: `https://api.geniffy.com/mcp`) | Remote Geniffy Streamable HTTP MCP endpoint | `MemoraSettings`, `BackendSettings`, `GeniffyMCPClient`, `scripts/verify_geniffy.py` | Official Geniffy MCP endpoint (`https://docs.geniffy.com/mcp`) | `https://api.geniffy.com/mcp` | No | `test_geniffy_client.py` (mocked), `scripts/verify_geniffy.py` (live) |
| `GENIFFY_TIMEOUT_SECONDS` | Optional (default: `60.0`, `>0.0` and `<=300.0`) | HTTP request timeout for Geniffy SDK and MCP calls | `MemoraSettings`, `BackendSettings`, `GeniffyClientWrapper`, `GeniffyMCPClient` | Local tuning | `60.0` | No | `test_settings.py` |
| `GENIFFY_MAX_RETRIES` | Optional (default: `2`, `0..5`) | Automatic SDK retry count on transient Geniffy errors | `MemoraSettings`, `BackendSettings`, `GeniffyClientWrapper` | Local tuning | `2` | No | `test_settings.py` |
| `MEMORA_PROJECT_ID` | Optional (default: `memora_studio1`) | Default logical project label sent with MCP/CLI workflows & briefings | `MemoraSettings`, `memora.mcp.server`, `GeniffyClientWrapper`, `GeniffyMemory`, `.mcp.json.example`, `.codex/config.toml.example` (Note: NOT defined on `BackendSettings`) | Match project identifier (`memora_studio1`) | `memora_studio1` | No | `test_settings.py`, `test_workflows.py`, `test_mcp_server.py`, `test_geniffy_integration.py` |
| `MEMORA_ENV` | Optional (default: `development`) | Controls FastAPI runtime mode (`development`, `staging`, `production`, `test`) and enforces strict `MEMORA_AUTH_SECRET` rules in `staging`/`production` | `BackendSettings` ([settings.py](file:///Users/ayush/Desktop/oryo/src/memora/config/settings.py#L188-L190)) | Local/deployment setting | `development` | No | `test_api.py`, `test_phase4_security_and_isolation.py` |
| `MEMORA_LOG_LEVEL` | Optional (default: `INFO`) | Sets Python stderr logging verbosity | `MemoraSettings`, `BackendSettings`, `memora.mcp.server`, `memora.api.main` | Local tuning (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` | No | Implicit in `settings.py` |
| `DATABASE_URL` | Optional locally (default: `postgresql+psycopg://memora:memora@localhost:5432/memora`); **Required** for PostgreSQL/Alembic | SQLAlchemy connection string for PostgreSQL metadata store | `BackendSettings`, `memora.db.session`, `alembic/env.py` | Local Docker Postgres credentials or managed PostgreSQL instance | `postgresql+psycopg://memora:memora@localhost:5432/memora` | **Yes** (contains DB password) | `test_db_models.py` uses temp SQLite URL; live Postgres + `alembic upgrade head` depend on real DB |
| `DB_POOL_SIZE` | Optional (default: `5`, `1..50`) | SQLAlchemy connection pool size (non-SQLite engines) | `BackendSettings`, `memora.db.session` | Local tuning | `5` | No | Tested with defaults in unit tests |
| `DB_MAX_OVERFLOW` | Optional (default: `10`, `0..100`) | SQLAlchemy overflow connection limit | `BackendSettings`, `memora.db.session` | Local tuning | `10` | No | Tested with defaults in unit tests |
| `DB_ECHO` | Optional (default: `false`) | Enables SQLAlchemy SQL query echoing | `BackendSettings`, `memora.db.session` | Local debugging only | `false` | No | Tested with defaults in unit tests |
| `MEMORA_AUTH_SECRET` | **Required** in `staging`/`production` (`>=32` chars); Optional in `development`/`test` (min `16` chars if set; otherwise ephemeral per-process secret generated) | Signs & verifies HS256 JWT user session tokens | `BackendSettings` ([settings.py](file:///Users/ayush/Desktop/oryo/src/memora/config/settings.py#L241-L265)), `memora.api.routers.auth`, `memora.api.dependencies` | Generate locally (`openssl rand -hex 32` or `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`) | `<64-hex-or-43+-char-urlsafe-secret>` | **Yes** (never expose to browser) | `test_api.py`, `test_phase4_security_and_isolation.py` |
| `MEMORA_ACCESS_TOKEN_TTL_MINUTES` | Optional (default: `120`, `5..1440`) | JWT lifetime in minutes | `BackendSettings`, `memora.api.routers.auth` | Local policy | `120` | No | Implicit in `test_api.py` |
| `MEMORA_CORS_ORIGINS` | Optional (default: `["http://localhost:3000","http://127.0.0.1:3000"]`) | Allowed browser origins for FastAPI CORS middleware | `BackendSettings`, `memora.api.main` | Set to frontend origin(s) JSON array | `["http://localhost:3000","http://127.0.0.1:3000"]` | No | `test_api.py` |
| `MEMORA_API_BASE_URL` | Optional (default fallback: `NEXT_PUBLIC_API_BASE_URL` or `http://127.0.0.1:8000`) | Server-side FastAPI URL used by Next.js BFF routes (`/api/auth/*`, `/api/memora/*`) | Next.js server routes via `getBackendBaseUrl()` ([session.ts](file:///Users/ayush/Desktop/oryo/frontend/lib/auth/session.ts#L6-L12)) | Match running FastAPI listen URL | `http://127.0.0.1:8000` | No | Frontend Vitest tests mock/override as needed; live BFF depends on it |
| `NEXT_PUBLIC_API_BASE_URL` | Optional (default fallback: `http://127.0.0.1:8000`) | Client/BFF fallback FastAPI URL when `MEMORA_API_BASE_URL` is unset (safe for client bundle, contains no secret) | Next.js `getBackendBaseUrl()` ([session.ts](file:///Users/ayush/Desktop/oryo/frontend/lib/auth/session.ts#L9)) | Match FastAPI origin | `http://localhost:8000` | No | Live dashboard BFF if `MEMORA_API_BASE_URL` is unset |
| `MEMORA_COOKIE_SECURE` | Optional (default: inferred from `x-forwarded-proto` or `https:` protocol; force-enabled when `"true"`) | Forces `Secure` flag on `memora_session` `HttpOnly` cookie | Next.js BFF `isSecureRequest()` ([session.ts](file:///Users/ayush/Desktop/oryo/frontend/lib/auth/session.ts#L19-L31)) | Set `"true"` behind HTTPS/TLS in production; keep unset or `"false"` on plain `http://localhost:3000` | `false` | No | **Note:** Currently missing from `.env.example`! |
| `POSTGRES_USER` | Optional for Docker Compose (default: `memora`) | PostgreSQL superuser/app username created in `memora-postgres` container | [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml) | Match `DATABASE_URL` user | `memora` | No (user ID) | Live PostgreSQL Docker testing |
| `POSTGRES_PASSWORD` | Optional for Docker Compose (default: `memora`) | PostgreSQL password initialized inside `memora-postgres` container | [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml) | Local dev value or generated password matching `DATABASE_URL` | `<local-db-password>` | **Yes** | Live PostgreSQL Docker testing |
| `POSTGRES_DB` | Optional for Docker Compose (default: `memora`) | PostgreSQL initial database name created in `memora-postgres` container | [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml) | Match `DATABASE_URL` database name | `memora` | No | Live PostgreSQL Docker testing |
| `ADMIN_GENIFFY_API_KEY` | **Manual Admin Only** (NOT read by Oryo runtime code) | Account-level Geniffy admin key used in shell `curl` commands to mint/revoke space-scoped teammate keys via `POST /v1/keys` | Shell operator instruction only (emitted by `build_scoped_key_instructions()` in [project.py](file:///Users/ayush/Desktop/oryo/src/memora/services/project.py#L35) and [GENIFFY_SETUP.md](file:///Users/ayush/Desktop/oryo/docs/GENIFFY_SETUP.md)) | Geniffy Dashboard -> `https://geniffy.com/app/keys` | `gnf_live_account_admin_key` | **Yes** (never commit or share with agents) | None (operator tool only) |

---

## 2. File Location Matrix & Browser Exposure Rules

| File / Environment Scope | Variables Stored / Loaded | Safe to Expose to Browser? |
|---|---|---|
| Root `.env` (gitignored, read by Python `pydantic-settings`) | `GENIFFY_API_KEY`, `GENIFFY_PROJECT_SPACE`, `GENIFFY_REGION`, `GENIFFY_BASE_URL`, `GENIFFY_MCP_URL`, `GENIFFY_TIMEOUT_SECONDS`, `GENIFFY_MAX_RETRIES`, `MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_LOG_LEVEL`, `DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_ECHO`, `MEMORA_AUTH_SECRET`, `MEMORA_ACCESS_TOKEN_TTL_MINUTES`, `MEMORA_CORS_ORIGINS`, plus `POSTGRES_*` if using Docker Compose with `.env` | **NO** — Root `.env` contains `GENIFFY_API_KEY`, `DATABASE_URL`, and `MEMORA_AUTH_SECRET`. Never expose to Next.js client bundles or browser responses. |
| `frontend/.env.local` (gitignored by `.env.*`, read by Next.js server & `NEXT_PUBLIC_*` bundler) | `MEMORA_API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL`, `MEMORA_COOKIE_SECURE` | Only `NEXT_PUBLIC_API_BASE_URL` is bundled into browser JS (`MEMORA_API_BASE_URL` and `MEMORA_COOKIE_SECURE` stay server-side in Next.js Node runtime). **NEVER** place `GENIFFY_API_KEY`, `MEMORA_AUTH_SECRET`, or LLM keys in `frontend/.env.local`. |
| Shell Environment for MCP Agents (`.mcp.json`, `.codex/config.toml`) | `GENIFFY_API_KEY` (space-scoped key for `memora_studio1`), `GENIFFY_PROJECT_SPACE`, `MEMORA_PROJECT_ID`, plus optional agent CLI provider vars (`ANTHROPIC_API_KEY` or `OPENAI_API_KEY` only if not using OAuth subscription login) | **NO** — Runs purely in local terminal / MCP stdio child process. |

---

## 3. External Dependencies Inventory

### A. Geniffy (Sole Persistent Shared Memory Provider)
- **Role in Oryo:** Persistent semantic memory store across sessions and coding agents (`geniffy==0.8.0` Python SDK + Streamable HTTP MCP at `https://api.geniffy.com/mcp`).
- **Account & Space:** Account created at `https://geniffy.com/app?signup=1`. Shared space configured throughout Oryo is **`memora_studio1`** (per-project isolated spaces created via the dashboard use `team_<slug>` or custom validated names).
- **Keys & Permissions:**
  1. **Account-level admin key (`ADMIN_GENIFFY_API_KEY`):** Generated at `https://geniffy.com/app/keys`. Used **only** by the project owner to create/revoke teammate space-scoped keys (`POST https://api.geniffy.com/v1/keys`). Never put this key into `.mcp.json` or agent shells.
  2. **Space-scoped teammate/agent keys (`GENIFFY_API_KEY`):** Minted via `POST https://api.geniffy.com/v1/keys` with `{"space": "memora_studio1", "name": "...", "expires_at": "..."}`. Restricted exclusively to `memora_studio1` (`GET /v1/me` returns `"limited": true`).
- **Skills Review Setting:** Per [GENIFFY_SETUP.md](file:///Users/ayush/Desktop/oryo/docs/GENIFFY_SETUP.md), visit `https://geniffy.com/app/skills/review`, select `memora_studio1`, and enable **"Approve everything first"** (`review_first`) for governance; note that unapproved drafted skills/lessons are held until human review.
- **Verification Flow:** `scripts/verify_geniffy.py` tests `GET /v1/me`, Streamable HTTP MCP `initialize` + `tools/list`, `briefing_full`, `memories.add` + `sources.wait`, `GET /v1/review` + `GET /v1/findings`, independent search (`SDK` + `MCP`), and `memories.correct`.

### B. LLM Providers Audit (Codebase Reality Check)
A repository-wide dependency and import audit (`pyproject.toml`, `frontend/package.json`, `src/memora/`, `frontend/`, `scripts/`) confirms:
- **OpenAI SDK (`openai`):** **Not used** in Oryo backend, MCP server, or frontend. Required **only** externally if you run **Codex CLI** with `OPENAI_API_KEY` pay-as-you-go billing instead of a ChatGPT subscription login.
- **Anthropic SDK (`anthropic`):** **Not used** in Oryo backend, MCP server, or frontend. Required **only** externally if you run **Claude Code CLI** with `ANTHROPIC_API_KEY` pay-as-you-go billing instead of a Claude Pro/Max subscription login.
- **Google Gemini, Groq, Ollama, OpenRouter, AWS Bedrock:** **Not used anywhere** in Oryo source code or dependencies. Do **not** purchase or configure keys for any of these providers for Oryo.

### C. Coding Agent CLIs (Level 3 Multi-Agent Testing Only)
1. **Claude Code CLI (`claude`):**
   - **Current Machine Status:** **Installed** (`/Users/ayush/.local/bin/claude`, version `2.1.181` observed).
   - **Authentication Options:** Claude Pro/Max/Ultra/Team OAuth subscription login (`claude` interactive login) **or** `ANTHROPIC_API_KEY` (`platform.claude.com` PAYG billing). **Precedence rule:** Leaving `ANTHROPIC_API_KEY` exported overrides Pro/Max subscription billing and bills API credits.
   - **MCP Config File:** Project-root `.mcp.json` (template: [`.mcp.json.example`](file:///Users/ayush/Desktop/oryo/.mcp.json.example), gitignored) launching `${PWD}/.venv/bin/python -m memora.mcp.server`.
   - **Tool Verification:** Run `/mcp` inside Claude Code or `claude mcp list` to verify `memora` is connected and exposes the 5 compatibility tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`).
2. **OpenAI Codex CLI (`codex`):**
   - **Current Machine Status:** **Not installed** (`not found in PATH`). Must be installed (`npm install -g @openai/codex` or official installer) to perform live Codex CLI tests.
   - **Authentication Options:** ChatGPT Plus/Pro/Team/Enterprise OAuth subscription login **or** `OPENAI_API_KEY` / `CODEX_API_KEY` (`platform.openai.com` PAYG billing). Consumer ChatGPT subscriptions and API Platform credits are separate billing ecosystems.
   - **MCP Config File:** `.codex/config.toml` or `~/.codex/config.toml` (template: [`.codex/config.toml.example`](file:///Users/ayush/Desktop/oryo/.codex/config.toml.example), gitignored) forwarding `env_vars = ["GENIFFY_API_KEY", "GENIFFY_PROJECT_SPACE", "MEMORA_PROJECT_ID"]`.
3. **Antigravity IDE (Current Agent Host):** Optional developer environment; reads project instructions in [AGENTS.md](file:///Users/ayush/Desktop/oryo/AGENTS.md), uses no extra Oryo credentials.

### D. Database & Infrastructure Dependencies

| Component | Required Version / Image | Install Source | Credentials Needed? | Startup Command | Health-Check Command | Mandatory For |
|---|---|---|---|---|---|---|
| Python | `>=3.12` (`.venv` has `3.12.16`) | Installed in `.venv` | No | `source .venv/bin/activate` | `.venv/bin/python --version` | All Python tests, MCP, FastAPI, scripts |
| Node.js & npm | Node `20+` (has `v24.15.0`), npm (`11.12.1`) | Installed locally | No | `cd frontend && npm run dev` | `node -v && npm -v` | Frontend dashboard & Vitest |
| Docker Desktop / Engine | Docker Compose v2 compatible | Docker Desktop (`/usr/local/bin/docker` exists, daemon currently **stopped**) | No (local daemon) | Open Docker Desktop app, then `docker compose up -d postgres` | `docker info && docker compose ps` | Local PostgreSQL container |
| PostgreSQL | `postgres:16-alpine` ([docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml)) | Pulled via `docker compose up -d postgres` | Yes (`POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB`, default `memora`/`memora`/`memora`) | `docker compose up -d postgres` | `docker compose exec postgres pg_isready -U memora -d memora` | Level 1 Live Backend + Alembic + Dashboard |
| Alembic | Installed in `.venv` (`>=1.14.0`) | `.venv/bin/alembic` | Uses `DATABASE_URL` | `.venv/bin/alembic upgrade head` | `.venv/bin/alembic current` | Initializing Postgres schema (`0001_initial_schema` -> `0002_evaluation_trial_fields`) |

### E. Optional / Unused Integrations Audited
- **GitHub / GitHub OAuth / OAuth Providers / Email / SMTP / Sentry / PostHog / OpenTelemetry / Vercel / Playwright:** No GitHub OAuth, email/SMTP, analytics, or error-tracking integrations exist in Oryo code or `.github/workflows/`. (`Playwright` is optional for automated browser E2E — manual verification in Chrome works without extra install.)

---

## 4. Configuration Drift & Mismatches Found in Repo

1. **Variables read in code/Docker but missing from `.env.example`:**
   - `MEMORA_COOKIE_SECURE` — read by Next.js BFF in [session.ts](file:///Users/ayush/Desktop/oryo/frontend/lib/auth/session.ts#L20), absent from `.env.example`.
   - `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — interpolated by [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml), absent from `.env.example` (rely on `memora` defaults unless added).
2. **Missing `frontend/.env.example` & Root `.env` split:**
   - Next.js only auto-loads `frontend/.env.local` (or `frontend/.env`) when run from `frontend/`, **not** the repository root `.env`. Currently `frontend/.env.example` and `frontend/.env.local` do not exist. Developers setting custom `MEMORA_API_BASE_URL` or `MEMORA_COOKIE_SECURE` in root `.env` must export them into the shell or copy them into `frontend/.env.local`.
3. **Ephemeral `MEMORA_AUTH_SECRET` fallback in development:**
   - Leaving `MEMORA_AUTH_SECRET` blank in `.env` causes `BackendSettings` to generate a new random secret per Python process startup. Every `uvicorn --reload` restart or worker reload immediately invalidates active browser login cookies (`memora_session`) unless `MEMORA_AUTH_SECRET` (`>=32` chars) is explicitly set in `.env`.
4. **Preflight Script Model Attribute Mismatch (`scripts/run_phase4_demo.py`):**
   - `run_preflight()` ([run_phase4_demo.py](file:///Users/ayush/Desktop/oryo/scripts/run_phase4_demo.py#L89-L94)) references `auth.user_id`, `review.available`, and `review.pending_count`, whereas [client.py](file:///Users/ayush/Desktop/oryo/src/memora/integrations/geniffy/client.py#L36-L55) defines `AuthStatus` (`account_name`, `key_name`, no `user_id`) and `SkillsReviewStatus` (`review_first`, `waiting_lessons`, `draft_lessons`, `open_findings`, no `available`/`pending_count`). Running `scripts/run_phase4_demo.py --check` with a live `GENIFFY_API_KEY` will hit `AttributeError` unless checked/patched after audit sign-off (whereas `scripts/verify_geniffy.py` and `scripts/run_demo_workflow.py` use the matching fields).
5. **Rebranding Compatibility Note (`MEMORA_*` vs `ORYO_*`):**
   - All Python & Next.js configuration keys intentionally retain `MEMORA_*` names (`MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_AUTH_SECRET`, `MEMORA_API_BASE_URL`, `MEMORA_COOKIE_SECURE`); no `ORYO_*` environment variables exist yet.
