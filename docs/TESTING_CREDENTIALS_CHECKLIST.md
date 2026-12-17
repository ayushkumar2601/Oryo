# Oryo — Testing Credentials Checklist (By Verification Level)

Use this checklist to provide only the credentials needed for each stage of testing. Do **not** paste secrets into chat or commit `.env` / `.mcp.json` / `.codex/config.toml` files.

---

## Level 1 — Minimum Local Application Testing (Backend + Postgres + Dashboard)

**What you can test at Level 1:**
- PostgreSQL 16 startup + Alembic `0001_initial_schema` & `0002_evaluation_trial_fields` upgrade/downgrade
- FastAPI startup (`/health`, `/health/ready`, CORS, request ID middleware)
- User registration & login (`Argon2id` + HS256 JWT + Next.js `HttpOnly` `memora_session` cookie + CSRF guard)
- Project CRUD, project membership & RBAC isolation (`403` cross-user rejection)
- Agent registration, coding session lifecycle, attempt logging, `DONE / NEXT / BROKEN` handoffs, evaluation trial logging (`memory-off` vs `memory-on`), and audit events
- All Next.js dashboard pages & backend/frontend regression test suites (note: Memory Explorer briefing/search/correct will explicitly show `503` unconfigured Geniffy state until Level 2)

| Requirement | Source | Where to Place | Notes |
|---|---|---|---|
| **Docker Desktop running** | Local Docker app | System daemon | Required for `docker compose up -d postgres` |
| **`DATABASE_URL`** | Local Docker Postgres default | Root `.env` | `postgresql+psycopg://memora:memora@localhost:5432/memora` (or custom credentials matching `POSTGRES_*`) |
| **`MEMORA_AUTH_SECRET`** | Generate locally (`openssl rand -hex 32`) | Root `.env` | Strongly recommended even in `development` so `uvicorn --reload` does not log out dashboard cookies |
| **`MEMORA_ENV`** | Static config | Root `.env` | `development` |
| **`MEMORA_CORS_ORIGINS`** | Static config | Root `.env` | `["http://localhost:3000","http://127.0.0.1:3000"]` |
| **`MEMORA_API_BASE_URL` & `NEXT_PUBLIC_API_BASE_URL`** | Static config | `frontend/.env.local` | `http://127.0.0.1:8000` and `http://localhost:8000` |
| **External API keys needed?** | **None** | N/A | Level 1 requires **zero** external accounts, **zero** Geniffy keys, and **zero** LLM keys |

---

## Level 2 — Live Geniffy Memory & MCP Verification

**What Level 2 unlocks (on top of Level 1):**
- `python scripts/check_environment.py` passing config validation
- `python scripts/verify_geniffy.py` end-to-end live check (`/v1/me`, Streamable HTTP MCP `https://api.geniffy.com/mcp`, `briefing_full`, `memories.add`, `sources.wait`, `GET /v1/review`, independent search, and `memories.correct`)
- `pytest tests/test_geniffy_integration.py -v` live roundtrip (currently skipped when key is absent)
- `python scripts/run_demo_workflow.py` (Agent A `codex` -> Geniffy `memora_studio1` -> fresh Agent B `claude-code` workflow test)
- Memory Explorer live briefing, search, and memory correction inside the Oryo Dashboard
- Local stdio MCP server `.venv/bin/memora-mcp` connecting to real Geniffy storage

