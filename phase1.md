# Memora — Phase 1 Implementation Record

**Project:** Memora — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026, PS-05)  
**Phase:** Phase 1 — Core Agent Workflow & Local Memora MCP Server  
**Depends On:** Phase 0 Geniffy Integration Foundation (`phase0.md`)

---

## 1. Objective & Scope

Phase 1 implements the end-to-end coding-agent shared-memory workflow on top of the Phase 0 Geniffy layer, without starting Phase 2 (no Next.js UI, PostgreSQL app schema, user auth, or analytics dashboard):

1. Start a session -> retrieve a task-specific Geniffy briefing, prior attempts, and outstanding handoffs.
2. Search shared project history before attempting fixes.
3. Record verified findings (`successful_fix`, `failed_attempt`, `architecture_decision`, `bug_discovery`, `technical_constraint`, `learning`) with evidence and secret checks.
4. Correct outdated or inaccurate memories while preserving audit history.
5. Finish sessions with structured `DONE / NEXT / BROKEN` handoffs so a fresh agent in another tool can continue without repeating dead ends.

Geniffy remains the **sole persistent shared-memory provider**. Active session tracking stays in memory for the server process (no local database).

---

## 2. Architecture Overview

```text
Codex / Claude Code (stdio MCP)
        │
        ▼
src/memora/mcp/  (MCPServer "memora_mcp", mcp>=2.0.0)
  ├── schemas.py   Strict Pydantic v2 input schemas (extra="forbid")
  ├── tools.py     5 memora_* tools bridged via anyio.to_thread.run_sync
  └── server.py    Stdio transport + lifespan + fail-closed startup
        │
        ▼
src/memora/workflows/  (Transport-independent business logic)
  ├── validators.py  Task, session_id, project isolation, evidence, handoff, secret checks
  ├── context.py     Classifies Geniffy briefings/searches into 6 structured buckets
  ├── findings.py    Formats searchable Markdown findings & persists via GeniffyMemory
  ├── handoff.py     Formats deterministic DONE/NEXT/BROKEN handoffs & persists via GeniffyMemory
  └── session.py     MemoraWorkflow + in-memory SessionState lifecycle registry
        │
        ▼
src/memora/integrations/geniffy/  (Reused Phase 0 layer)
  ├── client.py      GeniffyClientWrapper (X-Geniffy-Space fixed by trusted config)
  ├── briefing.py    retrieve_briefing() + UNTRUSTED_MEMORY_NOTICE
  └── operations.py  GeniffyMemory (remember, search, correct, wait_for_source)
```

---

## 3. Code & Configuration Changes Implemented in Phase 1

### 3.1 Phase 0 Refinements & Core Domain Models

- **`pyproject.toml`**: Added `mcp>=2.0.0` (verified installed `mcp==2.3.0`) and console script entrypoint `memora-mcp = "memora.mcp.server:main"`.
- **`src/memora/utils/logging.py`**: Updated `configure_logging()` to explicitly write to `sys.stderr` so JSON-RPC frames on `stdout` are never corrupted during stdio MCP runs.
- **`src/memora/core/exceptions.py` & `src/memora/core/__init__.py`**: Added `WorkflowValidationError` and `SessionConflictError`.
- **`src/memora/integrations/geniffy/client.py`**: Added `request_id` (`X-Request-ID`) to warning logs when `verify_auth()` fails.
- **`src/memora/integrations/geniffy/operations.py`**: Updated `GeniffyMemory.remember()` to merge sent `labels` with returned `source.labels` (`{**labels, **(source.labels or {})}`) so metadata labels are preserved consistently.
- **`src/memora/core/models.py`**: Added shared Pydantic v2 models and enums:
  - `FindingCategory` (`StrEnum`: `successful_fix`, `failed_attempt`, `architecture_decision`, `bug_discovery`, `technical_constraint`, `learning`)
  - `ConfidenceLevel` (`StrEnum`: `verified`, `high`, `medium`, `low`)
  - `CategorizedMemoryItem`, `CategorizedContext` (`verified_facts`, `failed_attempts`, `successful_fixes`, `architecture_decisions`, `unverified_notes`, `outstanding_work`)
  - `SessionState`, `StartSessionResult`, `SearchHistoryResult`, `RecordFindingResult`, `CorrectMemoryResult`, `HandoffPayload`, `FinishSessionResult`

### 3.2 Workflow Layer (`src/memora/workflows/`)

