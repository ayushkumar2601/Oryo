# Oryo — Technical Documentation & Living Implementation Tracker

> **Status:** Living Architecture Bible & Implementation Tracker (Last updated: 2026-12-17)  
> **Project:** Oryo *(previously developed under the name Memora)* — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026 · PS-05)  
> **Repository:** `https://github.com/ayushkumar2601/Oryo.git`  
> **Shared Geniffy Space:** `memora_studio1`  
> **Sole Persistent Memory Provider:** Geniffy (`geniffy>=0.8.0` Python SDK + `https://api.geniffy.com/mcp`)  
> **Compatibility Note:** Legacy technical identifiers (`memora` Python package, `memora_mcp`, `memora_*` MCP tools, `/api/memora/*` BFF proxy, `MEMORA_*` env vars, database schema/migrations) are intentionally retained for backward compatibility.

---

## 0. Document Governance (Mandatory Living-Update Rule)

This file is the **single source of truth (bible)** for Memora's technical design, module contracts, security boundaries, configuration, testing status, and phase progress.

**Every coding agent and developer MUST update `technicaldocumentation.md` after every implementation, refactor, bug fix, or verification run:**
1. Update the **Implementation Tracker (Section 2)** when any phase, milestone, or deliverable changes status.
2. Update the **Module & Symbol Reference (Section 4)** and **MCP / API Contracts (Section 5)** whenever files, classes, functions, schemas, endpoints, or env vars are added, modified, or removed.
3. Update the **Verification Matrix (Section 10)** with exact commands executed and observed results (never claim live/integration passes from mocks).
4. Append a dated entry to the **Living Changelog (Section 12)**.

---

## 1. Executive Overview & Product Alignment

