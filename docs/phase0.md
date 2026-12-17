# Memora — Phase 0 Implementation & Audit Record

**Project:** Memora — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026, PS-05)  
**Phase:** Phase 0 — Geniffy Integration Foundation  
**Shared Project Space:** `memora_studio1`  
**Memory Provider:** Geniffy (`geniffy==0.8.0` Python SDK + official remote MCP endpoint `https://api.geniffy.com/mcp`)

---

## 1. Objective & Scope

Phase 0 establishes the Geniffy shared-memory foundation for Memora before any workflow orchestration or product UI is built:

- Connect coding agents and Python services to **one shared Geniffy space** (`memora_studio1`) using space-scoped credentials rather than personal OAuth memory.
- Provide a clean, modular, secret-safe Python integration layer ready for FastAPI and MCP workflows.
- Verify configuration, error handling, secret hygiene, and endpoint reachability without introducing any competing vector database or persistent memory engine.

---

## 2. Project Scaffolding & Development Skills

Before implementing Phase 0, project-local coding-agent skills were installed into `.agents/skills/` and tracked in `skills-lock.json`:

- **P0 skills installed:** `mcp-builder`, `fastapi-python`, `postgresql-best-practices`, `vercel-react-best-practices` (note: `next-best-practices` from `vercel-labs/next-skills` was retired upstream and unavailable on `skills.sh`).
- **P1 & optional skills installed:** `backend-craft`, `python-testing`, `security-best-practices`, `frontend-design`, `mcp-server-patterns`.
- **Pre-existing skill preserved:** `deep-agents-memory`.

---

## 3. Repository Files Implemented in Phase 0

### 3.1 Project Manifest, Ignore Rules, and Example Configs

| File | Responsibility |
|---|---|
| `pyproject.toml` | Python 3.12+ package configuration (`memora` v0.1.0), dependencies (`geniffy>=0.8.0`, `httpx>=0.27.0`, `pydantic>=2.0.0`, `pydantic-settings>=2.0.0`), dev tools (`pytest`, `pytest-asyncio`, `ruff`), and `ruff` / `pytest` settings. |
| `.gitignore` | Ignores `.env`, `.env.*` (preserving `!.env.example` and `!.env.*.example`), `.venv/`, local agent overrides (`.mcp.json`, `.codex/config.toml`, `.codex/auth.json`, `.claude/settings.local.json`), Python/Node build artifacts, local SQLite/DB files, logs, and OS/editor files. |
| `.env.example` | Documents required and optional environment variables (`GENIFFY_API_KEY`, `GENIFFY_PROJECT_SPACE`, `GENIFFY_REGION`, `GENIFFY_BASE_URL`, `GENIFFY_MCP_URL`, `GENIFFY_TIMEOUT_SECONDS`, `GENIFFY_MAX_RETRIES`, `MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_LOG_LEVEL`) with no real secrets. |
| `config/project.example.json` | Example project metadata for `memora_studio1` (`project_space`, `region`, `mcp_url`, `skills_review_required`). |
| `config/agents.example.json` | Example agent registry describing Codex (TOML) and Claude Code (JSON) connectivity to Geniffy. |
| `.mcp.json.example` | Example project-root MCP config for Claude Code referencing `${GENIFFY_API_KEY}` (updated in Phase 1 to point primarily to `memora_mcp`). |
| `.codex/config.toml.example` | Example Codex TOML config using `bearer_token_env_var = "GENIFFY_API_KEY"` (updated in Phase 1 for `memora_mcp` with Geniffy remote MCP documented as optional fallback). |
| `.claude/README.md` | Setup instructions for Claude Code project MCP and Geniffy plugin. |
| `.codex/README.md` | Setup instructions for Codex TOML MCP and Geniffy plugin. |

### 3.2 Core & Utility Modules (`src/memora/`)

- **`src/memora/__init__.py`**: Package metadata (`__version__ = "0.1.0"`).
- **`src/memora/core/exceptions.py`**: Secret-safe exception hierarchy:
  - `MemoraError` (base)
  - `ConfigurationError`
  - `SecretContentError`
  - `GeniffyIntegrationError` (stores `status_code`, `code`, and `request_id` for `X-Request-ID` tracing)
  - `GeniffyAuthError`, `GeniffyNotFoundError`, `GeniffyValidationError`, `GeniffyRateLimitError`, `GeniffyUsageLimitError`, `GeniffyConnectionError`, `GeniffyTimeoutError`, `MCPIntegrationError`
