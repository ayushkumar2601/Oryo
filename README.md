# Oryo — Shared Memory Infrastructure for Coding Agents

**Studio1 Buildathon 2026 · Problem Statement PS-05 (Developer Tools)**  
**Primary Memory Provider:** [Geniffy](https://docs.geniffy.com) (`geniffy>=0.8.0` Python SDK & Streamable HTTP MCP) · **Shared Project Space:** `memora_studio1`

**Oryo** eliminates cross-session and cross-tool amnesia for AI coding agents. When Agent A (e.g., Codex) investigates a bug, hits dead ends, or discovers a verified fix, those findings and canonical `DONE / NEXT / BROKEN` handoffs are stored in a shared **Geniffy** project space (`memora_studio1`). When Agent B (e.g., Claude Code, Cursor, or OpenCode) starts a fresh session on the same repository, Oryo retrieves the task briefing and prior failed attempts before coding starts—so teams never pay twice in wasted time, repeated bugs, or redundant tokens.

> **Compatibility Notice:** Oryo was previously developed under the name **Memora**. Legacy technical identifiers (Python package `memora`, stdio MCP server `memora_mcp`, `memora_*` tool names, REST proxy path `/api/memora/*`, database schema/migrations, shared Geniffy space `memora_studio1`, and `MEMORA_*` environment variables) are preserved so existing agent configurations and environments continue working seamlessly.

---

## Table of Contents

1. [Quick Install (CLI + Agent Skill)](#quick-install-cli--agent-skill)
2. [The Problem & Oryo Workflow](#the-problem--oryo-workflow)
3. [Where & How Geniffy Is Used](#where--how-geniffy-is-used)
4. [System Architecture (Phase 0 – Phase 4)](#system-architecture-phase-0--phase-4)
5. [Repository Structure](#repository-structure)
6. [Oryo MCP Server & Agent Protocol](#oryo-mcp-server--agent-protocol)
7. [Backend REST API (FastAPI + PostgreSQL)](#backend-rest-api-fastapi--postgresql)
8. [Web Dashboard (`frontend/`)](#web-dashboard-frontend)
9. [Prerequisites & Local Setup](#prerequisites--local-setup)
10. [Running the Application](#running-the-application)
11. [Cross-Agent Bug Demo (`demo/synthetic_pool_app/`)](#cross-agent-bug-demo-demosynthetic_pool_app)
12. [Evaluation Methodology & Limitations](#evaluation-methodology--limitations)
13. [Security & Trust Boundaries](#security--trust-boundaries)
14. [Verification & Test Commands](#verification--test-commands)
15. [Documentation Index](#documentation-index)

---

## Quick Install (CLI + Agent Skill)

Install the Oryo CLI and MCP server once from GitHub, configure your Geniffy API key safely in `~/.config/oryo/credentials.env` (`0600`), and auto-wire your installed coding agents (Kiro, Antigravity, Gemini CLI, Claude Code, Codex):

```bash
pip install git+https://github.com/ayushkumar2601/Oryo.git
oryo init
```

Or run setup without a persistent global install via `uvx`:

```bash
uvx --from git+https://github.com/ayushkumar2601/Oryo.git oryo-setup
```

Verify credentials, live Geniffy connectivity, and IDE MCP configurations at any time:

```bash
oryo doctor
```

Install the **Oryo Shared Memory** agent skill across your coding tools (`skills.sh`):

```bash
npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y
```

> **Note:** `oryo init` never stores plaintext `GENIFFY_API_KEY` inside IDE MCP config files or CLI arguments; keys live only in `~/.config/oryo/credentials.env` (or a workspace `.env` when `GENIFFY_API_KEY` is explicitly defined there).

---

## The Problem & Oryo Workflow

- **What breaks today:** Coding tools (`Claude Code`, `Codex`, `Cursor`, `OpenCode`) start every new session blank. Switching developers or switching tools forces the next agent to re-read files, repeat failed debugging approaches, and re-ask resolved questions.
- **Who it helps:** Small engineering teams, open-source maintainers, and solo builders switching between multiple coding agents across a repository.
- **How Oryo solves it (Save -> Return -> Retrieve -> Continue):**
  1. **Start & Retrieve (`memora_start_session`):** Before touching files, an agent requests a task-specific Geniffy briefing alongside prior failed attempts and outstanding handoffs.
  2. **Search Before Fixing (`memora_search_history`):** The agent checks known dead ends and past successful fixes in the shared space (`memora_studio1`).
  3. **Save Verified Knowledge (`memora_record_finding` / `memora_correct_memory`):** Verified fixes (with test evidence), confirmed dead ends (with failure reasons), and architectural decisions are saved after passing secret detection. Outdated facts are corrected with auditability.
  4. **Finish & Hand Off (`memora_finish_session`):** The session closes with a deterministic `DONE`, `NEXT`, and `BROKEN` handoff so a fresh agent in a different tool continues immediately without repeating work.

---

## Where & How Geniffy Is Used

**Geniffy is Oryo's sole persistent shared-memory provider.** Oryo does not build a competing vector database, embedding store, or secondary memory server. Every shared memory read, briefing, search, write, and correction passes through the centralized integration layer:

| Component | File | Geniffy Responsibility |
|---|---|---|
| **Client & Space Isolation** | [`src/memora/integrations/geniffy/client.py`](src/memora/integrations/geniffy/client.py) | `GeniffyClientWrapper` binds `geniffy.Geniffy(..., space=...)` (`X-Geniffy-Space`), inspects `/v1/me` & `/v1/review` + `/v1/findings` (Skills Review), provides non-mutating `.for_space()` clones, and maps HTTP/SDK errors safely. |
| **Task Briefings** | [`src/memora/integrations/geniffy/briefing.py`](src/memora/integrations/geniffy/briefing.py) | `build_task_cue()` and `retrieve_briefing()` call Geniffy `briefing()` with bounded character budgets and attach `UNTRUSTED_MEMORY_NOTICE`. |
| **Memory Operations & Secret Guard** | [`src/memora/integrations/geniffy/operations.py`](src/memora/integrations/geniffy/operations.py) | `GeniffyMemory` exposes `remember()` (`memories.add`), `wait_for_source()` (`sources.wait`), `search()` (`search_full`), `list_memories()`, and `correct()` (`memories.correct`), guarded pre-write by `assert_no_secrets()`. |
| **Remote MCP Probe** | [`src/memora/integrations/geniffy/mcp_client.py`](src/memora/integrations/geniffy/mcp_client.py) | `GeniffyMCPClient` implements Streamable HTTP JSON-RPC 2.0 (`MCP-Protocol-Version: 2025-11-25`) against `https://api.geniffy.com/mcp`. |
| **Workflow Layer** | [`src/memora/workflows/session.py`](src/memora/workflows/session.py) | `MemoraWorkflow` coordinates briefing retrieval, history search, finding formatting, memory correction, and `DONE`/`NEXT`/`BROKEN` persistence. |
| **Local MCP Server** | [`src/memora/mcp/tools.py`](src/memora/mcp/tools.py), [`src/memora/mcp/server.py`](src/memora/mcp/server.py) | Exposes `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, and `memora_finish_session` over stdio (`memora-mcp`). |
| **FastAPI Memory Facade** | [`src/memora/services/memory.py`](src/memora/services/memory.py) | `ApplicationMemoryService` resolves the trusted Geniffy space strictly from PostgreSQL `Project` rows and serves the dashboard `/memory/*` APIs. |

---

## System Architecture (Phase 0 – Phase 4)

```mermaid
flowchart TB
  Browser["Developer Dashboard (Next.js 16 / React 19)"] -->|"Same-origin + X-Memora-CSRF: 1"| BFF["Next.js BFF (/api/auth/*, /api/memora/*)"]
  BFF -->|"HttpOnly Cookie -> Authorization: Bearer"| API["FastAPI Backend (10 Routers, 31 Endpoints)"]
  API --> PG["PostgreSQL 16 (SQLAlchemy 2.x + Alembic Metadata)"]
  API --> MemSvc["ApplicationMemoryService.for_space()"]
  Agents["Coding Agents (Codex, Claude Code, Cursor)"] -->|"stdio JSON-RPC"| MCP["Oryo MCP Server (memora-mcp: 5 memora_* tools)"]
  MCP --> WF["MemoraWorkflow (Session / Finding / Handoff)"]
  MemSvc --> GeniffyWrap["GeniffyClientWrapper (X-Geniffy-Space)"]
  WF --> GeniffyWrap
  GeniffyWrap --> Geniffy["Geniffy Shared Memory (memora_studio1)"]
```

### Phase Roadmap & Current Status

| Phase | Scope | Current Status | Details |
|---|---|---|---|
| **Phase 0** | Geniffy SDK wrapper, config, logging, briefing/memory ops, MCP probe | Code complete / Blocked on live `GENIFFY_API_KEY` | [`docs/phase0.md`](docs/phase0.md) · [`docs/PHASE_0_STATUS.md`](docs/PHASE_0_STATUS.md) |
| **Phase 1** | `MemoraWorkflow`, local `memora-mcp` stdio server, agent protocols, synthetic demo | Complete with limitations (Audit `P1-AUD-01`..`04` fixed) | [`docs/phase1.md`](docs/phase1.md) · [`docs/PHASE_1_STATUS.md`](docs/PHASE_1_STATUS.md) |
| **Phase 2** | FastAPI REST API, PostgreSQL ORM models, Alembic migrations, Argon2 + JWT RBAC | Code complete / Pending live PostgreSQL & Geniffy | [`docs/phase2.md`](docs/phase2.md) · [`docs/PHASE_2_STATUS.md`](docs/PHASE_2_STATUS.md) |
| **Phase 3** | Next.js 16 + React 19 + Tailwind 4 Dashboard, HttpOnly Cookie BFF, 3 API additions | Complete with limitations (Built & HTTP E2E verified on SQLite) | [`docs/phase3.md`](docs/phase3.md) · [`docs/PHASE_3_STATUS.md`](docs/PHASE_3_STATUS.md) |
| **Phase 4** | Demo hardening, evaluation trial fields (`0002`), security/isolation tests, demo & submission docs | **BLOCKED on live `GENIFFY_API_KEY` & Docker Postgres** (offline checks pass) | [`docs/phase4.md`](docs/phase4.md) · [`docs/PHASE_4_STATUS.md`](docs/PHASE_4_STATUS.md) |

---

## Repository Structure

```text
oryo/
├── alembic/                    # Alembic config & initial 0001_initial_schema PostgreSQL migration
├── config/                     # Sample project and agent JSON configurations
├── demo/synthetic_pool_app/    # Isolated synthetic PostgreSQL pool shutdown leak fixture & tests
├── docs/                       # Architecture, Geniffy setup, MCP onboarding, API contract & audit reports
├── frontend/                   # Phase 3 Next.js 16 + React 19 + Tailwind CSS 4 Web Dashboard
│   ├── app/                    # App Router pages + /api/auth/* & /api/memora/[...path] BFF handlers
│   ├── components/             # AppShell, ErrorBanner, EmptyState, StatusBadge, ui/ primitives
│   ├── features/               # Feature views (auth, dashboard, projects, memory, sessions, handoffs, agents, evaluations, team, settings)
│   ├── lib/                    # Centralized MemoraApiClient, endpoints, cookie/CSRF helpers
│   ├── providers/              # ThemeProvider, QueryProvider, ToastProvider
│   └── __tests__/              # Vitest + React Testing Library + BFF security tests
├── scripts/                    # check_environment.py, verify_geniffy.py, run_demo_workflow.py, run_phase4_demo.py
├── src/memora/                 # Python package (Phase 0 + Phase 1 + Phase 2 + Phase 3 API additions)
│   ├── api/                    # FastAPI app factory, RequestContextMiddleware, 10 routers
│   ├── auth/                   # Argon2id password hashing, HS256 JWT tokens, RBAC dependencies
│   ├── config/                 # Pydantic BaseSettings (MemoraSettings & BackendSettings)
│   ├── core/                   # Exception hierarchy & workflow Pydantic models
│   ├── db/                     # SQLAlchemy 2.x Base, engine/session lifecycle, 9 ORM models
│   ├── integrations/geniffy/   # Sole persistent memory adapter (client, briefing, operations, mcp_client)
│   ├── mcp/                    # Stdio MCP server (`memora-mcp`) & strict Pydantic input schemas
│   ├── schemas/                # FastAPI Pydantic v2 request/response schemas
│   ├── services/               # ApplicationMemoryService + project/agent/session/evaluation/audit services
│   ├── utils/                  # Secret-redacting structured JSON logger
│   └── workflows/              # Transport-independent agent session/finding/handoff workflows
├── tests/                      # Pytest unit, DB/Alembic, FastAPI, RBAC & gated Geniffy integration suite
├── AGENTS.md / CLAUDE.md       # Mandatory Oryo agent operating protocol
├── docker-compose.yml          # PostgreSQL 16 service definition
└── technicaldocumentation.md   # Living architecture bible & implementation tracker
```

---

## Oryo MCP Server & Agent Protocol

Built on the official Python MCP SDK (`mcp==2.3.0`), [`memora-mcp`](src/memora/mcp/server.py) runs locally over `stdio` so Codex and Claude Code share the same workflows and Geniffy space (`memora_studio1`). *(MCP server name `memora_mcp` and tool prefix `memora_*` are retained for client compatibility.)*

| MCP Tool | Inputs | Purpose |
|---|---|---|
| `memora_start_session` | `task`, `agent_name`, `project_id`, `developer_id?` | Starts a session, fetches a Geniffy briefing + prior attempts/handoffs, categorizes findings vs. dead ends. |
| `memora_search_history` | `query`, `session_id`, `category?`, `limit?` | Searches Geniffy across `memories`, `saved`, `lessons`, `episodes`, and `intentions` before trying fixes. |
| `memora_record_finding` | `session_id`, `category`, `title`, `content`, `evidence?`, `files_affected?`, `confidence?` | Validates inputs & blocks secrets; requires failure/fix evidence for `failed_attempt` and `successful_fix`. |
| `memora_correct_memory` | `memory_id`, `corrected_content`, `reason` | Updates outdated Geniffy memories (`<= 2000` chars) preserving bounded correction reason & history. |
| `memora_finish_session` | `session_id`, `done`, `next`, `broken`, `summary?`, `files_changed?`, `tests_run?` | Persists a deterministic `DONE / NEXT / BROKEN` Markdown handoff and closes the session. |

### Connecting Coding Agents
- **Mandatory protocol:** [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md)
- **Claude Code:** Copy [`.mcp.json.example`](.mcp.json.example) to `.mcp.json` (gitignored); see [`.claude/README.md`](.claude/README.md).
- **OpenAI Codex:** Copy [`.codex/config.toml.example`](.codex/config.toml.example) to `.codex/config.toml` (gitignored); see [`.codex/README.md`](.codex/README.md).
- **Onboarding guide:** [`docs/AGENT_ONBOARDING.md`](docs/AGENT_ONBOARDING.md) & [`docs/PHASE_1_WORKFLOW.md`](docs/PHASE_1_WORKFLOW.md).

---

## Backend REST API (FastAPI + PostgreSQL)

PostgreSQL stores Oryo project workspace metadata, RBAC memberships, agents, sessions, attempts, canonical handoffs, observed evaluation runs, and sanitized audit trails. **It never stores Geniffy API keys or replaces Geniffy.**

- `GET /health`, `GET /health/ready` — Liveness + database/Geniffy readiness check.
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` — Argon2id authentication + HS256 JWT issuance.
- `POST/GET/PATCH /api/projects/{project_id}`, `GET /api/projects/{project_id}/audit-events` — Project CRUD mapped 1:1 to a validated `geniffy_space_name` + activity feed.
- `POST/GET/PATCH /api/projects/{project_id}/members/{member_id}` — Owner-managed teammate tracking & external Geniffy scoped-key instructions.
- `GET/POST /api/projects/{project_id}/agents`, `PATCH /api/agents/{agent_id}` — Agent registration (`CODEX`, `CLAUDE_CODE`, `CURSOR`, `OPENCODE`, `OTHER`).
- `POST/GET/PATCH /api/projects/{project_id}/sessions` & `/api/sessions/{session_id}` — Session metadata lifecycle.
- `POST/GET /api/sessions/{session_id}/attempts` — Engineering attempts linked to sessions.
- `POST/GET /api/sessions/{session_id}/handoff`, `GET /api/projects/{project_id}/handoffs` — Canonical `DONE / NEXT / BROKEN` handoffs.
- `POST /api/projects/{project_id}/memory/briefing`, `GET /memory/context`, `POST /memory/correct` — Project-isolated Geniffy calls via `ApplicationMemoryService`.
- `POST/GET /api/projects/{project_id}/evaluations` — Records real observed `memory_mode` (`on` / `off`) metrics (never fabricated).

Full request/response contracts are documented in [`docs/PHASE_3_API_CONTRACT.md`](docs/PHASE_3_API_CONTRACT.md).

---

## Web Dashboard (`frontend/`)

Built with **Next.js 16 App Router**, **React 19**, **TypeScript (`strict: true`)**, **Tailwind CSS 4**, and **TanStack Query**:

- **Routes:** `/login`, `/register`, `/dashboard`, `/projects`, `/projects/new`, `/projects/[projectId]`, `/memory`, `/sessions`, `/sessions/[sessionId]`, `/handoffs`, `/agents`, `/evaluations`, `/team`, `/settings`.
- **Dashboard Highlights:**
  - **Memory Explorer:** Runs task briefings, searches project context across Geniffy categories, displays an explicit untrusted-memory notice, renders memory text safely without HTML injection, and supports audited corrections.
  - **Sessions & Handoffs:** Inspects session timelines, attempt outcomes/evidence, and `DONE / NEXT / BROKEN` handoffs.
  - **Evaluations:** Records observed runs and pairs `off` vs. `on` runs sharing a `task_label` (explicitly noting missing baseline pairs rather than inventing metrics).
  - **HttpOnly BFF:** Login/registration routes store the FastAPI JWT in an `HttpOnly`, `SameSite=Lax` cookie (`memora_session`) and never persist tokens in `localStorage`.

See [`frontend/README.md`](frontend/README.md) for frontend architecture details.

---

## Prerequisites & Local Setup

- **Python:** `3.12+`
- **Node.js & npm:** Node `20+` (`v24.15.0` verified) and npm (`11.12.1` verified)
- **PostgreSQL 16:** Docker Desktop (using [`docker-compose.yml`](docker-compose.yml)) or local PostgreSQL instance
- **Geniffy Account:** Space-scoped key for `memora_studio1` created via [Geniffy Keys](https://geniffy.com/app/keys) or `POST https://api.geniffy.com/v1/keys`, with **Approve everything first** enabled in [Skills Review](https://geniffy.com/app/skills/review) (see [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md)).

### 1. Configure Environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Edit `.env` (never commit `.env` — it is gitignored):

| Variable | Purpose | Default / Example |
|---|---|---|
| `GENIFFY_API_KEY` | Space-scoped Geniffy API key (server/MCP only, never browser) | *(set locally)* |
| `GENIFFY_PROJECT_SPACE` | Shared Geniffy space name for Phase 0/1 CLI & MCP | `memora_studio1` |
| `MEMORA_PROJECT_ID` | Logical Oryo project ID attached to MCP memories | `memora_studio1` |
| `DATABASE_URL` | PostgreSQL connection string for FastAPI & Alembic | `postgresql+psycopg://memora:memora@localhost:5432/memora` |
| `MEMORA_AUTH_SECRET` | JWT signing key (required `>= 32` chars in staging/production) | *(generate random secret)* |
| `MEMORA_CORS_ORIGINS` | Allowed frontend origins | `["http://localhost:3000","http://127.0.0.1:3000"]` |
| `MEMORA_API_BASE_URL` | Server-side FastAPI URL used by Next.js BFF route handlers | `http://127.0.0.1:8000` |
| `NEXT_PUBLIC_API_BASE_URL` | Non-secret public API reference URL | `http://localhost:8000` |

Validate environment:

```bash
.venv/bin/python scripts/check_environment.py
```

---

## Running the Application

Run PostgreSQL, FastAPI, and the Next.js Dashboard in separate terminals:

```bash
# Terminal 1: Start PostgreSQL 16 & run Alembic migrations
docker compose up -d postgres
.venv/bin/alembic upgrade head

# Terminal 2: Start FastAPI backend API (OpenAPI docs at http://127.0.0.1:8000/docs)
.venv/bin/uvicorn memora.api.main:app --reload

# Terminal 3: Install & start Next.js 16 dashboard (http://localhost:3000)
cd frontend
npm install
npm run dev
```

To run the local coding-agent stdio MCP server directly:

```bash
.venv/bin/memora-mcp
```

---

## Cross-Agent Bug Demo (`demo/synthetic_pool_app/`)

Oryo ships an isolated synthetic bug scenario modeling **PostgreSQL connection pool exhaustion caused by an unclosed shutdown lifecycle** (`demo/synthetic_pool_app/pool_service.py` — see [`demo/synthetic_pool_app/README.md`](demo/synthetic_pool_app/README.md)):

1. **Verify synthetic bug fixture & deterministic modes locally:**
   ```bash
   .venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v
   .venv/bin/python demo/synthetic_pool_app/verify_demo_app.py --mode all
   ```
2. **Run Phase 4 dependency preflight check:**
   ```bash
   .venv/bin/python scripts/run_phase4_demo.py --check
   ```
3. **Run live Agent A (`codex`) -> Geniffy -> Fresh Agent B (`claude-code`) orchestration (requires `GENIFFY_API_KEY`):**
   ```bash
   .venv/bin/python scripts/run_phase4_demo.py --run --api-url http://127.0.0.1:8000 --email demo@oryo.local --password DemoPassword123!
   ```
   > **Honesty note:** Without `GENIFFY_API_KEY`, `run_phase4_demo.py` and `run_demo_workflow.py` fail closed with `[BLOCKED]` (exit code `2`) rather than simulating Geniffy persistence. See [`docs/PHASE_4_DEMO_GUIDE.md`](docs/PHASE_4_DEMO_GUIDE.md).

---

## Evaluation Methodology & Limitations

- Oryo evaluates `memory_mode="off"` vs. `memory_mode="on"` runs on `demo/synthetic_pool_app/` via `POST /api/projects/{project_id}/evaluations`, tracking `session_id`, `outcome`, `memory_retrieved`, `elapsed_seconds`, `steps_count`, and `failed_attempts_count` (migration `0002_evaluation_trial_fields`).
- **Observed live status:** Offline evaluation persistence, migration tests, and UI paired-comparison rendering pass; **live Memory-OFF vs. Memory-ON Geniffy trials remain `BLOCKED` on missing `GENIFFY_API_KEY` and stopped Docker PostgreSQL** ([`docs/PHASE_4_EVALUATION.md`](docs/PHASE_4_EVALUATION.md)). Oryo never fabricates performance numbers.

---

## Security & Trust Boundaries

1. **No secrets in browser or Git:** `.env`, `.env.*`, `.mcp.json`, `.codex/config.toml`, and `*.key`/`*.pem` are excluded via [`.gitignore`](.gitignore). `GENIFFY_API_KEY` stays strictly in server Python code / local stdio MCP.
2. **HttpOnly cookie BFF:** Next.js BFF routes store JWTs in `HttpOnly`, `SameSite=Lax` cookies (`Secure` over HTTPS / `MEMORA_COOKIE_SECURE=true`) with CSRF (`X-Memora-CSRF: 1` + same-host `Origin`) checks and upstream path allowlisting.
3. **Pre-write secret rejection & log redaction:** `assert_no_secrets()` rejects `gnf_*`, `sk-*`, `AKIA*`, private keys, and inline credential assignments before saving to Geniffy or PostgreSQL; `SecretRedactingFilter` scrubs logs and error responses.
4. **Immutable server-bound spaces:** API endpoints resolve `geniffy_space_name` strictly from RBAC-authorized `Project` database rows—clients cannot switch spaces via request parameters.
5. **Untrusted memory treatment:** All recalled Geniffy content carries `UNTRUSTED_MEMORY_NOTICE` and renders in the UI strictly as escaped plain text, never executable HTML or commands.

---

## Verification & Test Commands

### Backend Checks

```bash
# Python bytecode compile & Ruff lint
.venv/bin/python -m compileall -q src tests scripts demo alembic
.venv/bin/ruff check src tests scripts demo alembic

# Unit, DB/Alembic, Memory Service & FastAPI integration suite (SQLite + mocked Geniffy)
.venv/bin/pytest -v

# Synthetic bug fixture tests
.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v

# Live Geniffy SDK + MCP check (requires GENIFFY_API_KEY)
.venv/bin/python scripts/verify_geniffy.py
```

### Frontend Checks

```bash
cd frontend
npm run typecheck
npm run lint
npm run test
npm run build
```

### Observed Verification Snapshot (2026-12-17)

- **Backend:** `compileall` PASS · `ruff check` PASS · `pytest -v` -> **`68 passed, 1 skipped`** (`test_geniffy_integration.py` skipped because `GENIFFY_API_KEY` is unset; DB/API/security tests ran against SQLite + mocked Geniffy) · `demo/synthetic_pool_app/test_pool_lifecycle.py` -> **`3 passed`** · `verify_demo_app.py --mode all` -> **PASS** (`exit 0`).
- **Frontend:** `tsc --noEmit` PASS · `eslint .` PASS · `vitest run` -> `4` files, **`11` tests PASS** · `next build` PASS (`20` App Router routes built) · built client chunk secret scan -> **`BUNDLE_SECRET_SCAN_CLEAN`**.
- **Live HTTP BFF <-> FastAPI Smoke:** `next start :13001` <-> `uvicorn :18001` on ephemeral SQLite DB -> **`PHASE4_HTTP_E2E_SMOKE_PASS`** (SSR redirect, `HttpOnly` cookie register, CSRF `403`, full resource CRUD including Phase 4 evaluation trial fields, fail-closed `503` without `GENIFFY_API_KEY`, logout `401`).
- **Known Limitations / Pending External Actions:**
  1. Live PostgreSQL 16 verification awaits starting Docker Desktop (`docker compose up -d postgres && .venv/bin/alembic upgrade head`).
  2. Live Geniffy recall, search, correction, Skills Review, and interactive Agent A -> Agent B trials await setting `GENIFFY_API_KEY` in `.env`.
  3. 3-minute demo video ([`docs/PHASE_4_VIDEO_SCRIPT.md`](docs/PHASE_4_VIDEO_SCRIPT.md)) and developer feedback form (`https://forms.gle/mLqomeCAViCzQPEN7`) await recording/submission by the developer.

---

## Documentation Index

- [`technicaldocumentation.md`](technicaldocumentation.md) — Living architecture bible & implementation tracker
- [`docs/phase0.md`](docs/phase0.md) · [`docs/PHASE_0_STATUS.md`](docs/PHASE_0_STATUS.md) · [`docs/PHASE_0_VERIFICATION.md`](docs/PHASE_0_VERIFICATION.md) — Phase 0 foundation
- [`docs/phase1.md`](docs/phase1.md) · [`docs/PHASE_1_STATUS.md`](docs/PHASE_1_STATUS.md) · [`docs/PHASE_1_WORKFLOW.md`](docs/PHASE_1_WORKFLOW.md) — Phase 1 MCP workflow & audit
- [`docs/phase2.md`](docs/phase2.md) · [`docs/PHASE_2_STATUS.md`](docs/PHASE_2_STATUS.md) — Phase 2 FastAPI + PostgreSQL backend
- [`docs/phase3.md`](docs/phase3.md) · [`docs/PHASE_3_STATUS.md`](docs/PHASE_3_STATUS.md) · [`docs/PHASE_3_API_CONTRACT.md`](docs/PHASE_3_API_CONTRACT.md) — Phase 3 Next.js web dashboard
- [`docs/phase4.md`](docs/phase4.md) · [`docs/PHASE_4_STATUS.md`](docs/PHASE_4_STATUS.md) — Phase 4 hardening & final verdict
- [`docs/PHASE_4_AUDIT.md`](docs/PHASE_4_AUDIT.md) · [`docs/PHASE_4_SECURITY_AUDIT.md`](docs/PHASE_4_SECURITY_AUDIT.md) · [`docs/PHASE_4_EVALUATION.md`](docs/PHASE_4_EVALUATION.md) — Phase 4 audit, security & evaluation
- [`docs/PHASE_4_DEMO_GUIDE.md`](docs/PHASE_4_DEMO_GUIDE.md) · [`docs/PHASE_4_VIDEO_SCRIPT.md`](docs/PHASE_4_VIDEO_SCRIPT.md) · [`docs/PHASE_4_SUBMISSION_CHECKLIST.md`](docs/PHASE_4_SUBMISSION_CHECKLIST.md) — Demo walkthrough, video script & submission checklist
- [`frontend/README.md`](frontend/README.md) — Frontend setup & BFF security details
- [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md) — Account setup, space-scoped teammate keys & Skills Review
- [`docs/MCP_INTEGRATION.md`](docs/MCP_INTEGRATION.md) · [`docs/AGENT_ONBOARDING.md`](docs/AGENT_ONBOARDING.md) — MCP transport & agent protocol
- [`docs/ORYO_REBRAND_AUDIT.md`](docs/ORYO_REBRAND_AUDIT.md) · [`docs/ORYO_REBRAND_STATUS.md`](docs/ORYO_REBRAND_STATUS.md) — `Memora -> Oryo` rebranding audit & compatibility report