- **`validators.py`**:
  - `validate_task(task)`: Enforces 3–4000 chars and `assert_no_secrets()`.
  - `validate_agent_name(agent_name)`: Enforces `^[A-Za-z0-9._-]{2,64}$`.
  - `validate_session_id(session_id)`: Enforces `^[A-Za-z0-9._:-]{6,128}$`.
  - `validate_project_id(requested_project_id, trusted_project_id)`: Rejects empty or mismatched `project_id` inputs to preserve project isolation.
  - `validate_query(query)`: Enforces 2–2000 chars and `assert_no_secrets()`.
  - `validate_finding(...)`: Rejects trivial/placeholder content (`todo`, `tbd`, `n/a`, etc.), runs `assert_no_secrets()` across all fields, and **requires non-empty `evidence` (`>= 5` chars) for both `failed_attempt` and `successful_fix`**.
  - `validate_handoff(...)`: Requires explicit `done`, `next`, and `broken` lists (empty `[]` allowed per section, but all-blank handoffs are rejected) and checks for secrets.
- **`context.py`**:
  - `build_categorized_context(briefing, search_res)`: Groups Geniffy `attempts`, `lessons`, `now`, `due`, `memories`, `saved`, and `intentions` into `CategorizedContext` without inventing missing context.
  - `extract_outstanding_handoffs(search_res)`: Extracts prior `[HANDOFF]` records from learned `memories` and newly `saved` passages.
- **`findings.py`**:
  - `format_finding_markdown(...)`: Formats structured Markdown notes containing Project, Session ID, Agent, Category, Confidence, Timestamp, Files Affected, Finding, and Evidence.
  - `persist_finding(...)`: Persists to Geniffy via `GeniffyMemory.remember()` with flat string `labels` (`record_type="finding"`, `category`, `session_id`, `agent_name`, `confidence`, `project`).
- **`handoff.py`**:
  - `format_handoff_markdown(...)`: Renders deterministic `## DONE`, `## NEXT`, and `## BROKEN` sections (rendering `- (empty)` when a list is empty) plus optional `Summary`, `Files Changed`, `Tests Run`, and `Recorded Findings`.
  - `persist_handoff(...)`: Persists to Geniffy with `record_type="handoff"`, `session_id`, `agent_name`, and idempotent `external_id=f"handoff-{session.session_id}"`.
- **`session.py`**:
  - `MemoraWorkflow`:
    - `start_session(task, agent_name, project_id, developer_id=None)`: Generates `sess-<agent>-<hex>`, fetches Geniffy briefing + prior attempts + handoffs, registers active `SessionState`.
    - `search_history(query, session_id, category=None, limit=10)`: Validates active session, searches Geniffy with project/category labels, and highlights `failed_attempts` and `successful_fixes`.
    - `record_finding(...)`: Validates active session and finding inputs, persists via `persist_finding()`, and tracks `source_id` on the session.
    - `correct_memory(memory_id, corrected_content, reason)`: Validates reason (`>= 4` chars), checks secrets, embeds reason within Geniffy's 2000-char limit, and calls `GeniffyMemory.correct()`.
    - `finish_session(...)`: Validates active session and handoff, persists `DONE/NEXT/BROKEN` note to Geniffy, and marks `SessionState.is_closed = True` (preventing duplicate/post-close operations via `SessionConflictError`).

### 3.3 Memora Stdio MCP Server (`src/memora/mcp/`)

- **`schemas.py`**: Strict Pydantic v2 input models (`ConfigDict(str_strip_whitespace=True, extra="forbid")`) for `StartSessionInput`, `SearchHistoryInput`, `RecordFindingInput`, `CorrectMemoryInput`, and `FinishSessionInput`.
- **`tools.py`**: Registers the five workflow tools on `MCPServer`:
  1. `memora_start_session` (`readOnlyHint=True`)
  2. `memora_search_history` (`readOnlyHint=True`, `idempotentHint=True`)
  3. `memora_record_finding` (`readOnlyHint=False`)
  4. `memora_correct_memory` (`readOnlyHint=False`, `destructiveHint=True`)
  5. `memora_finish_session` (`readOnlyHint=False`)
  - Runs synchronous `MemoraWorkflow` calls via `anyio.to_thread.run_sync(...)` and converts `ValidationError` / `MemoraError` into secret-redacted `ToolError` responses.
- **`server.py`**:
  - `create_memora_server(workflow=None)`: Uses `mcp.server.mcpserver.MCPServer("memora_mcp", ...)` with lifespan management for `GeniffyClientWrapper` (supports dependency injection for unit tests).
  - `main()`: Configures stderr-only logging, fails closed (exit code `2`) if `GENIFFY_API_KEY` or settings are invalid, and launches `server.run(transport="stdio")`.

### 3.4 Agent Protocol & Configuration Updates