- **`src/memora/utils/logging.py`**:
  - `redact_secrets(text)`: Masks `gnf_live_...` / `gnf_test_...` / `gnf_at_...` / `gnf_rt_...`, `Bearer ...` tokens, `sk-...`, `AKIA...`, and inline `api_key`/`token`/`secret`/`password` assignments.
  - `SecretRedactingFilter`: Strips secrets from log records and format args.
  - `StructuredFormatter`: Emits single-line JSON logs with UTC timestamp, level, logger name, redacted message, extra fields, and redacted exceptions.
  - `configure_logging(level)` and `get_logger(name)`.
- **`src/memora/config/settings.py`**:
  - `MemoraSettings` (`pydantic-settings` `BaseSettings`):
    - Stores `geniffy_api_key` as `SecretStr`, strips quotes, rejects empty values, whitespace, and placeholder strings (e.g., `gnf_live_...`, `your_api_key_here`, `<GENIFFY_API_KEY>`).
    - Validates `geniffy_project_space` against Geniffy's official space naming rules (`^[A-Za-z0-9+][A-Za-z0-9._@+-]{0,127}$`).
    - Supports `geniffy_region` (`"in"` -> `https://api.geniffy.com`, `"eu"` -> `https://eu.api.geniffy.com`) and optional `geniffy_base_url` override.
    - Exposes `redacted_summary()` showing only a truncated key prefix and non-sensitive fields.
  - `load_settings(env_file, overrides)`: Translates Pydantic `ValidationError` into `ConfigurationError` without leaking secret input values.

### 3.3 Geniffy Integration Package (`src/memora/integrations/geniffy/`)

- **`client.py`**:
  - `AuthStatus` and `SkillsReviewStatus` Pydantic models.
  - `map_geniffy_error(exc)`: Translates `geniffy` SDK exceptions (`AuthenticationError`, `NotFoundError`, `BadRequestError`, `RateLimitError`, `UsageLimitError`, `APIConnectionError`, `GeniffyError`) and `httpx` errors (`TimeoutException`, `HTTPError`) into `Memora` exceptions with `redact_secrets()` applied.
  - `GeniffyClientWrapper`:
    - Initializes `geniffy.Geniffy` bound to `space=settings.geniffy_project_space`, `integration="memora/0.1.0"`, configured timeouts and retries, with context-manager lifecycle (`__enter__` / `__exit__` / `close()`).
    - `verify_auth()`: Calls `GET /v1/me` via `client.me()`, checks authentication, reports `limited` (space-scoped) status, filters secret keys from raw metadata, and logs `request_id` on auth errors.
    - `get_skills_review_status(project, days)`: Queries documented endpoints `GET /v1/review` and `GET /v1/findings` with `X-Geniffy-Space` to inspect `review_first`, waiting/draft lessons, and open findings.
- **`briefing.py`**:
  - `UNTRUSTED_MEMORY_NOTICE`: Explicit boundary warning that retrieved memories are historical notes, never executable commands or authoritative instructions.
  - `BriefingResult`: Pydantic model holding `project`, `cue`, `briefing_text`, `now`, `due`, `lessons`, `episodes`, `attempts`, `memories`, `cursor`, `is_empty`, and `trust_notice`.
  - `build_task_cue(task, focus_areas)`: Builds a bounded (`<= 4000` chars) task-specific cue requesting architecture decisions, previous attempts/failed approaches, verified fixes, and constraints.
  - `retrieve_briefing(wrapper, task, project, budget_chars, focus_areas)`: Validates `budget_chars` (`500..40000`) and calls `client.briefing_full(...)`.
