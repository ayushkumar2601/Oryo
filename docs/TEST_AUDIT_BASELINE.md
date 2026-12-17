# Oryo — Pre-Audit Test & System Baseline

- **Baseline Timestamp:** 2026-12-17T15:06:29+05:30
- **Repository Root:** `/Users/ayush/Desktop/oryo`
- **Target Shared Geniffy Space:** `memora_studio1`
- **Primary Agent Pair:** Kiro IDE <-> Antigravity IDE (`$0` LLM spend; Codex & Claude Code remain optional compatibility targets)

---

## 1. Environment & Credential Presence (No Values Exposed)

| File / Variable | Status | Notes |
|---|---|---|
| Root `.env` | **PRESENT** (`chmod 600`, `787` bytes) | Gitignored; contains `GENIFFY_API_KEY` (`memora_studio1`-scoped), `MEMORA_AUTH_SECRET`, `DATABASE_URL` |
| `.env.example` | **PRESENT** | Tracked template |
| `frontend/.env.local` & `frontend/.env` | **PRESENT** (`88` bytes each) | Contain `MEMORA_API_BASE_URL` & `NEXT_PUBLIC_API_BASE_URL` only (no Geniffy/JWT secrets) |
| `.kiro/settings/mcp.json` | **PRESENT** (gitignored) | Points Kiro IDE to `.venv/bin/python -m memora.mcp.server` (`memora_studio1`) |
| `.kiro/steering/oryo-protocol.md` | **PRESENT** (tracked) | Always-on Kiro steering rules enforcing `memora_*` lifecycle |
| `.agents/plugins/oryo-memora/mcp_config.json` | **PRESENT** (gitignored) | Antigravity workspace plugin launching `memora.mcp.server` inside repo root |
| `.mcp.json` / `.codex/config.toml` | **MISSING** (only `.example` present) | Optional; Codex CLI not installed; Claude Code has no Oryo `.mcp.json` configured |

---

## 2. Infrastructure & CLI Runtimes

| Component | Version / State | Notes |
|---|---|---|
| **Python** (`.venv/bin/python`) | `3.12.16` | `coverage` / `pytest-cov` not installed |
| **Node.js / npm** | `v24.15.0` / `11.12.1` | Installed cleanly; `frontend/node_modules` present |
| **Docker & PostgreSQL** | `memora-postgres` (`postgres:16-alpine`), **Up (healthy)** on `5432` | Accepting connections (`pg_isready` exit `0`) |
| **Alembic Schema** | `0002_evaluation_trial_fields (head)` | 10 Postgres relations (`alembic_version` + 9 app tables) |
| **Claude Code CLI** | `/Users/ayush/.local/bin/claude` | Installed (`2.1.181`); `claude mcp list` shows only global `devrelay-gateway`, no `.mcp.json` and no paid API key configured |
| **OpenAI Codex CLI** | `not found in PATH` | Not installed |
| **Kiro IDE** | `/usr/local/bin/kiro` | Installed with workspace `.kiro/` config |
| **Ollama** | `/opt/homebrew/bin/ollama` | Local models present (`qwen3:14b`, `qwen2.5-coder:7b-instruct`, `llama3.1:8b`) |
| **Playwright** | **NOT INSTALLED** | Headless browser E2E automation unavailable; Vitest/RTL + Next.js build + live HTTP BFF testing used |

---

## 3. Baseline Repository Test Inventory (Before Audit Additions)

- **Python tests (`tests/`):** 69 collected across 10 files:
  - `test_api.py` (8), `test_db_models.py` (2), `test_geniffy_client.py` (13), `test_geniffy_integration.py` (1), `test_mcp_server.py` (3), `test_memory_operations.py` (8), `test_memory_service.py` (4), `test_phase4_security_and_isolation.py` (4), `test_settings.py` (16), `test_workflows.py` (10)
- **Synthetic demo fixture (`demo/synthetic_pool_app/test_pool_lifecycle.py`):** 3 tests
- **Frontend tests (`frontend/__tests__/`):** 4 test files (`auth-and-api.test.tsx`, `bff-security.test.ts`, `dashboard-workflows.test.tsx`, `memory-explorer.test.tsx`), 11 tests
- **Discovered FastAPI OpenAPI Operations:** **30 operations across 21 paths** (`/health`, `/health/ready`, `/api/auth/*`, `/api/projects*`, `/api/agents*`, `/api/sessions*`)

---

## 4. Initial Coverage Gaps Identified for Remediation

1. **No real PostgreSQL pytest suite:** Existing `test_db_models.py` and `test_api.py` run on SQLite only, not against Docker `postgres:16-alpine`.
2. **Partial API validation & error coverage:** Need full 30-operation validation across `422` bad inputs, `403` member-vs-owner & cross-project isolation, `404` missing entities, `409` duplicate constraints, `429`/`502`/`504` Geniffy failures, pagination, and `POST /memory/correct`.
3. **In-process mocked MCP tests only:** `test_mcp_server.py` does not spawn real `.venv/bin/memora-mcp` subprocesses over `stdio` JSON-RPC or verify real cross-process Agent A -> Geniffy -> Agent B retrieval.
4. **Live Geniffy negative & MCP coverage thin:** `test_geniffy_integration.py` only checks 1 happy roundtrip and does not verify live invalid credentials, missing `memory_id` `404`, `SkillsReviewStatus`, or `GeniffyMCPClient` Streamable HTTP search/briefing.
5. **Security boundary gaps to verify explicitly:** Password hashing (`Argon2id`), JWT algorithm/tampering/claim checks, SQLi payload handling, XSS/untrusted memory neutralization in frontend, CORS allowlist headers, and BFF `Origin`/`CSRF`/path traversal checks.
6. **Controlled Memory-OFF vs Memory-ON evaluation experiment:** Needs a reproducible comparison script recording real observed metrics into PostgreSQL `evaluation_runs` without fabricating claims.