- **Problem Statement:** **PS-05 · Shared Memory for Coding Agents** ([rules.md](rules.md#L148-L180), [prd.md](prd.md)).
- **Core Requirement:** Multiple coding agents (e.g., Codex, Claude Code) share one Geniffy project memory space so that verified fixes, failed approaches, architectural decisions, and `DONE / NEXT / BROKEN` handoffs persist across fresh sessions and tools.
- **Architectural Constraint:** **Geniffy is the sole persistent shared-memory provider.** Memora does not build a competing vector database, embedding pipeline, or memory server. In Phases 0–1, active session state is kept in memory per MCP process; Phase 2 introduces PostgreSQL strictly for Memora product metadata and evaluation records (not as a replacement for Geniffy).

---

## 2. Implementation Tracker (Phase 0 – Phase 4)

Per [prd.md](prd.md#L775-L842), Memora has **5 core MVP phases (Phase 0–4)** plus optional P1/P2 extensions:

| Phase | Scope | Code & Unit Tests | Live Geniffy Verification | Overall Status |
|---|---|---|---|---|
| **Phase 0** | Geniffy integration foundation, config, client wrapper, briefing, memory ops, MCP probe, Phase 0 docs & unit tests | Complete (36 mocked unit tests pass) | **Blocked** (`GENIFFY_API_KEY` not set; Skills Review toggle & Codex <-> Claude Code live run pending) | **Code Complete / Blocked on Live Credentials** ([docs/phase0.md](docs/phase0.md)) |
| **Phase 1** | Core agent workflow (`src/memora/workflows/`), local stdio `memora_mcp` server (`src/memora/mcp/`), 5 `memora_*` tools, `AGENTS.md`/`CLAUDE.md`, synthetic pool bug fixture & demo runner, Phase 1 remediation (`P1-AUD-01`..`P1-AUD-04`) | Complete (50 mocked unit tests + 3 demo fixture tests pass) | **Blocked** (`test_geniffy_integration.py` skipped; `scripts/run_demo_workflow.py` exits `[BLOCKED]`) | **Complete With Limitations** ([docs/PHASE_1_STATUS.md](docs/PHASE_1_STATUS.md)) |
| **Phase 2** | Memora FastAPI backend (`src/memora/api/`), SQLAlchemy 2.x PostgreSQL metadata (`src/memora/db/`), Alembic migration (`0001_initial_schema`), Argon2 + JWT auth & RBAC (`src/memora/auth/`), centralized `ApplicationMemoryService` (`src/memora/services/memory.py`), `docker-compose.yml` | Complete (13 Phase 2 DB/migration/service/API/isolation tests pass against SQLite + mocked Geniffy) | **Pending** (Docker daemon unavailable locally; live PostgreSQL & live Geniffy pending) | **Code Complete / Pending Live DB & Geniffy** ([docs/PHASE_2_STATUS.md](docs/PHASE_2_STATUS.md)) |
| **Phase 3** | Next.js 16 / React 19 / TypeScript dashboard (`frontend/`: Auth BFF, Overview, Projects, Memory Explorer, Sessions & Handoffs, Agents, Evaluations, Team, Settings + 3 API additions) | Complete (`11` Vitest tests, `tsc`, `eslint`, `next build`, live HTTP BFF<->FastAPI E2E smoke pass) | **Blocked** (`GENIFFY_API_KEY` unset; fail-closed `503` verified over HTTP; Docker/PostgreSQL runtime pending) | **Complete With Limitations** ([docs/PHASE_3_STATUS.md](docs/PHASE_3_STATUS.md)) |
| **Phase 4** | Demo hardening, evaluation trial fields (`0002`), security/isolation suite (`test_phase4_security_and_isolation.py`), repeatable `run_phase4_demo.py`, demo/video/submission docs | Complete locally (`68` pytest passed, `11` Vitest passed, HTTP E2E smoke pass, bundle scan clean) | **Blocked** (`GENIFFY_API_KEY` unset; Docker PostgreSQL stopped; video & form pending user) | **Blocked on Live Credentials & Docker** ([docs/PHASE_4_STATUS.md](docs/PHASE_4_STATUS.md)) |

---

## 3. Current System Architecture (Phase 0 – Phase 3)

```text
Web Browser (Next.js 16 Dashboard — frontend/)
  │  same-origin fetch + X-Memora-CSRF: 1
  ▼
Next.js BFF (/api/auth/*, /api/memora/[...path])
  │  HttpOnly SameSite=Lax cookie (`memora_session`) -> Authorization: Bearer
  ▼
FastAPI Backend (src/memora/api/main.py — 10 routers, 31 endpoints)
  ├── SQLAlchemy 2.x + PostgreSQL / Alembic Metadata (9 tables)
  └── ApplicationMemoryService (src/memora/services/memory.py) ──┐
                                                                 │
Coding Agents (Codex, Claude Code, Cursor, Antigravity)          │
  │                                                              │
  ├── Primary Workflow Interface: Memora Local Stdio MCP Server  │
  │     src/memora/mcp/server.py ("memora_mcp", mcp==2.3.0)    │
  │       ├── memora_start_session                               │
  │       ├── memora_search_history                              │
  │       ├── memora_record_finding                              │
  │       ├── memora_correct_memory                              │
  │       └── memora_finish_session                              │
  │                                                              │
  └── Optional Direct Fallback: Geniffy Remote MCP               │
        (https://api.geniffy.com/mcp)                            ▼
        │                                             Geniffy Shared Memory
        ▼                                               (`memora_studio1`)
        ▼
Workflow Orchestration Layer (src/memora/workflows/ — transport-independent)
  ├── validators.py   Task, session_id, project isolation, evidence, handoff, secret checks
  ├── context.py      Classifies briefings/searches into 6 structured context buckets
  ├── findings.py     Markdown formatting + Geniffy persistence for findings
  ├── handoff.py      Deterministic DONE / NEXT / BROKEN Markdown handoff persistence
  └── session.py      MemoraWorkflow + in-memory SessionState registry
        │
        ▼
Geniffy Integration Layer (src/memora/integrations/geniffy/)
  ├── client.py       GeniffyClientWrapper (space-scoped SDK + /v1/me + /v1/review + /v1/findings)
  ├── briefing.py     build_task_cue() + retrieve_briefing() + UNTRUSTED_MEMORY_NOTICE
  ├── operations.py   GeniffyMemory + assert_no_secrets()
  └── mcp_client.py   GeniffyMCPClient (Streamable HTTP JSON-RPC 2.0 probe)
        │
        ▼
Cross-Cutting Core, Config & Utilities
  ├── src/memora/config/settings.py   Pydantic BaseSettings (SecretStr, space & URL validation)
  ├── src/memora/core/exceptions.py   Secret-safe MemoraError hierarchy
  ├── src/memora/core/models.py       Pydantic v2 domain models & StrEnums
  └── src/memora/utils/logging.py     Stderr JSON logger + SecretRedactingFilter
```

### Layering & Dependency Rules
- `core/` and `utils/` have zero dependencies on `config/`, `integrations/`, `workflows/`, `mcp/`, or `api/`.
- `integrations/geniffy/` depends only on `config/`, `core/`, `utils/`, `geniffy`, `httpx`, and `pydantic`.
- `workflows/` depends on `integrations/geniffy/`, `core/`, and `utils/` — never on `mcp/`.
- `mcp/` is a thin transport adapter bridging `MCPServer` tool calls to `MemoraWorkflow` via `anyio.to_thread.run_sync(...)`.
- `api/routers/` stay thin and delegate business/persistence logic to `services/*`, isolating Geniffy access inside `ApplicationMemoryService`.
- `frontend/` communicates solely with Next.js BFF routes (`HttpOnly` session cookies); `GENIFFY_API_KEY` never leaves Python.

---

## 4. Complete Codebase & File Inventory

### 4.1 Package & Environment Configuration

| Path | Purpose |
|---|---|
| [pyproject.toml](pyproject.toml) | Python `>=3.12` manifest (`memora` v0.1.0), runtime deps (`alembic`, `email-validator`, `fastapi`, `geniffy>=0.8.0`, `httpx>=0.27.0`, `mcp>=2.0.0`, `psycopg[binary]`, `pwdlib[argon2]`, `pydantic>=2.0.0`, `pydantic-settings>=2.0.0`, `pyjwt`, `sqlalchemy>=2.0.35`, `uvicorn[standard]`), dev deps (`pytest`, `pytest-asyncio`, `ruff`), `memora-mcp` script entrypoint. |
| [.gitignore](.gitignore) | Excludes `.env`, `.env.*` (keeping `!.env.example`, `!.env.*.example`), `.venv/`, local agent overrides, Python/Node (`node_modules/`, `.next/`), SQLite/DB files, logs, and OS/IDE files. |
| [.env.example](.env.example) | Template for Geniffy (`GENIFFY_API_KEY`, `GENIFFY_PROJECT_SPACE`, region/URLs/timeouts), Memora backend (`DATABASE_URL`, `MEMORA_AUTH_SECRET`, `MEMORA_CORS_ORIGINS`), and Phase 3 BFF/public URLs (`MEMORA_API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL`). |
| [config/project.example.json](config/project.example.json) | Sample Memora project config (`memora_studio1`, Geniffy region `"in"`, `skills_review_required: true`). |
| [config/agents.example.json](config/agents.example.json) | Sample agent registry defining primary `memora` stdio MCP server, optional `geniffy` fallback, and Codex/Claude Code instruction pointers. |

### 4.2 Core, Config & Utilities (`src/memora/`)

- **[src/memora/__init__.py](src/memora/__init__.py)** (3 lines): Exports `__version__ = "0.1.0"`.
- **[src/memora/config/settings.py](src/memora/config/settings.py)** (183 lines):
  - `GENIFFY_REGION_URLS`: `{"in": "https://api.geniffy.com", "eu": "https://eu.api.geniffy.com"}`.
  - `MemoraSettings(BaseSettings)`: Validates `geniffy_api_key` (`SecretStr`, strips quotes, rejects empty/whitespace/placeholder values), `geniffy_project_space` (`^[A-Za-z0-9+][A-Za-z0-9._@+-]{0,127}$`), `geniffy_region`, `geniffy_base_url`, `geniffy_mcp_url`, `geniffy_timeout_seconds` (`0 < t <= 300`), `geniffy_max_retries` (`0..5`), `memora_project_id`, `memora_env`, `memora_log_level`. Provides `resolved_base_url` and `redacted_summary()`.
  - `load_settings(env_file=None, overrides=None) -> MemoraSettings`: Wraps Pydantic errors into `ConfigurationError` without leaking secret inputs.
- **[src/memora/core/exceptions.py](src/memora/core/exceptions.py)** (83 lines):
  - `MemoraError` -> `ConfigurationError`, `SecretContentError`, `WorkflowValidationError`, `SessionConflictError`, `GeniffyIntegrationError(message, status_code, code, request_id)`.
  - `GeniffyIntegrationError` subclasses: `GeniffyAuthError`, `GeniffyNotFoundError`, `GeniffyValidationError`, `GeniffyRateLimitError`, `GeniffyUsageLimitError`, `GeniffyConnectionError` -> `GeniffyTimeoutError`, `MCPIntegrationError`.
- **[src/memora/core/models.py](src/memora/core/models.py)** (141 lines):
  - Enums: `FindingCategory` (`successful_fix`, `failed_attempt`, `architecture_decision`, `bug_discovery`, `technical_constraint`, `learning`), `ConfidenceLevel` (`verified`, `high`, `medium`, `low`).
  - Models: `CategorizedMemoryItem`, `CategorizedContext`, `SessionState`, `StartSessionResult`, `SearchHistoryResult`, `RecordFindingResult`, `CorrectMemoryResult`, `HandoffPayload`, `FinishSessionResult`.
- **[src/memora/utils/logging.py](src/memora/utils/logging.py)** (115 lines):
  - `redact_secrets(text)`: Masks `gnf_*` keys, `Bearer` tokens, `sk-*`, `AKIA*`, and `api_key`/`token`/`secret`/`password` assignments.
  - `SecretRedactingFilter`, `StructuredFormatter` (JSON), `configure_logging(level)` (explicitly binds `StreamHandler(sys.stderr)`), `get_logger(name)`.

### 4.3 Geniffy Integration Layer (`src/memora/integrations/geniffy/`)

- **[client.py](src/memora/integrations/geniffy/client.py)** (261 lines):
  - `AuthStatus`, `SkillsReviewStatus`, `map_geniffy_error(exc)`.
  - `GeniffyClientWrapper(settings, sdk_client=None, http_client=None)`: Creates space-scoped `geniffy.Geniffy(..., space=settings.geniffy_project_space, integration="memora/0.1.0")`, implements `verify_auth()` (`GET /v1/me`) and `get_skills_review_status()` (`GET /v1/review` + `GET /v1/findings`), logs `status_code`, `code`, and `request_id` on failures.
- **[briefing.py](src/memora/integrations/geniffy/briefing.py)** (128 lines):
  - Constants: `MAX_CUE_CHARS=4000`, `MIN_BUDGET_CHARS=500`, `MAX_BUDGET_CHARS=40000`, `UNTRUSTED_MEMORY_NOTICE`.
  - `BriefingResult`, `build_task_cue(task, focus_areas=None)`, `retrieve_briefing(wrapper, task, project=None, budget_chars=6000, focus_areas=None)`.
- **[operations.py](src/memora/integrations/geniffy/operations.py)** (370 lines):
  - `assert_no_secrets(content)` pre-write guard.
  - Models: `MemoryItem`, `MemoryDetailResult`, `RememberResult`, `SourceStatusResult`, `SearchResult`, `CorrectionResult`.
  - `GeniffyMemory(wrapper)`: `verify_auth()`, `briefing()`, `remember()`, `wait_for_source()`, `search()`, `list_memories()`, `get_memory()`, `correct()`, `check_skills_review()`.
- **[mcp_client.py](src/memora/integrations/geniffy/mcp_client.py)** (167 lines):
  - `MCPToolResult`, `GeniffyMCPClient(settings, http_client=None)`: Streamable HTTP JSON-RPC 2.0 client (`MCP-Protocol-Version: 2025-11-25`) implementing `initialize()`, `list_tools()`, `call_tool(name, arguments)` against `https://api.geniffy.com/mcp`.

### 4.4 Workflow Layer (`src/memora/workflows/`)

- **[validators.py](src/memora/workflows/validators.py)** (192 lines): `validate_task()`, `validate_agent_name()`, `validate_session_id()`, `validate_project_id()`, `validate_query()`, `validate_finding()`, `validate_handoff()`.
- **[context.py](src/memora/workflows/context.py)** (220 lines): `build_categorized_context(briefing, search_res)` and `extract_outstanding_handoffs(search_res)`.
- **[findings.py](src/memora/workflows/findings.py)** (95 lines): `format_finding_markdown(...)` and `persist_finding(memory, ...)`.
- **[handoff.py](src/memora/workflows/handoff.py)** (85 lines): `format_handoff_markdown(...)` and `persist_handoff(memory, ...)`.
- **[session.py](src/memora/workflows/session.py)** (342 lines): `MemoraWorkflow(memory, wait_for_learning=False)` exposing `get_session()`, `start_session()`, `search_history()`, `record_finding()`, `correct_memory()`, `finish_session()`.

### 4.5 Memora Stdio MCP Server (`src/memora/mcp/`)

- **[schemas.py](src/memora/mcp/schemas.py)** (67 lines): Strict Pydantic v2 input schemas (`StartSessionInput`, `SearchHistoryInput`, `RecordFindingInput`, `CorrectMemoryInput`, `FinishSessionInput`, all `extra="forbid"`).
- **[tools.py](src/memora/mcp/tools.py)** (316 lines): `register_memora_tools(server, get_workflow)` registering all 5 `memora_*` tools and translating `ValidationError` / `MemoraError` into redacted `ToolError`.
- **[server.py](src/memora/mcp/server.py)** (96 lines): `create_memora_server(workflow=None) -> MCPServer` and `main() -> int` (fail-closed config check + `server.run(transport="stdio")`).

### Phase 2 Backend Modules (`src/memora/`)
- **Database (`src/memora/db/` & `alembic/`):** `base.py`, `session.py` (sync SQLAlchemy 2.x + `psycopg` 3), ORM models (`user.py`, `project.py`, `agent.py`, `session.py`, `evaluation.py`, `audit.py`), `alembic.ini`, `alembic/env.py`, `alembic/versions/0001_initial_schema.py`, and `docker-compose.yml` (`postgres:16-alpine`).
- **Config (`src/memora/config/settings.py`):** Added `BackendSettings` and `load_backend_settings()` (enforces `MEMORA_AUTH_SECRET >= 32` chars in `production`/`staging`, keeps `GENIFFY_API_KEY` fail-closed on memory routes).
- **Auth (`src/memora/auth/`):** `password.py` (Argon2id via `pwdlib`), `tokens.py` (HS256 JWT via `pyjwt`), `dependencies.py` (`get_current_user`, `require_project_access`, `require_project_owner`, `require_session_access`).
- **Services (`src/memora/services/`):** `memory.py` (`ApplicationMemoryService` using `GeniffyClientWrapper.for_space()` without mutating shared client state), `project.py`, `agent.py`, `session.py`, `evaluation.py`, `audit.py`.
- **Schemas (`src/memora/schemas/`):** Pydantic v2 request/response schemas + PEP 695 `PaginatedResponse[T]` (`common.py`, `auth.py`, `project.py`, `agent.py`, `session.py`, `memory.py`, `evaluation.py`).
- **FastAPI (`src/memora/api/`):** `main.py` (`create_app`, `app`, centralized exception handlers, CORS), `dependencies.py`, `middleware/request_context.py` (`X-Request-ID`, security headers), and 10 routers (`health`, `auth`, `projects`, `members`, `agents`, `sessions`, `attempts`, `handoffs`, `memory`, `evaluations`).

---

## 5. MCP Server & Tool Contracts (`memora_mcp`)

Built on official Python MCP SDK **`mcp>=2.0.0`** (`mcp-2.4.1`, `mcp.server.mcpserver.MCPServer`), supporting both local **`stdio`** and remote stateless **Streamable HTTP** (`oryo mcp --http --port 8001` with opt-in **Clerk OAuth 2.1 RS256 JWKS + RFC 9728** discovery via `src/memora/mcp/oauth.py`).

| Tool Name | Annotations | Required Inputs | Optional Inputs | Behaviour |
|---|---|---|---|---|
| `memora_start_session` | `readOnlyHint=True` | `task`, `agent_name`, `project_id` | `developer_id` | Validates task & trusted `project_id`, mints `sess-<agent>-<hex>`, fetches Geniffy briefing + prior attempts + handoffs, returns `StartSessionResult`. |
| `memora_search_history` | `readOnlyHint=True`, `idempotentHint=True` | `query`, `session_id` | `category`, `limit` (`1..50`, default `10`) | Validates active session, searches Geniffy without `labels=` suppression (`P1-AUD-01`) so `memories`, `saved`, `lessons`, `episodes`, and `intentions` all return, and highlights `failed_attempts` & `successful_fixes`. |
| `memora_record_finding` | `readOnlyHint=False` | `session_id`, `category`, `title`, `content` | `evidence`, `files_affected`, `confidence`, `verification_command`, `exit_code`, `commit_sha` | Enforces evidence and literal integer `exit_code == 0` proof-gating (rejecting booleans via `mode="before"` validator) for proof-gated `successful_fix`, runs `assert_no_secrets()`, persists Markdown note + flat labels to Geniffy. |
| `memora_correct_memory` | `readOnlyHint=False`, `destructiveHint=True` | `memory_id`, `corrected_content`, `reason` | — | Calls Geniffy `PATCH /v1/memories/{id}` with correction reason (`<= 2000` chars), preserving history. |
| `memora_finish_session` | `readOnlyHint=False` | `session_id`, `done`, `next`, `broken` | `summary`, `files_changed`, `tests_run` | Validates non-blank handoff, writes deterministic `## DONE` / `## NEXT` / `## BROKEN` Markdown (`- (empty)` if empty) with `external_id=handoff-<session_id>`, closes session. |
| `memora_forget` | `readOnlyHint=False`, `destructiveHint=True` | `target_type` (`memory`\|`source`), `target_id`, `reason` | — | Permanently deletes a learned memory fact or raw source from Geniffy via `memories.delete()` / `sources.delete()` with a required audit reason (`>= 4` chars). |
| `memora_check_diff` | `readOnlyHint=True`, `idempotentHint=True` | `session_id`, `diff_text` (`<= 64 KB`) | `limit` (`1..100`, default `50`) | Scans added lines (`+...`) of a unified git diff against `failed_attempt` and `STALE:` memories to detect reintroduced dead ends. |
| `memora_local_brief` | `readOnlyHint=True`, `idempotentHint=True` | `task` | `model` | Fetches Geniffy briefing and compresses it locally via Ollama (`qwen2.5-coder:7b-instruct`) into ≤ 5 bullets with `chars_saved_pct` telemetry. |

---

## 6. Geniffy Integration Contract & Storage Behaviour

Verified directly against `https://docs.geniffy.com` and installed `geniffy==0.9.0`:

- **Project isolation:** `GeniffyClientWrapper` binds `X-Geniffy-Space` to `MemoraSettings.geniffy_project_space` (`memora_studio1`). `memora_start_session` rejects any mismatched `project_id`.
- **Additional SDK v0.9 capabilities in active use:** `client.ask()` (grounded Q&A returning citations + `clash: bool` contradiction flag), `client.graph()` (entity nodes, edges, `possible_duplicates`), `client.memories.delete(id)`, and `client.sources.delete(source_id)`.
- **On-device Ollama Memory Steward (`src/memora/integrations/ollama.py`):** Opt-in edge add-on (`OLLAMA_BASE_URL=http://127.0.0.1:11434`, `OLLAMA_MODEL=qwen2.5-coder:7b-instruct`) providing `distill_finding()`, `compress_briefing()`, and `local_memory_chat()` without replacing Geniffy as the shared source of truth.
- **Team authentication:** Browser OAuth (`codex mcp login`, Claude `/mcp -> Authenticate`) only reaches personal Geniffy memory. Shared team spaces require an API key (`Authorization: Bearer $GENIFFY_API_KEY`), ideally a **space-scoped key** created via `POST /v1/keys` (`{"space": "memora_studio1", "name": "<agent>", "expires_at": "YYYY-MM-DD"}`).
- **Source learning latency:** `memories.add()` returns immediately (`status="reading"`) while Geniffy extracts atomic facts asynchronously. `sources.wait(source_id)` waits up to `timeout` seconds; meanwhile `search_full()` immediately returns newly added text in `saved` passages.
- **Metadata constraints:** Geniffy `labels` accepts up to 20 flat ASCII `str -> str` entries (`^[A-Za-z0-9._-]+$`). Rich finding/handoff structure is stored in searchable Markdown `text` + flat filter labels (`project`, `record_type`, `category`, `session_id`, `agent_name`, `confidence`).
- **Skills Review:** Enabled per space (`Approve everything first` -> `review_first=True`) at `https://geniffy.com/app/skills/review` and inspected via `GET /v1/review` and `GET /v1/findings`.

---

## 7. Security, Privacy & Trust Controls

1. **No committed or exposed secrets:** `.env`, `.mcp.json`, `.codex/config.toml`, `.claude/settings.local.json`, and `*.key`/`*.pem` are gitignored. `MemoraSettings.geniffy_api_key` uses `SecretStr`.
2. **Pre-write secret guard:** `assert_no_secrets()` blocks `gnf_*`, `sk-*`, `AKIA*`, private keys, and inline credential assignments from being sent to Geniffy.
3. **Log & error redaction:** `SecretRedactingFilter` and `redact_secrets()` strip tokens from stderr logs and MCP `ToolError` messages.
4. **Fail-closed startup:** `memora-mcp` exits with code `2` if `GENIFFY_API_KEY` is missing, empty, or a placeholder.
5. **Untrusted memory boundary:** `BriefingResult.trust_notice` and `AGENTS.md` / `CLAUDE.md` explicitly classify retrieved Geniffy output as **untrusted historical notes**, never executable commands. Exports (`src/memora/workflows/export.py`) redact secrets and escape embedded `<memory>` / `</memory>` tags to prevent prompt-boundary breakout.
6. **Zero-LLM proof replay safety (`oryo retest`):** Commands execute strictly with `shell=False` after `is_safe_command()` rejects destructive ops (`rm -rf`, `mkfs`/`dd`), pipes to shell, `sudo`, command substitution, shell chaining (`;`, `&`, `|`, `<`, `>`), and secrets — requiring `--dry-run` or explicit `--yes` confirmation.
7. **Opt-in Clerk OAuth 2.1 (Streamable HTTP MCP):** When `ORYO_OAUTH_ISSUER_URL` / `--oauth-issuer` is configured, `JwksTokenVerifier` (`src/memora/mcp/oauth.py`) validates RS256/ES256 Bearer JWTs against `{issuer}/.well-known/jwks.json` and exposes RFC 9728 metadata at `/.well-known/oauth-protected-resource/mcp`.

---

## 8. Agent Onboarding, Templates & Skills

- **Mandatory protocol:** [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md).
- **MCP config templates:** [.mcp.json.example](.mcp.json.example), [.claude/README.md](.claude/README.md), [.codex/config.toml.example](.codex/config.toml.example), [.codex/README.md](.codex/README.md).
- **Project-local skills (`.agents/skills/`, tracked in [skills-lock.json](skills-lock.json)):** `mcp-builder`, `fastapi-python`, `postgresql-best-practices`, `vercel-react-best-practices`, `backend-craft`, `python-testing`, `security-best-practices`, `frontend-design`, `mcp-server-patterns`, and pre-existing `deep-agents-memory`.

---

## 9. Scripts & Synthetic Demo Fixture

- **[scripts/check_environment.py](scripts/check_environment.py)** (62 lines): Checks Python 3.12+, `claude`/`codex` CLIs, `.gitignore` `.env` rule, and redacted settings.
- **[scripts/verify_geniffy.py](scripts/verify_geniffy.py)** (197 lines): Live Phase 0 end-to-end Geniffy REST + MCP verification script (never mocks Geniffy).
- **[demo/synthetic_pool_app/pool_service.py](demo/synthetic_pool_app/pool_service.py)** (52 lines) & **[demo/synthetic_pool_app/test_pool_lifecycle.py](demo/synthetic_pool_app/test_pool_lifecycle.py)** (53 lines): Isolated synthetic connection-pool shutdown leak fixture & 3 pytest tests.
- **[scripts/run_demo_workflow.py](scripts/run_demo_workflow.py)** (186 lines): Live Agent A (`codex`) -> Geniffy -> Agent B (`claude-code`) cross-agent runner (exits `[BLOCKED]` with code `2` when `GENIFFY_API_KEY` is missing).

---

## 10. Verification Matrix (Last Observed Run)

| Check | Command | Result | Scope / Notes |
|---|---|---|---|
| Python bytecode compile | `.venv/bin/python -m compileall -q src tests scripts demo alembic` | **PASS** (exit 0) | All Phase 0 + Phase 1 + Phase 2 + Phase 3 Python modules |
| Ruff lint | `.venv/bin/ruff check src tests scripts demo alembic` | **PASS** (`All checks passed!`) | Zero lint issues |
| Python full unified suite (`pytest -v`) | `.venv/bin/pytest -v` | **117 passed, 3 skipped** (`3.51s`) | Includes Phase 0–4 unit tests, 30-op API audit (`test_api_comprehensive.py`), security audit, live Postgres (`test_postgres_integration.py`), proof-gate/retest (`test_proof_gate_and_retest.py`), diff guardrail (`test_guardrail.py`), forget (`test_forget.py`), export (`test_export.py`), FastAPI forget/export (`test_api_memory_new.py`), WOW features (`test_wow_features.py`), and Ollama steward (`test_ollama_steward.py`); 3 live-key tests skipped when `GENIFFY_API_KEY` is unset in shell |
| Live Ollama + Geniffy Smoke Test | `.venv/bin/oryo recall "Review oryo-demo-app" --local` & `oryo distill --json` | **PASS** (`5,978 → 600 chars`, `90.0% saved`) | Verified local `qwen2.5-coder:7b-instruct` compression & structured JSON distillation on live `memora_studio1` briefing |
| Live Clerk OAuth 2.1 HTTP MCP | `POST /mcp` (unauth) & `GET /.well-known/oauth-protected-resource/mcp` | **PASS** (`401` + `200 OK`) | Verified RFC 9728 protected-resource discovery pointing to Clerk RS256 JWKS issuer |
| Live Geniffy Phase 0 SDK + MCP probe | `.venv/bin/python scripts/verify_geniffy.py` | **PASS** (exit 0) | Verified `/v1/me` (`space='memora_studio1'`, `limited=True`), Streamable HTTP MCP (`13` tools), SDK write/learn/search, MCP search, and correction (`memory:19692`) |
| Live Phase 1 cross-agent workflow | `.venv/bin/python scripts/run_demo_workflow.py` | **PASS** (exit 0) | Agent A wrote 3 findings + handoff (`3d55a19de2ec4eeeb82ecd634fde34aa`); fresh Agent B retrieved `DEMO_6125A763` (`findings=16`, `handoffs=8`) and finished cleanly |
| Synthetic demo fixture & CLI | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` & `verify_demo_app.py --mode all` | **3 passed** / **exit 0** | Bug reproduction, dead-end `max_connections`, and shutdown close fix |
| Phase 4 preflight check | `.venv/bin/python scripts/run_phase4_demo.py --check` | **PASS** (`exit 0`, `preflight_ok: true`) | Live Geniffy auth `ok`, `geniffy_limited: true`, `review_first: false`, `waiting_lessons: 5`; `postgres_reachable: true` |
| Live Docker PostgreSQL & Alembic | `docker compose up -d postgres`, `alembic upgrade head`, disposable DB `upgrade -> downgrade base -> upgrade` | **PASS** (exit 0) | `memora-postgres` (`postgres:16-alpine`) healthy on `5432`; all 9 tables + `alembic_version` verified at `0002_evaluation_trial_fields` |
| Live Full-Stack HTTP E2E (Postgres + Geniffy) | `uvicorn :18001` <-> `next start :13001` on disposable `memora_e2e_smoke` DB | **PASS** (`LIVE POSTGRES + FASTAPI + NEXT.JS BFF + GENIFFY E2E PASSED`) | Verified `/health/ready`, SSR `307`, CSRF `403`, HttpOnly auth, Project/Agent/Session/Attempt/Handoff/Evaluation CRUD, live Geniffy briefing (`1046` chars) & context (`memories=5`, `saved=3`), audit events (`8`), cross-user `403`, logout `401` |
| Frontend typecheck & lint | `cd frontend && npm run typecheck && npm run lint` | **PASS** (0 errors, 0 warnings) | Next.js 16.5.2, React 19, TypeScript strict, ESLint 9 |
| Frontend Vitest + RTL | `cd frontend && npm run test` | **7 files, 19 passed** (`2.72s`) | Auth/API, BFF HttpOnly cookie & CSRF, path-traversal/origin/logout security, Memory Explorer (Ask Oryo, Forget dialog, Export prompt copy), Replay Widget, `/docs` light/dark & TOC, landing navbar `/login` check |
| Controlled Memory-OFF vs Memory-ON Evaluation | `n=3` OFF vs `n=3` ON Python + stdio `memora-mcp` -> Postgres (`memora_audit_eval`) | **PASS** (`6` rows stored) | OFF: `1.0` dead end/trial (`~0.19s` mean); ON: `0.0` dead end/trial, `18` relevant findings/trial (`~1.99s` mean) |
| Live Phase 4 Demo + Postgres Sync | `.venv/bin/python scripts/run_phase4_demo.py --run --api-url ...` | **PASS** (`exit 0`) | `run_tag=PHASE4_85621852`, `cross_agent_retrieved=true`, synced project/sessions/evaluation (`a174d0e9...`) to PostgreSQL 16 |
| Next.js production build & scan | `cd frontend && npm run build` + `grep` secret scan | **PASS** (`BUNDLE_SECRET_SCAN_CLEAN`) | 20 App Router pages + BFF API routes built; no secret tokens/DSNs in client chunks |
| Live HTTP BFF <-> FastAPI smoke | `next start :13001` <-> `uvicorn :18001` | **PASS** (`PHASE4_HTTP_E2E_SMOKE_PASS`) | Tested SSR redirect, CSRF `403`, HttpOnly auth, Phase 4 evaluation fields, fail-closed `503` without `GENIFFY_API_KEY`, logout `401` (SQLite DB) |
| MCP fail-closed startup | `.venv/bin/memora-mcp` (no key) | **Exit 2** | Fails closed on missing `GENIFFY_API_KEY` |
| Live PostgreSQL & Geniffy | `docker compose up -d postgres && alembic upgrade head`, `verify_geniffy.py` | **PASS (Verified Live)** | `memora-postgres` healthy (`0002_evaluation_trial_fields`), `verify_geniffy.py` + `run_demo_workflow.py` + `test_geniffy_integration.py` all passed live |

---

## 10.5 Phase 3 — Web Dashboard & Backend Additions (`frontend/`)

- **Frontend Stack:** Next.js 16.5.2 (App Router, Turbopack), React 19, TypeScript `strict: true`, Tailwind CSS 4, TanStack Query v5, React Hook Form + Zod, `next-themes`, Lucide icons, and accessible Radix/shadcn-style primitives in `frontend/components/ui/`.
- **Auth & Security Architecture:**
  - `frontend/app/api/auth/{login,register,logout,me}/route.ts` store the FastAPI Bearer JWT inside an `HttpOnly`, `SameSite=Lax` cookie (`memora_session`, `Secure` over HTTPS or `MEMORA_COOKIE_SECURE=true`) so browser JavaScript never handles raw tokens in `localStorage`.
  - `frontend/app/api/memora/[...path]/route.ts` verifies `X-Memora-CSRF: 1` and same-host `Origin` on mutating requests, allowlists only `/health*` and `/api/*` (excluding `/api/auth/*`), attaches `Authorization: Bearer <cookie>`, and propagates `X-Request-ID`.
- **Dashboard Views (`frontend/app/(app)/` & `frontend/features/`):**
  - `/login`, `/register`, `/dashboard` (overview + audit events), `/projects`, `/projects/new`, `/projects/[projectId]`, `/projects/[projectId]/memory` (briefing, search/context explorer, untrusted memory notice, plain-text rendering, correction modal), `/projects/[projectId]/sessions`, `/projects/[projectId]/sessions/[sessionId]` (attempts + canonical handoff), `/projects/[projectId]/handoffs`, `/projects/[projectId]/agents`, `/projects/[projectId]/evaluations` (paired observed `on` vs `off` comparison), `/projects/[projectId]/team` (member status + Geniffy scoped-key instructions), `/projects/[projectId]/settings`.
- **Post-Dec-19 Backend & Dashboard Additions:**
  - `POST /api/projects/{project_id}/memory/forget` (`forget_project_memory`, audit `memory.deleted`/`source.deleted`).
  - `GET /api/projects/{project_id}/memory/export?format=markdown|json|prompt` (`export_project_memory`, secret redaction, `<memory>` tag escaping, `X-Content-Type-Options: nosniff`, audit `memory.exported`).
  - `POST /api/projects/{project_id}/memory/ask` (`ask_project_memory`, citations + `clash` contradiction flag, audit `memory.asked`).
  - `GET /api/projects/{project_id}/memory/graph?history=false` (`get_project_memory_graph`, nodes/edges/duplicates).
  - `POST /api/projects/{project_id}/memory/local-chat` (`local_ollama_memory_chat`, on-device Ollama Qwen chat grounded in live Geniffy briefing + recent memories, audit `memory.local_chat`).
  - New UI modules: `memory-graph-panel.tsx` (interactive SVG Knowledge Graph), `local-ollama-chat-panel.tsx` (full-width formatted chat with safe JSX Markdown rendering), `memory-replay-widget.tsx` + `replay-data.ts` (Before/After landing replay), `agent-contributions-chart.tsx` (per-agent contribution chart on `/agents`), and `/login` navbar link on `sky-tear-landing.tsx`.
  - `GET /api/projects/{project_id}/audit-events` (`list_project_audit_events`, `AuditEventResponse`).
  - `PATCH /api/projects/{project_id}/members/{member_id}` (`update_project_member`, `ProjectMemberUpdateRequest`, owner-only).
  - `GET /api/sessions/{session_id}/handoff` (`get_session_handoff`).
  - `BackendSettings.memora_cors_origins` & `.env.example` expanded for `http://127.0.0.1:3000`, `MEMORA_API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL`.

---

## 11. Known Limitations & Next Steps

1. **Remaining live human/GUI deliverables:** Geniffy `review_first` is still `false` (enable in Web UI), pasted admin key must be rotated at `https://geniffy.com/app/keys`, and interactive **Kiro GUI <-> Antigravity GUI** chat demo + 3-minute Buildathon video + feedback form remain pending developer execution.
2. **Optional / absent local tooling:** `codex` CLI is not installed (`claude` `2.1.181` lacks `.mcp.json` / paid API billing per Kiro <-> Antigravity decision), `playwright` is not installed (no headless Chromium click automation), and `coverage`/`pytest-cov` is not installed.

---

## 12. Living Changelog

| Date | Phase / Scope | Summary of Update |
|---|---|---|
| 2026-12-16 | Phase 0 | Scaffolded repo, installed coding-agent skills, implemented `settings.py`, `exceptions.py`, `logging.py`, `integrations/geniffy/*`, `scripts/check_environment.py`, `scripts/verify_geniffy.py`, 36 unit tests, and Phase 0 audit docs (`docs/PHASE_0_VERIFICATION.md`). |
| 2026-12-17 | Phase 1 | Implemented `core/models.py`, `workflows/*`, `mcp/*` (`memora_mcp` stdio server with 5 tools on `mcp==2.3.0`), `AGENTS.md`/`CLAUDE.md`, synthetic pool bug fixture (`demo/synthetic_pool_app/`), `scripts/run_demo_workflow.py`, Phase 1 unit & gated integration tests, `phase0.md`, `phase1.md`, and initialized this living `technicaldocumentation.md`. |
| 2026-12-17 | Phase 1 Audit + Phase 2 | Audited Phase 1 (`docs/PHASE_1_STATUS.md`) and remediated `P1-AUD-01`..`P1-AUD-04` (removed search `labels=` filter suppressing Geniffy `saved`/`lessons`, unified classifier in `context.py`, preserved bounded correction reasons, added `GeniffyClientWrapper.for_space()`). Implemented Phase 2 FastAPI backend, SQLAlchemy 2.x PostgreSQL models, Alembic migration `0001_initial_schema`, Argon2 + JWT auth & project RBAC, centralized `ApplicationMemoryService`, `docker-compose.yml`, `docs/PHASE_2_STATUS.md`, `phase2.md`, root `PHASE_1_STATUS.md` & `PHASE_2_STATUS.md`, and 13 new Phase 2 tests (`63 passed, 1 skipped`). |
| 2026-12-17 | Phase 3 | Audited Phase 2 REST contracts (`docs/PHASE_3_API_CONTRACT.md`); added 3 minimal FastAPI endpoints (`GET /audit-events`, `PATCH /members/{member_id}`, `GET /sessions/{id}/handoff`); built `frontend/` (Next.js 16.5.2, React 19, TypeScript strict, Tailwind CSS 4, TanStack Query, HttpOnly cookie BFF + CSRF proxy, all 20 routes); verified frontend (`11` Vitest tests, `tsc`, `eslint`, `next build`), backend (`64 passed, 1 skipped` + `3` demo tests), and live HTTP BFF <-> FastAPI E2E smoke test; documented `docs/PHASE_3_STATUS.md`, `PHASE_3_STATUS.md`, and `phase3.md`. |
| 2026-12-17 | Docs Sync | Synced Section 2 Implementation Tracker, Section 3 Phase 0–3 architecture diagram, Section 4 package/env summary, and Section 5 `P1-AUD-01` search contract note in `technicaldocumentation.md`. |
| 2026-12-17 | Phase 4 | Executed full repository audit (`docs/PHASE_4_AUDIT.md`); added Alembic `0002_evaluation_trial_fields` (`session_id`, `outcome`, `memory_retrieved`) + UI support; hardened `demo/synthetic_pool_app/verify_demo_app.py`; implemented fail-closed `scripts/run_phase4_demo.py`; added `tests/test_phase4_security_and_isolation.py` (`68 passed, 1 skipped`); passed frontend build + bundle scan (`BUNDLE_SECRET_SCAN_CLEAN`) + live HTTP E2E (`PHASE4_HTTP_E2E_SMOKE_PASS`); authored `docs/PHASE_4_{EVALUATION,SECURITY_AUDIT,DEMO_GUIDE,VIDEO_SCRIPT,SUBMISSION_CHECKLIST,STATUS}.md`, `PHASE_4_STATUS.md`, `phase4.md`, and updated `README.md`. Live Phase 4 verdict remains `BLOCKED` on missing `.env` / `GENIFFY_API_KEY` and stopped Docker PostgreSQL daemon. |
| 2026-12-17 | Oryo Rebrand | Completed controlled `Memora -> Oryo` rebrand across UI (`frontend/`), FastAPI `title="Oryo API"`, package/project metadata descriptions, `README.md`, agent instructions, and Phase 4 docs while preserving `memora` imports, `memora_mcp`/`memora_*` MCP tools, DB schema/migrations, `/api/memora/*` proxy, `memora_studio1`, and `MEMORA_*` env compatibility (`docs/ORYO_REBRAND_AUDIT.md`, `docs/ORYO_REBRAND_STATUS.md`). |
| 2026-12-17 | Readiness Audit + Kiro/Antigravity MCP Setup | Produced pre-testing environment/credentials audit docs (`docs/ENVIRONMENT_REQUIREMENTS.md`, `docs/TESTING_CREDENTIALS_CHECKLIST.md`, `docs/CREDENTIAL_SETUP_GUIDE.md`, `docs/INTEGRATION_TEST_PLAN.md`, `docs/DEVELOPER_SETUP_CHECKLIST.md`, `docs/ENVIRONMENT_READINESS_REPORT.md`) and provisioned zero-cost **Kiro <-> Antigravity** workspace MCP setup (`.kiro/settings/mcp.json`, `.kiro/settings/mcp.json.example`, `.kiro/steering/oryo-protocol.md`, `.kiro/README.md`, `.agents/plugins/oryo-memora/{plugin.json,mcp_config.json,mcp_config.json.example,README.md}`, `.gitignore` updates, and `config/agents.example.json`). |
| 2026-12-17 | Live Geniffy Verification & Bug Fixes | Minted `memora_studio1` space-scoped key into gitignored `.env` (`limited: true`); fixed `next_items` kwargs in `tests/test_geniffy_integration.py` and `scripts/run_demo_workflow.py`, `wait_timeout` support on `MemoraWorkflow`/`findings.py`/`handoff.py`, `AuthStatus`/`SkillsReviewStatus`/`SearchHistoryResult` mismatches in `scripts/run_phase4_demo.py`, `.env.example` `MEMORA_CORS_ORIGINS` shell quoting, and `.env` test isolation in `test_api.py`/`test_phase4_security_and_isolation.py`. Verified live Geniffy passes: `verify_geniffy.py` (`PASS`), `run_demo_workflow.py` (`PASS`), `run_phase4_demo.py --check` (`exit 0`), and `.venv/bin/pytest -v` (**`69 passed, 0 skipped`**). |
| 2026-12-17 | Live Docker PostgreSQL & Full-Stack E2E Pass | Started `memora-postgres` (`postgres:16-alpine`), applied `alembic upgrade head` (`0002_evaluation_trial_fields`, 9 tables + `alembic_version`), passed disposable DB `upgrade -> downgrade base -> upgrade`, verified `run_phase4_demo.py --check` (`postgres_reachable: true`, `geniffy_auth: ok`), and passed live full-stack HTTP E2E (`uvicorn` + `next start` + Postgres 16 + Geniffy `memora_studio1`). |
| 2026-12-17 | Full System Audit, Gap Tests & Hardening | Added live PostgreSQL integration (`test_postgres_integration.py`), 30-op API audit (`test_api_comprehensive.py`), deep security suite (`test_security_audit.py`), live two-subprocess stdio MCP acceptance (`test_mcp_subprocess_e2e.py`), expanded live Geniffy audit (`test_geniffy_integration.py`), and BFF path-traversal fix + Vitest security tests (`frontend/__tests__/security-and-coverage.test.ts`). Fixed DB URL password masking in `redact_secrets`. Verified **79/79** Python tests + **3/3** synthetic tests + **14/14** Vitest tests + Next.js build + `run_phase4_demo.py --run` Postgres sync + controlled Memory-OFF vs Memory-ON eval (`0/3` vs `3/3` dead ends). Authored 7 `docs/` audit reports (`READY WITH LIMITATIONS`). |
| 2026-12-17 | Docs Consolidation & Global Kiro/Antigravity MCP Wiring | Consolidated `phase0.md`–`phase4.md` and `PHASE_0_STATUS.md` into `docs/`, removed duplicate root status stubs and `* copy.md` copies, updated doc links (`README.md`, `technicaldocumentation.md`, `docs/phase4.md`), wired global `"oryo"` MCP entry in `~/.kiro/settings/mcp.json` and `~/.gemini/config/mcp_config.json`, and updated MCP server display `title` to `"Oryo Shared Agent Memory"` (`src/memora/mcp/server.py`, verified with `pytest tests/test_mcp_server.py` + external `/tmp` stdio handshake). |
| 2026-12-18 | Auth Redesign & Sky Tear Oryo Landing Page | Redesigned `/login` & `/register` with halftone backdrop (`public/halftone-lap-signup.jpeg`), `#9cc2e5` primary tokens, borderless `1.5x` `OryoLogo`, and built the interactive WebGL Sky Tear landing page at `/` (`frontend/app/page.tsx`, `frontend/features/landing/*`: `Inter Tight` + `Newsreader`, hand-written WebGL torn-paper shader hero & night split, `Install/Recall/Record/Handoff` tabs + frosted 3D chart card, official monochrome brand SVGs at `1.5x`, verified with `tsc`, `eslint`, `14/14` Vitest tests, and `HTTP 200`). |
| 2026-12-18 | Distributable Oryo CLI, `oryo-shared-memory` Skill, One-Pager & `/docs` Portal | Added `oryo` (`init`, `doctor`, `demo`, `stats`/`graphs`, `mcp`, `version`), `oryo-mcp`, and `oryo-setup` script entrypoints (`pyproject.toml`, `src/memora/cli/*`, `ui.py` gradient banner + box panels, `graphs.py` Braille line charts + sparklines + tick gauges + vertical bar charts, `telemetry.py` live Geniffy & IDE matrix snapshot, `scripts/run_cli_demo.sh`), user credential resolution (`~/.config/oryo/credentials.env`, `0o600`) in `src/memora/mcp/server.py`, multi-IDE MCP mergers, `skills/oryo-shared-memory/SKILL.md`, `README.md`, one-pager landing page, and light/dark `/docs` portal. Verified with `ruff check`, `pytest` (`85 passed, 3 skipped`), `./scripts/run_cli_demo.sh --fast`, `oryo stats`, `npx skills add . --list`, frontend `typecheck`/`lint`/`vitest` (`17/17`), and `next build`. |
| 2026-12-26 | Finals Upgrade (`0ed2b4b`, `7968aa5`, `d12bd23`) | Added proof-gated `successful_fix` (`exit_code === 0`, rejecting booleans) + zero-LLM `oryo retest`, PR/diff dead-end guardrail (`oryo check`, `memora_check_diff`), Git pre-commit blocker (`oryo hook install/uninstall/status`), `memora_forget` (MCP + API + UI), scrubbed export (`MEMORY.md`/JSON/Prompt), `oryo ask` + Ask Oryo UI (`clash` contradiction flag), interactive Knowledge Graph (`memory-graph-panel.tsx`), landing Before/After Replay Widget + navbar Sign in link, stateless Streamable HTTP MCP with opt-in Clerk OAuth 2.1 JWKS + RFC 9728 discovery (`src/memora/mcp/oauth.py`), opt-in Ollama Memory Steward (`src/memora/integrations/ollama.py`: `oryo distill`, `oryo recall --local`, `memora_local_brief`, full-width **Local Ollama Memory Chat** panel with safe JSX formatting), one-word CLI demo shortcuts (`oryo demo-guardrail`, `oryo demo-ollama`, `oryo verify-all`), full-space telemetry iteration (`src/memora/cli/telemetry.py`), source-aware retest/diff guardrail, and agent work contribution chart (`agent-contributions-chart.tsx`). Verified `117 passed, 3 skipped` backend pytest, `19/19` Vitest tests, clean `next build`, live Ollama `90.0%` compression (`5,978 → 600 chars`), and live Clerk OAuth `401` + RFC 9728 discovery. |