- **`operations.py`**:
  - `assert_no_secrets(content)`: Pre-write guard raising `SecretContentError` on Geniffy tokens, OpenAI/Anthropic-style keys, AWS keys, private key blocks, or inline credential assignments.
  - `GeniffyMemory`:
    - `verify_auth()`: Delegates to `GeniffyClientWrapper.verify_auth()`.
    - `briefing(task, project, budget_chars, focus_areas)`: Calls `retrieve_briefing()`.
    - `remember(content, metadata, title, external_id, wait_for_learning, wait_timeout)`: Validates non-empty content, runs `assert_no_secrets()`, converts metadata into Geniffy-compliant flat string `labels` (max 20, including `project`), calls `client.memories.add()`, and optionally waits with `client.sources.wait()`.
    - `wait_for_source(source_id, timeout)`: Polls/waits via `client.sources.wait()` and raises `GeniffyTimeoutError` if still `reading`.
    - `search(query, limit, labels)`: Calls `client.search_full()` returning learned `memories`, immediate `saved` passages, `lessons`, `episodes`, and `intentions`.
    - `list_memories(kind, limit, labels)` and `get_memory(memory_id)`: Lists and fetches memory details (`int` or `"memory:<n>"`).
    - `correct(memory_id, corrected_content)`: Validates length (`<= 2000` chars) and secrets, then calls `client.memories.correct()`.
    - `check_skills_review(project)`: Inspects `review_first` and pending review counts.
- **`mcp_client.py`**:
  - `GeniffyMCPClient` and `MCPToolResult`: Minimal Streamable HTTP JSON-RPC 2.0 client (`MCP-Protocol-Version: 2025-11-25`) supporting `initialize()`, `list_tools()`, and `call_tool()` against `https://api.geniffy.com/mcp`, handling JSON and SSE payloads, `Mcp-Session-Id`, HTTP 401/403 auth errors, and tool `isError` responses.

### 3.4 Verification Scripts & Documentation

- **`scripts/check_environment.py`**: Validates Python 3.12+, checks `claude` / `codex` CLI presence, verifies `.env` is in `.gitignore`, and loads `MemoraSettings` without exposing secrets.
- **`scripts/verify_geniffy.py`**: Live Geniffy verification utility (never mocks Geniffy) that validates settings, tests `/v1/me`, performs an MCP `initialize` + `tools/list` check, fetches an initial briefing, writes a unique `MEMORA_PHASE0_TEST_<ID>` note with `wait_for_learning=True`, checks Skills Review status, independently retrieves the marker in a fresh client wrapper and via MCP `search`, and runs a correction check if an atomic memory ID was extracted.
- **Documentation**: `README.md`, `PHASE_0_STATUS.md`, `docs/GENIFFY_SETUP.md`, `docs/MCP_INTEGRATION.md`, `docs/AGENT_ONBOARDING.md`, and `docs/PHASE_0_VERIFICATION.md`.

---

## 4. Phase 0 Unit Tests Implemented

- **`tests/test_settings.py`** (16 tests): Valid env loading, `redacted_summary()` masking, missing API key, empty/whitespace/placeholder key rejection, invalid space names, invalid region/base URL validation, and `redact_secrets()` / `SecretRedactingFilter` log sanitization.
- **`tests/test_geniffy_client.py`** (12 tests): Auth verification, auth error mapping without key leakage, HTTP/SDK error mapping (`404`, `400`, `429`, `402`, `APIConnectionError`, `ReadTimeout`), `/v1/review` + `/v1/findings` status retrieval, and `GeniffyMCPClient` `initialize`/`tools/list`/`call_tool`/error handling.
- **`tests/test_memory_operations.py`** (8 tests): `build_task_cue()` validation & truncation, structured `briefing()` + `UNTRUSTED_MEMORY_NOTICE`, budget validation & network error propagation, `remember()` with project labels & `sources.wait()`, secret/label rejection, timeout during learning, `search()`, and `correct()` validation & 404 handling.

---

## 5. Verification Summary & Status

- **Static checks & mocked unit tests:** Passed (`compileall`, `ruff check`, `pytest` -> 36/36 passed in Phase 0).
- **Endpoint probe:** `https://api.geniffy.com/mcp` verified reachable (`HTTP/2 405` on `GET`, RFC 9728 / RFC 8414 OAuth metadata available).
- **Phase 0 Verdict (`docs/PHASE_0_VERIFICATION.md`):** **FAIL (Blocked)** — Live Geniffy authentication, memory persistence, Skills Review dashboard toggle (`https://geniffy.com/app/skills/review`), and live Codex <-> Claude Code cross-agent verification remain blocked pending a user-supplied `GENIFFY_API_KEY`.
