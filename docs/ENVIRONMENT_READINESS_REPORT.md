# Oryo — Pre-Testing Environment, Credentials & Integration Readiness Report

- **Audit Date:** 2026-12-17
- **Repository Root:** `/Users/ayush/Desktop/oryo`
- **Shared Geniffy Space Target:** `memora_studio1`
- **Audit Mode:** Strictly read-only inspection (no application code, `.env`, `.gitignore`, schemas, or MCP tools modified)

---

## 1. Executive Summary

Oryo's codebase, mocked unit tests, FastAPI routes, PostgreSQL migrations, Next.js BFF frontend, and stdio MCP server are implemented and self-consistent. However, the **current developer workstation has not yet been provisioned with runtime infrastructure or external credentials**: Docker Desktop is stopped, no root `.env` or `frontend/.env.local` file exists, `GENIFFY_API_KEY` is unset, and `codex` CLI is missing from `PATH`. Live integration testing is therefore **blocked** at Level 1 (Docker stopped), Level 2 (no `GENIFFY_API_KEY`), and Level 3 (no `GENIFFY_API_KEY` + no `codex` CLI), though offline unit/UI suites run immediately.

---

## 2. Repository & Environment Inspection Findings

### Observed Workstation Runtime & Files
| Item | Observed State | Notes |
|---|---|---|
| Python (`.venv/bin/python`) | **PRESENT** (`Python 3.12.16`) | Satisfies `pyproject.toml` `>=3.12` |
| Node.js / npm | **PRESENT** (`v24.15.0` / `11.12.1`) | Satisfies Next.js 16 requirements |
| Root `.env` | **MISSING** | Only `.env.example` exists |
| `frontend/.env.local` / `frontend/.env.example` | **MISSING** | Frontend has neither `.env.example` nor `.env.local` |
| `.mcp.json` | **MISSING** | Only `.mcp.json.example` exists |
| `.codex/config.toml` | **MISSING** | Only `.codex/config.toml.example` exists |
| Docker Binary (`/usr/local/bin/docker`) | **PRESENT**, daemon **STOPPED** | `docker compose up -d postgres` cannot run until Docker Desktop starts |
| PostgreSQL CLI (`psql`) | **NOT INSTALLED** | Use `docker compose exec postgres psql` once container is running |
| Kiro IDE (`/usr/local/bin/kiro`) | **PRESENT** + workspace `.kiro/` configured | `.kiro/settings/mcp.json` & `.kiro/steering/oryo-protocol.md` ready |
| Antigravity IDE | **ACTIVE** + `.agents/plugins/oryo-memora/` configured | Workspace plugin + `AGENTS.md` ready (`~/.gemini/config/mcp_config.json` fallback optional) |
| Gemini CLI (`/opt/homebrew/bin/gemini`) / Ollama | **PRESENT** (`gemini` `0.46.0`, `ollama` w/ local models) | Optional free CLI/local LLM backups |
| Claude Code CLI (`/Users/ayush/.local/bin/claude`) | **PRESENT** (`2.1.181`) | Optional (skip if avoiding paid sub/API) |
| OpenAI Codex CLI (`codex`) | **NOT FOUND IN PATH** | Optional (skip when using Kiro <-> Antigravity) |
| Playwright | **NOT INSTALLED** | Browser UI can be tested manually or verified via Vitest |

### Shell Environment Presence Check (No Secret Values Printed)
All 25 audited environment variables (`GENIFFY_API_KEY`, `GENIFFY_PROJECT_SPACE`, `GENIFFY_REGION`, `GENIFFY_BASE_URL`, `GENIFFY_MCP_URL`, `GENIFFY_TIMEOUT_SECONDS`, `GENIFFY_MAX_RETRIES`, `MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_LOG_LEVEL`, `DATABASE_URL`, `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_ECHO`, `MEMORA_AUTH_SECRET`, `MEMORA_ACCESS_TOKEN_TTL_MINUTES`, `MEMORA_CORS_ORIGINS`, `MEMORA_API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL`, `MEMORA_COOKIE_SECURE`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) returned **`MISSING`** in the shell environment, and root `.env` is absent.

