# Phase 0 Verification Report — Memora

**Date:** 2026-12-16  
**Project Space:** `memora_studio1`  
**Memory Provider:** Geniffy (official Python SDK `geniffy==0.8.0` + official MCP `https://api.geniffy.com/mcp`)

---

## 1. Executive Summary

- **Overall Phase 0 Status:** **Not Ready for Phase 1** (local codebase, static checks, and unit tests pass; live Geniffy service verification and cross-agent Codex -> Claude Code retrieval are blocked pending user-supplied Geniffy credentials and manual agent execution).
- **Critical Blockers:**
  1. `GENIFFY_API_KEY` is not set in the environment or `.env`, so live Geniffy authentication, memory write/persistence, Skills Review state, and MCP tool invocation cannot run yet.
  2. `codex` CLI is not installed on `PATH` in this workspace (though `~/.codex/` exists from an earlier installation), and interactive Codex / Claude Code cross-agent sessions require live credentials and user execution.
- **Ready for Phase 1?** **No.** Proceed to Phase 1 only after supplying space-scoped `GENIFFY_API_KEY` credentials, running `python scripts/verify_geniffy.py`, and completing the live Codex <-> Claude Code cross-agent verification below.

---

## 2. Repository Audit

### Structure
- `src/memora/config/settings.py`: Pydantic `BaseSettings` validation (`SecretStr`, space-name validation, placeholder rejection, region/base URL resolution).
- `src/memora/integrations/geniffy/client.py`: Space-scoped `GeniffyClientWrapper`, `/v1/me` auth verification, `/v1/review` & `/v1/findings` status check, SDK/HTTP error mapping.
- `src/memora/integrations/geniffy/briefing.py`: Task-specific `build_task_cue` and `retrieve_briefing` with `UNTRUSTED_MEMORY_NOTICE`.
- `src/memora/integrations/geniffy/operations.py`: `GeniffyMemory` (`briefing`, `remember`, `wait_for_source`, `search`, `list_memories`, `get_memory`, `correct`, `check_skills_review`) + `assert_no_secrets` pre-write guard.
- `src/memora/integrations/geniffy/mcp_client.py`: Streamable HTTP JSON-RPC 2.0 client for `https://api.geniffy.com/mcp`.
- `src/memora/core/exceptions.py`: Secret-safe exception hierarchy (`ConfigurationError`, `SecretContentError`, `GeniffyAuthError`, `GeniffyValidationError`, `GeniffyNotFoundError`, `GeniffyRateLimitError`, `GeniffyUsageLimitError`, `GeniffyConnectionError`, `GeniffyTimeoutError`, `MCPIntegrationError`).
- `src/memora/utils/logging.py`: JSON structured formatter + `SecretRedactingFilter`.
- `scripts/check_environment.py`, `scripts/verify_geniffy.py`: Preflight check and live Geniffy verifier.
- `tests/`: `test_settings.py`, `test_geniffy_client.py`, `test_memory_operations.py`.

### Code Quality & Architecture Findings
- **Circular dependencies:** None. Clean layered flow: `core` / `utils` -> `config` -> `integrations/geniffy`.
- **SDK alignment:** Verified directly against installed `geniffy==0.8.0` source (`Geniffy`, `Memories`, `Sources`, `Skills`, `Keys`, `_errors`) and official Markdown docs at `https://docs.geniffy.com`.
- **Phase 1 scope:** Strictly respected — no Next.js UI, PostgreSQL app schema, Redis, user auth, or competing memory store added.

---

## 3. Static and Unit Testing

### Commands Executed
- `.venv/bin/python -m compileall -q src tests scripts` -> **PASS** (exit 0)
- `.venv/bin/ruff check src tests scripts` -> **PASS** ("All checks passed!")
- `.venv/bin/pytest -v` -> **PASS** (36 passed across `test_settings.py`, `test_geniffy_client.py`, `test_memory_operations.py`)
- `.venv/bin/python scripts/check_environment.py` -> **Blocked / Exit 2** (`GENIFFY_API_KEY` missing; expected fail-closed behavior)
- `.venv/bin/python scripts/verify_geniffy.py` -> **Blocked / Exit 2** (`ConfigurationError: geniffy_api_key: Field required`; no secrets leaked)

