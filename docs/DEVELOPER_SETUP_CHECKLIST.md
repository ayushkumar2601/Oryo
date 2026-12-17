# Oryo — Developer Pre-Testing Setup Checklist

Complete sections **A -> F** in order before beginning live integration tests.

---

## A. Local Files & Environment Setup

- [ ] **Create root `.env` from template:** `cp .env.example .env` (never commit `.env`; confirm `.gitignore` contains `.env` and `.env.*`).
- [ ] **Create `frontend/.env.local`:** Add `MEMORA_API_BASE_URL=http://127.0.0.1:8000` and `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` (and keep `MEMORA_COOKIE_SECURE` unset or `false` on local `http://localhost:3000`).
- [ ] **Generate stable local JWT secret:** Run `openssl rand -hex 32` and set `MEMORA_AUTH_SECRET=<output>` in root `.env`.
- [ ] **Confirm PostgreSQL env settings in root `.env`:** Ensure `DATABASE_URL=postgresql+psycopg://memora:memora@localhost:5432/memora` matches Docker Compose defaults (or set matching `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`).
- [ ] **Verify shared project identifiers in root `.env`:** Keep `GENIFFY_PROJECT_SPACE=memora_studio1` and `MEMORA_PROJECT_ID=memora_studio1`.

---

## B. Infrastructure & Database Startup

- [ ] **Start Docker Desktop** and verify `docker info` succeeds cleanly.
- [ ] **Start PostgreSQL 16:** Run `docker compose up -d postgres`.
- [ ] **Verify database readiness:** Run `docker compose exec postgres pg_isready -U memora -d memora`.
- [ ] **Apply Alembic migrations:** Run `.venv/bin/alembic upgrade head` and verify `.venv/bin/alembic current` reports `0002_evaluation_trial_fields (head)`.
- [ ] **Install frontend packages (already installed, verify if clean checkout):** `cd frontend && npm install`.

---

## C. Geniffy Account & Shared Space Provisioning

- [ ] **Sign up / sign in to Geniffy:** [https://geniffy.com/app?signup=1](https://geniffy.com/app?signup=1).
- [ ] **Note account region:** Verify whether your account uses India/default (`GENIFFY_REGION=in` -> `https://api.geniffy.com`) or EU (`GENIFFY_REGION=eu` -> `https://eu.api.geniffy.com`).
- [ ] **Create temporary admin key:** Generate one account-level key at [https://geniffy.com/app/keys](https://geniffy.com/app/keys) (keep ONLY in admin terminal during key minting; never commit or share).
- [ ] **Mint space-scoped key(s) for `memora_studio1`:** Call `POST https://api.geniffy.com/v1/keys` with `{"space": "memora_studio1", "name": "codex-agent", "expires_at": "2027-06-30"}` (and a second key `claude-code-agent` for Agent B).
- [ ] **Populate root `.env`:** Set `GENIFFY_API_KEY=<space-scoped-gnf_live-key>` (never paste into chat!).
- [ ] **Enable Skills Review:** Open [https://geniffy.com/app/skills/review](https://geniffy.com/app/skills/review) -> select `memora_studio1` -> turn on **"Approve everything first"**.
- [ ] **Run Geniffy verification:**
  - [ ] `.venv/bin/python scripts/check_environment.py` -> exit code `0`.
  - [ ] `.venv/bin/python scripts/verify_geniffy.py` -> all live checks `[PASS]` and `limited=True`.

---

## D. Coding Agents Setup (Zero-Cost Kiro <-> Antigravity Primary Path)

- [ ] **Kiro IDE (workspace files pre-configured):**
  - [ ] Confirm `.kiro/settings/mcp.json` and `.kiro/steering/oryo-protocol.md` are present (no API key hardcoded; `memora.mcp.server` reads `GENIFFY_API_KEY` from root `.env`).
  - [ ] Open `/Users/ayush/Desktop/oryo` in Kiro (`kiro .`) and verify the `memora` MCP server lists all 5 `memora_*` tools.
- [ ] **Antigravity IDE (workspace plugin pre-configured):**
  - [ ] Confirm `.agents/plugins/oryo-memora/plugin.json` and `.agents/plugins/oryo-memora/mcp_config.json` are present (plus [AGENTS.md](../AGENTS.md) rules).
  - [ ] Check **Additional Options (...) > MCP Servers** in Antigravity and confirm `memora` is connected (or copy the `memora` entry into `~/.gemini/config/mcp_config.json` if needed by your build).
- [ ] **Optional extra free agents (Gemini CLI / Ollama):** Already installed (`gemini` `0.46.0`, `ollama` with `qwen3:14b` / `qwen2.5-coder:7b-instruct`); configure `.gemini/settings.json` only if adding a third client.
- [ ] **Optional paid CLIs (Codex / Claude Code):** Skip unless using paid subscriptions/API keys.

---

## E. Security Verification Checklist

- [ ] Confirm `.gitignore` excludes `.env`, `.env.*` (except `*.example`), `.mcp.json`, `.kiro/settings/mcp.json`, `.agents/plugins/*/mcp_config.json`, `.codex/config.toml`, `.codex/auth.json`, and `.claude/*.local.*`.
- [ ] Confirm `git status` shows **zero** secret or local env files staged/untracked without ignore rules.
- [ ] Confirm `GENIFFY_API_KEY` and `MEMORA_AUTH_SECRET` do **not** appear anywhere in `frontend/.env.local` or `NEXT_PUBLIC_*`.
- [ ] Confirm you are using a **space-scoped** (`limited=True`) Geniffy key in `.env` and agent shells, **not** your unrestricted account-level admin key.
- [ ] Confirm `memora-mcp` fails closed (exit code `2`) when `GENIFFY_API_KEY` is unset.

---

## F. Ready-to-Test Smoke Commands

- [ ] Backend API: `.venv/bin/uvicorn memora.api.main:app --reload` -> `curl http://127.0.0.1:8000/health/ready`.
- [ ] Frontend UI: `cd frontend && npm run dev` -> open `http://localhost:3000/login`.
- [ ] Live Geniffy pytest: `.venv/bin/pytest tests/test_geniffy_integration.py -v`.
- [ ] Live scripted workflow: `.venv/bin/python scripts/run_demo_workflow.py`.
