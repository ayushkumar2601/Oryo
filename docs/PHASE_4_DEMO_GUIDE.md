# Oryo — Phase 4 Repeatable Demo Guide

This guide walks through reproducing the complete **Agent A -> Save -> End Session -> Fresh Agent B -> Retrieve -> Avoid Dead End -> Inspect Dashboard** demonstration for **Oryo** cleanly and safely.

---

## 1. Prerequisites

- Python `3.12+` with `.venv` installed (`pip install -e ".[dev]"`)
- Node.js `20+` & npm (`cd frontend && npm install`)
- Docker Desktop running (for PostgreSQL 16 via `docker-compose.yml`)
- A Geniffy account & space-scoped API key for `memora_studio1` (`https://geniffy.com/app/keys` or `POST /v1/keys`)
- Geniffy Skills Review enabled (`Approve everything first` at `https://geniffy.com/app/skills/review`)
- Coding agents: Claude Code CLI (`claude`) and/or OpenAI Codex CLI (`codex`)

---

## 2. Environment Setup

```bash
cp .env.example .env
```

Set these required values inside `.env` (never commit `.env`):

```env
GENIFFY_API_KEY=<your-space-scoped-geniffy-key>
GENIFFY_PROJECT_SPACE=memora_studio1
MEMORA_PROJECT_ID=memora_studio1
DATABASE_URL=postgresql+psycopg://memora:memora@localhost:5432/memora
MEMORA_AUTH_SECRET=<random-string-at-least-32-characters>
MEMORA_CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000"]
MEMORA_API_BASE_URL=http://127.0.0.1:8000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

Configure agent MCP files locally (both gitignored):
- Claude Code: copy `.mcp.json.example` -> `.mcp.json`
- Codex: copy `.codex/config.toml.example` -> `.codex/config.toml`

---

## 3. Start Full Stack

```bash
# Terminal 1: PostgreSQL + Alembic migrations
docker compose up -d postgres
.venv/bin/alembic upgrade head

# Terminal 2: FastAPI backend (http://127.0.0.1:8000)
.venv/bin/uvicorn memora.api.main:app --reload

# Terminal 3: Next.js 16 dashboard (http://localhost:3000)
cd frontend && npm run dev
```

Verify all preflight checks before running the live demo:

```bash
.venv/bin/python scripts/run_phase4_demo.py --check --api-url http://127.0.0.1:8000
```

---

## 4. Two-Agent Workflow Demonstration

### Automated Orchestration Option (real Geniffy SDK + fresh client isolation + optional Dashboard sync)

```bash
.venv/bin/python scripts/run_phase4_demo.py \
  --run \
  --api-url http://127.0.0.1:8000 \
  --email demo@oryo.local \
  --password DemoPassword123! \
  --wait-seconds 10
```

This creates a unique `PHASE4_<HEX>` tag, executes Agent A (`codex`), records the verified dead end & fix into Geniffy, closes Agent A completely, waits for indexing, opens a fresh Agent B (`claude-code`) wrapper, asserts `run_tag` is retrieved from Geniffy, confirms `verify_demo_app.py --mode fixed` passes with 0 repeated failures, and writes sessions/attempts/handoffs/evaluation metadata to FastAPI/PostgreSQL.

### Interactive CLI Option (Real Codex & Claude Code Sessions)

1. **Agent A (Codex):** Start a fresh Codex session in `/Users/ayush/Desktop/oryo`. Prompt:
   > Call `memora_start_session` for task `Fix SyntheticAppLifecycle PoolExhaustedError across restarts` on project `memora_studio1`. Inspect `demo/synthetic_pool_app/pool_service.py`, run `demo/synthetic_pool_app/verify_demo_app.py --mode larger-pool-dead-end` and `--mode fixed`, record the failed approach (`failed_attempt`) and verified fix (`successful_fix`) via `memora_record_finding`, and end with `memora_finish_session`.
2. **Close Agent A completely** (exit session/terminal). Wait ~10–30 seconds for Geniffy source learning.
3. **Agent B (Fresh Claude Code session):** Start `claude` in a brand-new terminal **without mentioning the pool fix or `max_connections`**. Prompt:
   > Start an Oryo session (`memora_start_session`) for task `Fix SyntheticAppLifecycle PoolExhaustedError across restarts` on project `memora_studio1`, call `memora_search_history` for `PoolExhaustedError`, summarize what previous failed approach you retrieved, verify `demo/synthetic_pool_app/test_pool_lifecycle.py` passes, record your confirmation, and finish with `memora_finish_session`.

---

## 5. Dashboard Walkthrough

1. Open `http://localhost:3000` and sign in.
2. Open **Overview (`/dashboard`)** -> verify accessible project count, Agent A + Agent B sessions, canonical handoff preview, and audit activity events.
3. Open **Memory Explorer (`/projects/[id]/memory`)** -> search `PoolExhaustedError` or `PHASE4_`, confirm untrusted-memory warning notice appears and retrieved findings render as plain text; test **Correct** modal if refining a note.
4. Open **Sessions & Handoffs** -> verify Agent A's two attempts (`failed` + `succeeded`), Agent B's session, and canonical `DONE / NEXT / BROKEN` cards.
5. Open **Evaluations** -> verify observed `on` vs. `off` comparison runs.

---

## 6. Troubleshooting & Cleanup

- **`[BLOCKED] geniffy_api_key: Field required`**: `.env` is missing or `GENIFFY_API_KEY` is blank/placeholder.
- **Briefing returns empty immediately after write**: Re-run search after 15–30s (`sources.wait`) because Geniffy extracts atomic facts asynchronously.
- **Database connection refused**: Ensure Docker Desktop is running (`docker compose up -d postgres`) and migrations ran (`.venv/bin/alembic upgrade head`).
- **Cleanup:** Synthetic database containers can be reset via `docker compose down -v`. Do not delete shared production/team Geniffy spaces unless intentionally testing disposable spaces.
