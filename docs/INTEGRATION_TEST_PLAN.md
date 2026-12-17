# Oryo — Sequential Live Integration Test Plan

Run these phases strictly in order after configuring local files and external credentials. **Never skip preflight gates** — every live test below makes verifiable calls against PostgreSQL, Geniffy, FastAPI, Next.js BFF, or MCP agents without mocking.

---

## Stage 1 — Local Preflight & Unit Regression Baseline

### Step 1: Verify Python, Node, and Repository Config
- **Command:** `.venv/bin/python scripts/check_environment.py`
- **Expected:** Reports Python `3.12+`, `.gitignore` ignoring `.env`, and `Settings validated successfully` with `GENIFFY_API_KEY` redacted (`gnf_live...`). (Exit code `2` means `.env` or `GENIFFY_API_KEY` is still missing.)

### Step 2: Run Existing Backend & Frontend Automated Suites (Offline Baseline)
- **Commands:**
  ```bash
  .venv/bin/ruff check src tests scripts demo
  .venv/bin/pytest -v
  .venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v
  cd frontend && npm run typecheck && npm run test && npm run build
  ```
- **Expected:** `ruff`, `pytest` (all non-live tests pass; `test_geniffy_integration.py` executes once `GENIFFY_API_KEY` is present in shell), synthetic fixture tests pass (`3`), and Next.js `typecheck` / `vitest` / `build` succeed cleanly.

---

## Stage 2 — Level 1: PostgreSQL, Backend API & Dashboard Verification

### Step 3: Start PostgreSQL Container
- **Prerequisite:** Start **Docker Desktop**.
- **Commands:**
  ```bash
  docker compose up -d postgres
  docker compose exec postgres pg_isready -U memora -d memora
  ```
- **Expected:** `accepting connections` on `localhost:5432`.

### Step 4: Verify Alembic Migrations (Upgrade -> Downgrade -> Upgrade)
- **Commands:**
  ```bash
  .venv/bin/alembic upgrade head
  .venv/bin/alembic current
  ```
- **Expected:** `0002_evaluation_trial_fields (head)`. Verify all 9 tables (`users`, `projects`, `project_members`, `agents`, `sessions`, `attempts`, `handoffs`, `evaluation_runs`, `audit_events`) via `docker compose exec postgres psql -U memora -d memora -c '\dt'`. (Optional smoke test on a disposable DB: `alembic downgrade 0001_initial_schema && alembic upgrade head`.)

### Step 5: Start FastAPI Backend & Verify Health
- **Command:** `.venv/bin/uvicorn memora.api.main:app --host 127.0.0.1 --port 8000 --reload`
- **Health Check:** `curl -sS http://127.0.0.1:8000/health/ready`
- **Expected:** `database_reachable: true`, `geniffy_configured: true` (after Level 2 `.env` setup).

### Step 6: Start Next.js Dashboard & Verify BFF Auth + Isolation
- **Prerequisite:** Create `frontend/.env.local` (`MEMORA_API_BASE_URL=http://127.0.0.1:8000`, `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`).
- **Command:** `cd frontend && npm run dev`
- **Manual UI Checks (`http://localhost:3000`):**
  1. Register User A at `/register`, verify redirect to `/dashboard` and `HttpOnly` `memora_session` cookie (absent from `localStorage`).
  2. Create Project `oryo-demo` (space `memora_studio1`), register Agents (`codex`, `claude-code`), create Session, log Attempt + Handoff + Evaluation Run.
  3. Register User B in an incognito window and verify User B receives HTTP `403` / access denied when attempting to access User A's project URL.

---

## Stage 3 — Level 2: Live Geniffy Memory & Local MCP Verification

### Step 7: Verify Live Geniffy Authentication, MCP Endpoint & Skills Review
- **Command:**
  ```bash
  set -a && source .env && set +a
  .venv/bin/python scripts/verify_geniffy.py
  ```