---

## 3. Geniffy Setup Requirements

- **Shared Space:** `memora_studio1` (`GENIFFY_PROJECT_SPACE=memora_studio1`, `MEMORA_PROJECT_ID=memora_studio1`).
- **Key Architecture:** Generate one account-level key at `https://geniffy.com/app/keys` (`ADMIN_GENIFFY_API_KEY`, admin terminal only) and use `POST https://api.geniffy.com/v1/keys` to mint **space-scoped** keys (`gnf_live_...`, `limited: true`) for backend/Codex/Claude Code. Do **not** rely on browser OAuth MCP login for team testing because OAuth connects only to personal memory.
- **Endpoints:** REST SDK (`https://api.geniffy.com` for `in`, `https://eu.api.geniffy.com` for `eu`) + Streamable HTTP MCP (`https://api.geniffy.com/mcp`).
- **Governance:** Enable **"Approve everything first"** (`review_first`) on space `memora_studio1` at `https://geniffy.com/app/skills/review`.

---

## 4. LLM Provider Requirements (Fact-Checked Against Codebase)

- **Oryo Backend & Frontend:** Use **zero** LLM provider SDKs (`openai`, `anthropic`, `google-genai`, `groq`, `ollama` are all absent from `pyproject.toml`, `frontend/package.json`, and `src/memora/`). Do **not** provision LLM API keys for FastAPI or Next.js.
- **Level 3 Multi-Agent Testing Only:** External coding agent CLIs (`claude` and `codex`) require their own model access:
  - **Claude Code:** Claude Pro/Max/Team subscription (OAuth login, with `ANTHROPIC_API_KEY` **unset**) **or** `ANTHROPIC_API_KEY` PAYG credits.
  - **Codex CLI:** ChatGPT Plus/Pro/Team subscription (OAuth login) **or** `OPENAI_API_KEY` PAYG credits (separate billing from ChatGPT Plus).

---

## 5. Coding Agent Configuration Requirements