| Requirement | Source | Where to Place | Notes |
|---|---|---|---|
| **Geniffy Account** | `https://geniffy.com/app?signup=1` | External account | Free account creation; pick region (`in` -> `https://api.geniffy.com`, `eu` -> `https://eu.api.geniffy.com`) |
| **`ADMIN_GENIFFY_API_KEY`** | `https://geniffy.com/app/keys` | Ephemeral admin shell only (do NOT put in `.env` or `.mcp.json`) | Used once to mint space-scoped teammate/agent keys via `POST /v1/keys` |
| **`GENIFFY_API_KEY` (space-scoped)** | `POST https://api.geniffy.com/v1/keys` scoped to `memora_studio1` | Root `.env` + agent MCP shell env | Must be restricted to `memora_studio1` (`GET /v1/me` -> `"limited": true`) |
| **`GENIFFY_PROJECT_SPACE`** | Static config | Root `.env` | `memora_studio1` |
| **`MEMORA_PROJECT_ID`** | Static config | Root `.env` | `memora_studio1` |
| **`GENIFFY_REGION`** | Account region | Root `.env` | `in` (default) or `eu` |
| **`GENIFFY_MCP_URL`** | Official Geniffy MCP endpoint | Root `.env` | `https://api.geniffy.com/mcp` |
| **Skills Review toggle (Recommended)** | `https://geniffy.com/app/skills/review` | Geniffy dashboard UI | Select `memora_studio1` -> enable **"Approve everything first"** (`review_first`) |
| **LLM API keys needed?** | **None** | N/A | Level 2 tests Geniffy SDK/MCP and backend Memory Explorer directly without external LLM spend |

---

## Level 3 — Real Multi-Agent Testing (Zero-Cost Kiro + Antigravity Primary Path)

**What Level 3 unlocks (on top of Level 2):**
- Interactive fresh-session execution with **two separate real coding agents** at **\$0 extra LLM cost**:
  - **Agent A (`antigravity`)**: connects to `memora_mcp` via `.agents/plugins/oryo-memora/mcp_config.json` (or `~/.gemini/config/mcp_config.json`), discovers & fixes synthetic pool issue, records failed attempt + fix + `DONE/NEXT/BROKEN` handoff.
  - **Agent B (`kiro`)**: fresh Kiro IDE session (`/usr/local/bin/kiro`) connected via `.kiro/settings/mcp.json` + `.kiro/steering/oryo-protocol.md`, retrieves Agent A's findings from `memora_studio1`, avoids dead ends, verifies solution.
- Real `memory-off` vs `memory-on` evaluation trials logged to `/api/projects/{project_id}/evaluations` (using `AgentProvider.OTHER` for `kiro` / `antigravity`).

| Agent / Tool | Authentication & Billing | Local Config Needed | Extra API Key Needed? |
|---|---|---|---|
| **Kiro IDE (`/usr/local/bin/kiro`, ALREADY installed)** | Signed into Kiro directly | `.kiro/settings/mcp.json` + `.kiro/steering/oryo-protocol.md` (already created) + `GENIFFY_API_KEY` in root `.env` | **No** (\$0 extra) |
| **Antigravity IDE (ALREADY active)** | Signed into Antigravity directly | `.agents/plugins/oryo-memora/mcp_config.json` (or `~/.gemini/config/mcp_config.json`) + `AGENTS.md` + `GENIFFY_API_KEY` in root `.env` | **No** (\$0 extra) |
| **Gemini CLI (`gemini` `0.46.0`, optional free alternative)** | Personal Google login | `.gemini/settings.json` (`stdio` -> `.venv/bin/python -m memora.mcp.server`) | **No** (\$0 extra) |
| **Local Ollama (`ollama`, optional offline models)** | Local daemon (`qwen3:14b`, `qwen2.5-coder:7b-instruct`) | Point local MCP-capable client to `ollama` | **No** (\$0 extra) |
| **Optional: Codex / Claude Code (only if subscribed)** | ChatGPT Plus/Pro or Claude Pro/Max (or PAYG API key) | `.codex/config.toml` / `.mcp.json` | Optional — **skip** unless using paid accounts |

### Cost Implications for Level 3
- **Primary Kiro <-> Antigravity flow:** **\$0 extra LLM API spend** — both Kiro IDE and Antigravity IDE run with your existing free/local tool logins while sharing Geniffy (`memora_studio1`).
- **Important:** Do **not** purchase OpenAI (`OPENAI_API_KEY`) or Anthropic (`ANTHROPIC_API_KEY`) API credits for Oryo — neither the backend nor the Kiro <-> Antigravity demo uses them.