- **Expected:**
  1. `GET /v1/me` succeeds with `space='memora_studio1'` and `limited=True` (proving space-scoped key).
  2. Streamable HTTP handshake + `tools/list` succeeds on `https://api.geniffy.com/mcp`.
  3. `briefing_full`, `memories.add` + `sources.wait`, `GET /v1/review`, independent SDK `search`, MCP `search`, and `memories.correct` all report `[PASS]`.
  4. Verify in [https://geniffy.com/app/skills/review](https://geniffy.com/app/skills/review) that **`memora_studio1`** has **"Approve everything first"** enabled.

### Step 8: Run Live Cross-Session Pytest Integration Test
- **Command:** `.venv/bin/pytest tests/test_geniffy_integration.py -v`
- **Expected:** `1 passed` (no longer skipped) — verifies Agent A writes a `FAILED_ATTEMPT` + handoff and a fresh Agent B `GeniffyClientWrapper` retrieves the marker.

### Step 9: Verify Memora Local Stdio MCP Server Startup & Fail-Closed Guard
- **Commands:**
  ```bash
  env -u GENIFFY_API_KEY .venv/bin/memora-mcp   # Must exit non-zero (code 2) cleanly with no key
  set -a && source .env && set +a && timeout 2 .venv/bin/memora-mcp || true
  ```
- **Expected:** Fail-closed exit code `2` when `GENIFFY_API_KEY` is missing; clean startup log when configured.

### Step 10: Run End-to-End Automated Two-Agent Workflow Scripts
- **Command:** `.venv/bin/python scripts/run_demo_workflow.py`
- **Note on `scripts/run_phase4_demo.py`:** Before running `run_phase4_demo.py --check/--run` live, address or inspect the preflight attribute mismatch noted in `docs/ENVIRONMENT_READINESS_REPORT.md` (`auth.user_id` / `review.available` in `run_phase4_demo.py` lines 89–93).

### Step 11: Verify Dashboard Memory Explorer Against Live Geniffy
- Open `/projects/<id>/memory` in `http://localhost:3000`:
  1. Request a task briefing (verify marker written in Step 7/8/10 appears with the untrusted-context banner).
  2. Search project history.
  3. Correct a memory note (`PATCH` through `/api/memora/...`) and confirm the audit event appears on the Overview/Audit timeline.

---

## Stage 4 — Level 3: Real Multi-Agent Verification (Antigravity <-> Kiro)

### Step 12: Verify Kiro & Antigravity MCP Registration (Zero Extra Credentials)
1. Confirm root `.env` contains your valid `memora_studio1`-scoped `GENIFFY_API_KEY`.
2. **Kiro IDE:** Open `/Users/ayush/Desktop/oryo` (`kiro .`). Confirm workspace `.kiro/settings/mcp.json` connects cleanly to `memora` and exposes all 5 tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`), and `.kiro/steering/oryo-protocol.md` is active.
3. **Antigravity IDE:** Reload / check **Additional Options (...) > MCP Servers** for `.agents/plugins/oryo-memora/mcp_config.json` (if your Antigravity build uses global config only, merge its `memora` entry into `~/.gemini/config/mcp_config.json`). Confirm `AGENTS.md` and all 5 `memora_*` tools appear.

### Step 13: Agent A (Antigravity) Fresh Session — Discover, Fail, Fix, Record & Handoff
1. Start a fresh Antigravity session in `/Users/ayush/Desktop/oryo`.
2. Prompt Agent A to investigate `demo/synthetic_pool_app/` connection pool exhaustion, follow `AGENTS.md` (`agent_name: "antigravity"`), record both the failed attempt (`raising max_connections` / `lowering idle_timeout`) and verified fix with `memora_record_finding`, and end with `memora_finish_session` (`DONE`, `NEXT`, `BROKEN`).
3. Capture Agent A's `session_id`, returned `source_id`s, and confirmation `persisted: true`. Start no continuation from that chat.

### Step 14: Agent B (Kiro IDE) Fresh Session — Retrieve & Change Behavior
1. Open a genuinely fresh Kiro chat session in `/Users/ayush/Desktop/oryo` with **zero pasted context from Agent A**.
2. Prompt Agent B with a follow-up task on `demo/synthetic_pool_app/` (Kiro follows `.kiro/steering/oryo-protocol.md` with `agent_name: "kiro"`).
3. Confirm Agent B calls `memora_start_session` + `memora_search_history`, cites Agent A's `memora_studio1` failed-attempt finding, avoids repeating that dead end, runs `pytest`, records its finding, and calls `memora_finish_session`.

### Step 15: Record Memory-OFF vs Memory-ON Evaluation Trials
- Run comparable controlled trials on `demo/synthetic_pool_app/` (`memory-off` vs `memory-on`) and post results via FastAPI `POST /api/projects/{project_id}/evaluations` (or Dashboard Evaluations page).
- Inspect Overview, Sessions, Handoffs, Memory Explorer, and Evaluations in the dashboard to confirm complete end-to-end observability.