- **Primary Zero-Cost Pair (Kiro <-> Antigravity):**
  - **Kiro IDE:** Installed (`/usr/local/bin/kiro`). Workspace `.kiro/settings/mcp.json` and `.kiro/steering/oryo-protocol.md` are configured to run `.venv/bin/python -m memora.mcp.server` reading `GENIFFY_API_KEY` from root `.env` (`agent_name: "kiro"`).
  - **Antigravity IDE:** Active. Workspace plugin `.agents/plugins/oryo-memora/` (`plugin.json` + `mcp_config.json`) and [AGENTS.md](file:///Users/ayush/Desktop/oryo/AGENTS.md) configure `memora_mcp` reading `GENIFFY_API_KEY` from root `.env` (`agent_name: "antigravity"`).
- **Optional Alternatives:** Free **Gemini CLI** (`0.46.0`) and **Ollama** (`qwen3:14b`, `qwen2.5-coder:7b-instruct`) are present locally; paid **Codex CLI** / **Claude Code** remain optional compatibility targets (`config/agents.example.json`).
- All agents invoke the same 5 `memora_mcp` compatibility tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`) against shared space `memora_studio1`.

---

## 6. Infrastructure & Runtime Requirements

- **PostgreSQL 16:** Managed via [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml) (`postgres:16-alpine`, port `5432`, default `memora`/`memora`/`memora`), requiring Docker Desktop running.
- **Alembic:** `0001_initial_schema` -> `0002_evaluation_trial_fields` against `DATABASE_URL`.
- **FastAPI:** `.venv/bin/uvicorn memora.api.main:app --reload` (`http://127.0.0.1:8000`).
- **Next.js 16 Dashboard:** `cd frontend && npm run dev` (`http://localhost:3000`).

---

## 7. Full Environment Variables Summary

Traceability and schema validation are documented in full in [docs/ENVIRONMENT_REQUIREMENTS.md](file:///Users/ayush/Desktop/oryo/docs/ENVIRONMENT_REQUIREMENTS.md). Key groups:
- **Geniffy (7 vars):** `GENIFFY_API_KEY` (secret), `GENIFFY_PROJECT_SPACE`, `GENIFFY_REGION`, `GENIFFY_BASE_URL`, `GENIFFY_MCP_URL`, `GENIFFY_TIMEOUT_SECONDS`, `GENIFFY_MAX_RETRIES`.
- **Database (4 vars + 3 Docker Compose vars):** `DATABASE_URL` (secret), `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `DB_ECHO`, plus Compose `POSTGRES_USER`, `POSTGRES_PASSWORD` (secret), `POSTGRES_DB`.
- **Backend Auth & Runtime (5 vars):** `MEMORA_AUTH_SECRET` (secret), `MEMORA_ACCESS_TOKEN_TTL_MINUTES`, `MEMORA_ENV`, `MEMORA_LOG_LEVEL`, `MEMORA_CORS_ORIGINS`, plus CLI/MCP `MEMORA_PROJECT_ID`.
- **Frontend BFF (3 vars):** `MEMORA_API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL`, `MEMORA_COOKIE_SECURE`.

---

## 8. Configuration Gaps, Duplication & Mismatches

1. **Undocumented in `.env.example`:** `MEMORA_COOKIE_SECURE` (read in [session.ts](file:///Users/ayush/Desktop/oryo/frontend/lib/auth/session.ts#L20)) and `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` (used in [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml)) are omitted from `.env.example`.
2. **Missing `frontend/.env.example`:** Next.js runs in `frontend/` and does not automatically load the repo-root `.env`. Without `frontend/.env.local` or shell exports, custom `MEMORA_API_BASE_URL` or `MEMORA_COOKIE_SECURE` settings are ignored by `next dev`.
3. **Ephemeral Dev Auth Secret:** Omitting `MEMORA_AUTH_SECRET` in `development` generates a random in-memory secret per process ([settings.py](file:///Users/ayush/Desktop/oryo/src/memora/config/settings.py#L257-L259)), silently invalidating browser `memora_session` cookies whenever FastAPI reloads.
4. **`scripts/run_phase4_demo.py` Attribute Mismatch:** Lines `89–93` of [run_phase4_demo.py](file:///Users/ayush/Desktop/oryo/scripts/run_phase4_demo.py#L86-L95) reference `auth.user_id`, `review.available`, and `review.pending_count`, which do not match `AuthStatus` (`account_name`, `key_name`) or `SkillsReviewStatus` (`review_first`, `waiting_lessons`, `draft_lessons`, `open_findings`) in [client.py](file:///Users/ayush/Desktop/oryo/src/memora/integrations/geniffy/client.py#L36-L55). Live `scripts/verify_geniffy.py` and `scripts/run_demo_workflow.py` are unaffected, while `run_phase4_demo.py --check` will raise `AttributeError` once `GENIFFY_API_KEY` is provided until fixed in a post-audit patch.

---

## 9. Security Assessment of Current Setup

- **`.gitignore` Coverage:** Strong. Ignores `.env`, `.env.*` (keeping `!.env.example`), `.secrets/`, `*.pem`, `*.key`, `.mcp.json`, `.codex/config.toml`, `.codex/auth.json`, `.claude/settings.local.json`, `.claude/*.local.*`, and `.cursor/mcp.json`.
- **Credential Isolation:** Strong. `GENIFFY_API_KEY` never leaves server/CLI processes, is rejected by frontend forms/client bundles, is scrubbed in logs (`redact_secrets`), and is validated by `assert_no_secrets` before persistence. Next.js stores JWTs exclusively in `HttpOnly`, `SameSite=Lax` cookies with `X-Memora-CSRF` + `Origin` checks.
- **No Unintended Secrets Found:** Root `.env`, `frontend/.env.local`, `.mcp.json`, and `.codex/config.toml` do not exist in the workspace; no plaintext credentials are committed.

---

## 10. What Is Already Ready vs. Missing

- **Ready Today:** Python `.venv` (`3.12.16`), Node (`v24.15.0`), `frontend/node_modules`, Claude Code CLI (`2.1.181`), Alembic migrations, Docker Compose definition, `.env.example`, `.mcp.json.example`, `.codex/config.toml.example`, secret redaction, and offline unit/UI tests.
- **Missing Before Testing:**
  1. Docker Desktop started (for PostgreSQL).
  2. Root `.env` + `frontend/.env.local` created locally.
  3. Stable `MEMORA_AUTH_SECRET` generated locally.
  4. Space-scoped `GENIFFY_API_KEY` for `memora_studio1` (+ Geniffy Skills Review enabled).
  5. OpenAI `codex` CLI installed and authenticated (plus Claude Code authenticated) for Level 3.

---

## 11. Exact Step-by-Step Developer Action List

1. Start **Docker Desktop**.
2. Copy `.env.example` -> `.env`, generate `MEMORA_AUTH_SECRET` (`openssl rand -hex 32`), and create `frontend/.env.local` (`MEMORA_API_BASE_URL=http://127.0.0.1:8000`, `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`).
3. Create Geniffy account + admin key (`https://geniffy.com/app/keys`), mint space-scoped key(s) for `memora_studio1` (`POST /v1/keys`), set `GENIFFY_API_KEY` in `.env`, and turn on Skills Review (`https://geniffy.com/app/skills/review`).
4. Run `docker compose up -d postgres && .venv/bin/alembic upgrade head`.
5. Verify Geniffy via `.venv/bin/python scripts/verify_geniffy.py` and `.venv/bin/pytest tests/test_geniffy_integration.py -v`.
6. For Level 3 multi-agent demos, copy `.mcp.json.example` -> `.mcp.json`, install `codex` CLI + copy `.codex/config.toml.example` -> `.codex/config.toml`, authenticate both CLIs, and follow [docs/INTEGRATION_TEST_PLAN.md](file:///Users/ayush/Desktop/oryo/docs/INTEGRATION_TEST_PLAN.md).

---

## 12. Readiness Verdict

| Testing Tier | Readiness Verdict | Primary Blocking Items |
|---|---|---|
| **Offline Unit & Mocked Suites** | **READY** | None |
| **Level 1: Local Full-Stack (Postgres + FastAPI + Next.js)** | **BLOCKED (Minor Local Setup)** | Start Docker Desktop; create `.env` (with `MEMORA_AUTH_SECRET`) and `frontend/.env.local`; run `alembic upgrade head` |
| **Level 2: Live Geniffy Memory & Local MCP** | **BLOCKED (External Key Needed)** | Valid space-scoped `GENIFFY_API_KEY` for `memora_studio1` (+ Skills Review check); also patch `run_phase4_demo.py` lines `89–93` before running `--check`/`--run` |
| **Level 3: Real Multi-Agent Testing (Kiro <-> Antigravity)** | **BLOCKED (Only Level 2 Geniffy Key Needed)** | Valid space-scoped `GENIFFY_API_KEY` in root `.env`; Kiro `.kiro/` and Antigravity `.agents/plugins/oryo-memora/` workspace configs are already provisioned (**\$0 LLM spend**) |

---

## 13. Next Immediate Step Before Testing

Provision your Level 1 + Level 2 local setup using [docs/DEVELOPER_SETUP_CHECKLIST.md](file:///Users/ayush/Desktop/oryo/docs/DEVELOPER_SETUP_CHECKLIST.md) and [docs/CREDENTIAL_SETUP_GUIDE.md](file:///Users/ayush/Desktop/oryo/docs/CREDENTIAL_SETUP_GUIDE.md) (start Docker Desktop, create `.env` + `frontend/.env.local`, and populate a `memora_studio1`-scoped `GENIFFY_API_KEY`), then confirm readiness so we can begin live sequential integration testing (starting with patching `scripts/run_phase4_demo.py` lines `89–93` and executing Stages 1–3 of [docs/INTEGRATION_TEST_PLAN.md](file:///Users/ayush/Desktop/oryo/docs/INTEGRATION_TEST_PLAN.md)).
