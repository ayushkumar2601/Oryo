# Memora — Shared Memory Infrastructure for Coding Agents

**Memora** is shared memory infrastructure for multi-agent engineering workflows (Studio1 Buildathon 2026 — PS-05). Coding agents (Codex, Claude Code) share one **Geniffy** project space (`memora_studio1`) through Memora's workflow layer, local stdio MCP server (`memora_mcp`), and FastAPI + PostgreSQL backend API.

---

## Architecture (Phase 0 + Phase 1 + Phase 2 + Phase 3)

```text
          Next.js 16 Dashboard (frontend/)
      [HttpOnly Cookie BFF + App Router UI]
                        │
                        ▼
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
   (SQLAlchemy 2.x)   (Shared Memory Store)
```

- **Phase 0 (`src/memora/integrations/geniffy/`, `src/memora/config/`, `src/memora/core/`, `src/memora/utils/`)**: Geniffy SDK wrapper, space-scoped access, secret-safe settings/logging, briefing/memory/correction ops, remote MCP probe.
- **Phase 1 (`src/memora/workflows/`, `src/memora/mcp/`)**: Agent workflow orchestration, 5 `memora_*` stdio MCP tools, `AGENTS.md`/`CLAUDE.md` operating protocol, and synthetic connection-pool demo fixture.
- **Phase 2 (`src/memora/api/`, `src/memora/auth/`, `src/memora/db/`, `src/memora/services/`, `src/memora/schemas/`, `alembic/`)**: FastAPI REST API, Argon2 + JWT auth, project isolation RBAC, PostgreSQL metadata models + Alembic migrations, and centralized `ApplicationMemoryService`.
- **Phase 3 (`frontend/`)**: Next.js 16 + React 19 + TypeScript + Tailwind CSS 4 web dashboard with `HttpOnly` cookie BFF, Memory Explorer, Session/Attempt/Handoff inspector, Agents, Evaluations comparison, Team instructions, and Settings.

**Geniffy is the sole persistent shared-memory provider.** PostgreSQL stores Memora product metadata and evaluation observations only.

---

## Local Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Configure `.env`:
- `GENIFFY_API_KEY`: space-scoped Geniffy key for `memora_studio1` (see [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md)).
- `DATABASE_URL`: PostgreSQL URL (default matches `docker-compose.yml`).
- `MEMORA_AUTH_SECRET`: strong random secret (required in `staging` / `production`).

Validate environment:
```bash
python scripts/check_environment.py
```

---

## Database & FastAPI Startup (Phase 2)

```bash
# Start PostgreSQL
docker compose up -d postgres

# Apply Alembic migrations
.venv/bin/alembic upgrade head

# Start FastAPI server
.venv/bin/uvicorn memora.api.main:app --reload
```

OpenAPI docs are served at `http://127.0.0.1:8000/docs` when running locally.

---

## Web Dashboard Startup (Phase 3)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. See [`frontend/README.md`](frontend/README.md) for frontend BFF cookie configuration (`MEMORA_API_BASE_URL` / `NEXT_PUBLIC_API_BASE_URL`) and verification scripts (`npm run typecheck`, `npm run lint`, `npm run test`, `npm run build`).

---

## MCP Setup for Codex & Claude Code (Phase 1)

- **Shared agent protocol**: [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md)
- **Claude Code**: [`.claude/README.md`](.claude/README.md) and [`.mcp.json.example`](.mcp.json.example)
- **Codex**: [`.codex/README.md`](.codex/README.md) and [`.codex/config.toml.example`](.codex/config.toml.example)

Run the local stdio MCP server directly:
```bash
.venv/bin/memora-mcp
```

---

## Testing & Verification

```bash
# Lint & unit/API/DB tests (mocked Geniffy; SQLite test DB)
.venv/bin/ruff check src tests scripts demo alembic
.venv/bin/pytest -v

# Synthetic connection-pool demo fixture tests
.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v

# Live Geniffy SDK + MCP verification (requires GENIFFY_API_KEY)
.venv/bin/python scripts/verify_geniffy.py

# Live cross-agent demo runner (requires GENIFFY_API_KEY; prints [BLOCKED] if unset)
.venv/bin/python scripts/run_demo_workflow.py
```

---

## Documentation Index

- [`technicaldocumentation.md`](technicaldocumentation.md) — Living architecture bible & implementation tracker
- [`docs/PHASE_0_VERIFICATION.md`](docs/PHASE_0_VERIFICATION.md) — Phase 0 audit & verification status
- [`docs/PHASE_1_STATUS.md`](docs/PHASE_1_STATUS.md) — Phase 1 audit, remediation log, & status
- [`docs/PHASE_2_STATUS.md`](docs/PHASE_2_STATUS.md) — Phase 2 backend, DB, auth, & API status
- [`docs/PHASE_3_API_CONTRACT.md`](docs/PHASE_3_API_CONTRACT.md) — Phase 3 REST API contract & gap audit
- [`docs/PHASE_3_STATUS.md`](docs/PHASE_3_STATUS.md) — Phase 3 web dashboard verification & status
- [`frontend/README.md`](frontend/README.md) — Web dashboard setup & verification commands
- [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md) — Space-scoped keys & Skills Review setup
- [`docs/PHASE_1_WORKFLOW.md`](docs/PHASE_1_WORKFLOW.md) — Phase 1 workflow & synthetic demo guide
- [`docs/AGENT_ONBOARDING.md`](docs/AGENT_ONBOARDING.md) — Coding agent protocol