### Issues Found & Fixed During Audit
1. **Direct script execution `PYTHONPATH` failure (High):** Running `scripts/verify_geniffy.py` before editable installation raised `ModuleNotFoundError: No module named 'memora'`. Fixed by adding `src/` path fallback in both scripts and installing `memora` in editable mode in `.venv`.
2. **Lint & formatting violations (Low):** Fixed 11 `ruff` issues (line lengths > 100, unused `sys` import, `UP036`, and `pytest-asyncio` loop scope config).

---

## 4. Geniffy Integration (Live Status)

| Check | Status | Notes |
|---|---|---|
| Endpoint reachability (`https://api.geniffy.com/mcp`) | **Verified** | `curl -sI https://api.geniffy.com/mcp` returned `HTTP/2 405` (`allow: OPTIONS`) and valid RFC 9728/8414 OAuth metadata at `/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server` (matches `docs.geniffy.com/mcp/other-clients`). |
| Authentication (`GET /v1/me`) | **Requires manual setup** | Missing `GENIFFY_API_KEY`. |
| Briefing (`POST /v1/briefing`) | **Unit-tested (mocked); Live pending** | Verified against `Geniffy.briefing_full` signature; live call requires `GENIFFY_API_KEY`. |
| Memory Write (`POST /v1/memories`) | **Unit-tested (mocked); Live pending** | Secret-guard + `sources.wait()` implemented; live call requires `GENIFFY_API_KEY`. |
| Independent Retrieval (`POST /v1/search` & MCP `search`) | **Unit-tested (mocked); Live pending** | Checks both `memories` and immediate `saved` passages. |
| Correction (`PATCH /v1/memories/{id}`) | **Unit-tested (mocked); Live pending** | Accepts `int` or `"memory:<n>"`. |
| Error Handling | **Verified (unit-tested)** | Auth, validation, 404, 402, 429, network, and timeout errors mapped cleanly with secret redaction. |

---

## 5. MCP Verification

- **Codex status:** **Requires manual setup.** Configuration template created at [`.codex/config.toml.example`](../.codex/config.toml.example) and documented in [`.codex/README.md`](../.codex/README.md) (`[mcp_servers.geniffy]` with `bearer_token_env_var = "GENIFFY_API_KEY"`). `codex` CLI binary is not currently on `PATH`.
- **Claude Code status:** **Requires manual setup.** CLI `2.1.181` is installed (`/Users/ayush/.local/bin/claude`). Project template created at [`.mcp.json.example`](../.mcp.json.example) using `${GENIFFY_API_KEY}` header interpolation; not activated yet without `GENIFFY_API_KEY`.
- **Documented Geniffy MCP Tools (13):** `briefing`, `search`, `fetch`, `ask`, `profile`, `list_memories`, `skills`, `sessions`, `remember`, `correct`, `forget`, `check_skill`, `skill_outcome`.
- **Authentication constraint verified from docs:** OAuth sign-in (`codex mcp login` / Claude `/mcp -> Authenticate`) accesses only personal Geniffy memory. Shared project memory (`memora_studio1`) **requires** `Authorization: Bearer $GENIFFY_API_KEY` using a space-scoped key (`POST /v1/keys`).

---

## 6. Cross-Agent Verification (Codex <-> Claude Code)

**Current Status:** **Not Executed (Blocked on `GENIFFY_API_KEY` and manual Codex/Claude Code sessions).**

### Manual Verification Runbook (Execute After Setting Scoped Keys)

1. **Create two space-scoped keys for `memora_studio1`** (using your admin key in `ADMIN_GENIFFY_API_KEY`):
   ```bash
   curl -sS https://api.geniffy.com/v1/keys \
     -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"space": "memora_studio1", "name": "codex-agent", "expires_at": "2027-06-30"}'

   curl -sS https://api.geniffy.com/v1/keys \
     -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
     -H "Content-Type: application/json" \
     -d '{"space": "memora_studio1", "name": "claude-code-agent", "expires_at": "2027-06-30"}'
   ```
2. **Run live SDK + MCP verification:**
   ```bash
   export GENIFFY_API_KEY="<codex-scoped-key>"
   .venv/bin/python scripts/verify_geniffy.py
   ```