- **`AGENTS.md` & `CLAUDE.md`**: Enforces the mandatory start (`memora_start_session` + `memora_search_history`), mid-task (`memora_record_finding`, `memora_correct_memory`, untrusted-memory boundary, no secrets/guesses), and finish (`memora_finish_session` with `DONE`/`NEXT`/`BROKEN`, honest failure reporting) protocol.
- **`.mcp.json.example` & `.claude/README.md`**: Configures Claude Code to launch `memora` stdio MCP (`${PWD}/.venv/bin/python -m memora.mcp.server`) with `${GENIFFY_API_KEY}`, `GENIFFY_PROJECT_SPACE=memora_studio1`, and `MEMORA_PROJECT_ID=memora_studio1`.
- **`.codex/config.toml.example` & `.codex/README.md`**: Configures `[mcp_servers.memora]` with `env_vars = ["GENIFFY_API_KEY", "GENIFFY_PROJECT_SPACE", "MEMORA_PROJECT_ID"]` and documents optional direct Geniffy MCP (`https://api.geniffy.com/mcp`) commented out with zero tool-name collisions.
- **`config/agents.example.json`**: Updated to list `memora` stdio MCP as primary and direct Geniffy MCP as optional fallback.

### 3.5 Synthetic Demo Fixture & Live Runner

- **`demo/synthetic_pool_app/pool_service.py`**: Synthetic connection-pool lifecycle fixture (`SyntheticConnectionPool`, `SyntheticAppLifecycle`, `PoolExhaustedError`) demonstrating pool exhaustion when `close_pool_on_shutdown=False`.
- **`demo/synthetic_pool_app/test_pool_lifecycle.py`**: 3 pytest cases reproducing the shutdown leak, proving `max_connections` increases still exhaust, and verifying `close_pool_on_shutdown=True` resolves the leak.
- **`scripts/run_demo_workflow.py`**: Reproducible Agent A (`codex`) -> Geniffy -> Agent B (`claude-code`) runner that executes the real synthetic bug workflow against live Geniffy (`wait_for_learning=True`) and exits with `[BLOCKED]` (code `2`) if `GENIFFY_API_KEY` is missing.

### 3.6 Phase 1 Documentation

- **`docs/PHASE_1_WORKFLOW.md`**: Full Phase 1 architecture, tools, session lifecycle, categories, handoff format, Geniffy storage behavior, security controls, and demo instructions.
- **`README.md`**: Updated with Phase 0 + Phase 1 architecture, MCP startup commands, testing commands, and documentation links.
- **`docs/PHASE_0_VERIFICATION.md`**: Appended a non-destructive Phase 1 addendum while keeping the historical Phase 0 verdict unchanged.

---

## 4. Phase 1 Tests & Verification Results

### 4.1 New Tests Added

- **`tests/test_workflows.py`** (8 unit tests, mocked Geniffy): Session start & categorization, mismatched `project_id` / invalid task rejection, history search highlighting failed attempts & fixes, unknown session & invalid category handling, finding validation (missing evidence on failed attempt/fix, trivial content, secret rejection), memory correction with reason, `DONE/NEXT/BROKEN` handoffs & closed-session conflict checks, and Geniffy auth/timeout/network error propagation.
- **`tests/test_mcp_server.py`** (3 async unit tests, mocked Geniffy via `MCPServer.list_tools()` and `MCPServer.call_tool()`): Verifies all 5 `memora_*` tools are registered, executes full start -> search -> record -> correct -> finish workflow, and verifies input validation & secret rejection raise `ToolError`.
- **`tests/test_geniffy_integration.py`** (1 live integration test): Tests real Agent A -> Geniffy -> Agent B session roundtrip; automatically skipped with an explicit reason when `GENIFFY_API_KEY` is unset.

### 4.2 Executed Checks (After Final Phase 1 Edit)

| Check | Command | Observed Result |
|---|---|---|
| Bytecode compilation | `.venv/bin/python -m compileall -q src tests scripts demo` | **PASS** (exit 0) |
| Linter | `.venv/bin/ruff check src tests scripts demo` | **PASS** (`All checks passed!`) |
| Main test suite | `.venv/bin/pytest -v` | **47 passed, 1 skipped** (`test_geniffy_integration.py` skipped: `GENIFFY_API_KEY is not set`) |
| Synthetic demo fixture | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` | **3 passed** |
| Fail-closed MCP startup | `.venv/bin/memora-mcp` (without key) | **Exit 2** (`Memora MCP startup blocked: Invalid Memora configuration: geniffy_api_key: Field required`) |
| Live demo runner | `.venv/bin/python scripts/run_demo_workflow.py` (without key) | **Exit 2** (`[BLOCKED] Live Geniffy demo cannot run without credentials`) |

---

## 5. Remaining Manual Actions Before Phase 2

1. Provide a space-scoped `GENIFFY_API_KEY` for `memora_studio1` in `.env` or shell environment.
2. Enable **"Approve everything first"** for `memora_studio1` at `https://geniffy.com/app/skills/review`.
3. Run live checks:
   - `.venv/bin/python scripts/verify_geniffy.py`
   - `.venv/bin/pytest tests/test_geniffy_integration.py -v`
   - `.venv/bin/python scripts/run_demo_workflow.py`
4. Run live interactive Codex <-> Claude Code verification in fresh sessions using `.codex/config.toml.example` and `.mcp.json.example`.