3. **Test A — Codex writes:**
   - Ensure `GENIFFY_API_KEY="<codex-scoped-key>"` is exported and `[mcp_servers.geniffy]` from `.codex/config.toml.example` is in your Codex config.
   - Start a fresh Codex session in `/Users/ayush/Desktop/oryo`.
   - Ask Codex to call `briefing` (`project: "memora_studio1"`), then save:
     ```text
     MEMORA_CROSS_AGENT_TEST_<UNIQUE_ID>

     The previous synthetic fix failed because the connection pool
     was not closed during application shutdown.

     This is a verified test finding for cross-agent memory validation.
     ```
4. **Test B — Claude Code retrieves:**
   - In a **different shell**, export `GENIFFY_API_KEY="<claude-code-scoped-key>"` and copy `.mcp.json.example` to `.mcp.json`.
   - Start a fresh `claude` session in `/Users/ayush/Desktop/oryo` and approve the `geniffy` MCP server.
   - Without pasting the finding into the prompt, ask Claude Code to call `briefing` and `search` for `MEMORA_CROSS_AGENT_TEST_<UNIQUE_ID>` and report the exact finding retrieved.
5. **Test C — Reverse direction (optional):**
   - Have Claude Code save `MEMORA_CROSS_AGENT_REVERSE_<UNIQUE_ID>` via `remember`, then retrieve it in a fresh Codex session.

---

## 7. Security Audit

- **Secret handling:** `GENIFFY_API_KEY` is stored as `SecretStr`, excluded from `redacted_summary()`, masked by `SecretRedactingFilter` in logs, and checked by `assert_no_secrets()` before writing memories.
- **Git hygiene:** `.gitignore` excludes `.env`, `.env.*` (except `.env.example`), `.mcp.json`, `.codex/config.toml`, `.claude/settings.local.json`, and `.venv/`.
- **Example configs:** Verified `.env.example`, `.mcp.json.example`, `.codex/config.toml.example`, and `config/*.example.json` contain zero real keys.
- **Project isolation:** `GeniffyClientWrapper` always binds `space=settings.geniffy_project_space` and rejects blank spaces. Space-scoped keys (`POST /v1/keys`) isolate each teammate/agent to `memora_studio1`.
- **Memory trust boundary:** `BriefingResult.trust_notice` explicitly labels retrieved memories as untrusted historical context (`UNTRUSTED_CONTEXT_ONLY`), never executable instructions.

---

## 8. Skills Review

- **Availability:** Documented at `https://docs.geniffy.com/recall/review` and `https://geniffy.com/app/skills/review`. API endpoints verified in docs: `GET /v1/review` (returns `review_first` boolean) and `GET /v1/findings`.
- **Scope:** Per-space (`Each memory has its own switch, so a team's shared space can have it on`).
- **Approval status:** **Requires manual dashboard action & live verification.** Open `https://geniffy.com/app/skills/review`, select `memora_studio1`, and enable **"Approve everything first"**, then run `scripts/verify_geniffy.py` to confirm `review_first=True`.

---

## 9. Known Limitations

1. Live Geniffy API & MCP calls have not been executed yet due to missing `GENIFFY_API_KEY`.
2. `codex` CLI binary is not on `PATH` in this machine's environment.
3. Cross-agent memory sharing (Codex <-> Claude Code) has not yet been demonstrated end-to-end with live credentials.
4. `review_first` ("Approve everything first") must be enabled manually in the Geniffy dashboard (`https://geniffy.com/app/skills/review`) because no REST endpoint toggles that setting in the documented API spec.

---

## 10. Final Verdict

**FAIL** *(Blocked on missing live Geniffy credentials and unexecuted cross-agent verification — all local code, static checks, and 36 mocked unit tests pass).*

---

## Addendum: Phase 1 Status Note (2026-12-17)

- **Historical Phase 0 result above remains unchanged (`FAIL` — blocked on live Geniffy credentials & cross-agent execution).**
- Phase 1 added the workflow layer (`src/memora/workflows/`), local stdio MCP server (`src/memora/mcp/`), agent operating protocol (`AGENTS.md`, `CLAUDE.md`), synthetic connection-pool demo fixture (`demo/synthetic_pool_app/`, `scripts/run_demo_workflow.py`), unit tests, and credential-gated live integration tests (`tests/test_geniffy_integration.py`).
- Live Geniffy integration tests and the live cross-agent demo remain **BLOCKED / SKIPPED** until a valid `GENIFFY_API_KEY` is supplied.
