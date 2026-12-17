# Memora — Phase 1 Audit & Status Report

> *Historical Note: Oryo was previously developed under the name Memora. Legacy technical identifiers (`memora`, `memora_mcp`, `memora_*`, `MEMORA_*`) are retained where required for backward compatibility.*

**Date:** 2026-12-17  
**Project:** Oryo (fka Memora) — Shared Memory Infrastructure for Coding Agents (Studio1 Buildathon 2026 · PS-05)  
**Shared Project Space:** `memora_studio1`  
**Memory Provider:** Geniffy (`geniffy==0.8.0` + `https://api.geniffy.com/mcp`)

---

## 1. Executive Summary

- **Overall Phase 1 Status:** **COMPLETE WITH LIMITATIONS** *(Post-remediation: local workflow layer, stdio MCP server, strict validation, synthetic fixture, `P1-AUD-01`..`P1-AUD-04` fixes, and 50 mocked unit tests + 3 synthetic fixture tests pass; live Geniffy persistence and real Codex <-> Claude Code cross-agent runs remain BLOCKED on missing `GENIFFY_API_KEY` and `codex` CLI).*
- **Implemented:** `MemoraWorkflow`, strict Pydantic v2 MCP schemas, `MCPServer` (`memora_mcp`) stdio server exposing all 5 `memora_*` tools, `AGENTS.md`/`CLAUDE.md`, Codex/Claude Code config templates, synthetic connection-pool bug fixture, `scripts/run_demo_workflow.py`, unit tests, and credential-gated integration test.
- **Incomplete / Blocked:** Live Geniffy API & MCP execution, live Skills Review verification, and real fresh-session Codex -> Claude Code retrieval.
- **Can Phase 2 Safely Begin?** **After the Part 3 Remediation Gate fixes the HIGH/MEDIUM workflow defects below**, Phase 2 backend/PostgreSQL work can proceed cleanly while keeping live Geniffy verification explicitly marked **BLOCKED** until credentials are supplied.

---

## 2. Implementation Inventory

| Module / File | Actual Responsibility |
|---|---|
| `src/memora/core/models.py` | Shared Pydantic v2 models and `StrEnum`s (`FindingCategory`, `ConfidenceLevel`, `CategorizedContext`, `SessionState`, `StartSessionResult`, `SearchHistoryResult`, `RecordFindingResult`, `CorrectMemoryResult`, `HandoffPayload`, `FinishSessionResult`). |
| `src/memora/core/exceptions.py` | Secret-safe exception hierarchy (`MemoraError`, `ConfigurationError`, `SecretContentError`, `WorkflowValidationError`, `SessionConflictError`, `GeniffyIntegrationError` subclasses). |
| `src/memora/workflows/validators.py` | Task, agent name, session ID, trusted `project_id` isolation, query, finding/evidence, and `DONE/NEXT/BROKEN` handoff validators + `assert_no_secrets()`. |
| `src/memora/workflows/context.py` | Classifies Geniffy `BriefingResult` and `SearchResult` into 6 buckets and extracts `[HANDOFF]` records. |
| `src/memora/workflows/findings.py` | Formats structured Markdown findings and calls `GeniffyMemory.remember()`. |
| `src/memora/workflows/handoff.py` | Formats deterministic `## DONE` / `## NEXT` / `## BROKEN` handoffs (`- (empty)` when empty) and persists with `external_id=handoff-<session_id>`. |
| `src/memora/workflows/session.py` | `MemoraWorkflow` session lifecycle orchestrator with in-memory `SessionState` tracking. |
| `src/memora/mcp/schemas.py` | Strict Pydantic v2 input schemas (`extra="forbid"`) for all 5 MCP tools. |
| `src/memora/mcp/tools.py` | Registers `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session` on `MCPServer`, bridging sync workflow calls via `anyio.to_thread.run_sync`. |
| `src/memora/mcp/server.py` | Creates `MCPServer("memora_mcp")` with lifespan wrapper and fail-closed `main()` stdio entrypoint (`memora-mcp`). |
| `AGENTS.md`, `CLAUDE.md` | Mandatory project-level agent operating protocol (start -> search -> record -> correct -> finish + untrusted context boundary). |
| `.mcp.json.example`, `.codex/config.toml.example`, `config/agents.example.json` | Project-level agent MCP configuration templates without committed secrets. |
| `demo/synthetic_pool_app/` & `scripts/run_demo_workflow.py` | Synthetic PostgreSQL pool shutdown leak fixture (3 tests) and live Agent A -> Agent B demo runner (`[BLOCKED]` without key). |

---

## 3. Test Results (Observed Before Remediation)

| Check | Result | Evidence | Notes |
|---|---|---|---|
| Python version | **PASS** | `Python 3.12.16` | Meets `>=3.12` requirement (`pyproject.toml`). |
| Bytecode compilation | **PASS** | `.venv/bin/python -m compileall -q src tests scripts demo` -> exit `0` | Clean across all packages. |
| Lint (`ruff`) | **PASS** | `.venv/bin/ruff check src tests scripts demo` -> `All checks passed!` (exit `0`) | Zero lint issues. |
| Main pytest suite | **47 PASSED, 1 SKIPPED** | `.venv/bin/pytest -v` -> `47 passed, 1 skipped in 0.75s` (exit `0`) | All 47 unit tests mock Geniffy; `tests/test_geniffy_integration.py` skipped (`GENIFFY_API_KEY is not set`). |
| Synthetic demo tests | **3 PASSED** | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` -> `3 passed in 0.01s` (exit `0`) | Verifies bug reproduction, dead end, and shutdown fix locally. |
| MCP server startup (no key) | **FAIL-CLOSED (Expected)** | `.venv/bin/memora-mcp` -> exit `2`, `Memora MCP startup blocked: Invalid Memora configuration: geniffy_api_key: Field required` | Clean fail-closed exit with no stack trace or secret leakage. |
| Live Geniffy / cross-agent | **BLOCKED** | `GENIFFY_API_KEY` not configured; `codex` not in `PATH`; `docker` daemon unavailable | Not executed against live service. |

---

## 4. MCP Tool Audit

| Tool | Implemented Behaviour | Validation | Test Coverage |
|---|---|---|---|
| `memora_start_session` | Validates task/agent/project, creates `sess-<agent>-<hex>`, calls `briefing` + `search`, returns categorized context + handoffs + `UNTRUSTED_MEMORY_NOTICE`. | Task length 3–4000, secret guard, `project_id == trusted_project_id`, `extra="forbid"`. | Mocked unit tests in `test_workflows.py` & `test_mcp_server.py`. |
| `memora_search_history` | Validates active session, searches Geniffy, highlights failed attempts & fixes. | Active non-closed session required, query 2–2000 chars, valid `FindingCategory`, limit `1..50`. | Mocked unit tests (`test_workflows.py`, `test_mcp_server.py`). **Audit note:** `labels` filter suppresses Geniffy `saved`/`lessons` (see §8). |
| `memora_record_finding` | Validates finding & evidence, persists Markdown note + flat labels to Geniffy. | Trivial content rejected, `assert_no_secrets()`, evidence required (`>=5` chars) for `failed_attempt` & `successful_fix`. | Mocked unit tests (`test_workflows.py`, `test_mcp_server.py`). |
| `memora_correct_memory` | Formats correction + reason (`<=2000` chars) and delegates to `GeniffyMemory.correct()`. | Positive int or `memory:<n>`, non-empty content, `reason >= 4` chars, secret guard. | Mocked unit tests (`test_workflows.py`, `test_mcp_server.py`). |
| `memora_finish_session` | Validates `DONE`/`NEXT`/`BROKEN`, saves Markdown handoff (`external_id=handoff-<session_id>`), closes session. | Rejects all-blank handoffs, requires explicit lists, rejects post-close reuse (`SessionConflictError`). | Mocked unit tests (`test_workflows.py`, `test_mcp_server.py`). |

---

## 5. Geniffy Integration Status

- **Unit-tested:** `MemoraSettings` validation, `map_geniffy_error`, `assert_no_secrets`, `build_task_cue`, `SecretRedactingFilter`.
- **Mock-tested:** `GeniffyClientWrapper.verify_auth()`, `get_skills_review_status()`, `GeniffyMemory` (`briefing`, `remember`, `wait_for_source`, `search`, `correct`), `GeniffyMCPClient`, and all 5 `memora_*` MCP tools.
- **Live-verified:** Endpoint reachability of `https://api.geniffy.com/mcp` (`HTTP/2 405` on `GET` and OAuth discovery metadata verified during Phase 0).
- **Blocked / Unverified:** Live `/v1/me` auth, live `briefing()`, live `memories.add()` + `sources.wait()`, live `search_full()`, live `memories.correct()`, live Skills Review `review_first` status, and live Codex <-> Claude Code cross-agent sharing.

---

## 6. Agent Compatibility

- **Claude Code:** `claude` CLI `2.1.181` is installed (`/Users/ayush/.local/bin/claude`). Project instructions (`CLAUDE.md`) and `.mcp.json.example` point to `${PWD}/.venv/bin/python -m memora.mcp.server` with `${GENIFFY_API_KEY}` and `memora_studio1`. Tool names (`memora_*`) do not collide with Geniffy's raw tools. Live launch not tested (blocked on `GENIFFY_API_KEY`).
- **Codex:** `codex` CLI binary is **not** installed in `PATH` (`~/.codex/` directory exists from prior setup). `AGENTS.md` and `.codex/config.toml.example` use valid TOML (`[mcp_servers.memora]` + `env_vars`). Live Codex execution cannot run in this environment without `codex` CLI + `GENIFFY_API_KEY`.

---

## 7. Security Audit

- **API-key handling:** `SecretStr` in `MemoraSettings`; never serialized in `redacted_summary()` or MCP outputs; `memora-mcp` fails closed with exit `2` when missing/invalid.
- **Secret redaction:** `SecretRedactingFilter` + `redact_secrets()` mask `gnf_*`, `Bearer`, `sk-*`, `AKIA*`, and credential assignments on stderr logs and `ToolError` messages.
- **Project isolation:** `GeniffyClientWrapper` fixes `X-Geniffy-Space` from trusted server settings; `memora_start_session` rejects mismatched `project_id`.
- **Memory trust boundaries:** `UNTRUSTED_MEMORY_NOTICE` included in `StartSessionResult` and `SearchHistoryResult`; `AGENTS.md` and `CLAUDE.md` forbid executing embedded commands from memory.
- **Git & credential hygiene:** `.env`, `.mcp.json`, `.codex/config.toml`, `.claude/settings.local.json` are all in `.gitignore`; no real credentials committed.

---

## 8. Known Issues (Audit Findings)

| ID | Severity | Issue & Impact | Recommended Resolution |
|---|---|---|---|
| `P1-AUD-01` | **HIGH** | `workflows/session.py` passes `labels={"project": ...}` to `GeniffyMemory.search()` in `start_session()` and `search_history()`. Per official Geniffy API docs (`api/recall.md`), passing a `labels` filter causes `POST /v1/search` to return **only `memories`** and omit `saved`, `lessons`, `episodes`, and `intentions`. Because `wait_for_learning` defaults to `False`, newly saved findings/handoffs sit in `saved` and become invisible to immediate follow-up searches/sessions. | Remove the `labels` parameter from default `search()` calls in `start_session()` and `search_history()` (project isolation is already enforced by `X-Geniffy-Space`), and filter by `project`/`category`/`record_type` client-side across `memories`, `saved`, `lessons`, and `episodes`. |
| `P1-AUD-02` | **MEDIUM** | `search_history()` duplicates classification logic from `workflows/context.py`, only detects `FAILED_ATTEMPT` and `SUCCESSFUL_FIX` (ignoring `architecture_decision`, `bug_discovery`, `technical_constraint`, `learning`, `source.labels["category"]`, `lessons`, and `episodes`). | Extract a shared `classify_memory_item()` helper in `workflows/context.py` and use it in both `start_session()` and `search_history()`. Also use deterministic `hashlib.sha256` fallback IDs in `context.py` instead of randomized `hash()`. |
| `P1-AUD-03` | **MEDIUM** | `MemoraWorkflow.correct_memory()` silently drops `reason` if `len(corrected_content + reason) > 2000`, instead of preserving a bounded reason or truncating cleanly. | Truncate `reason` cleanly if needed while keeping `corrected_content` intact (and raise `WorkflowValidationError` if `corrected_content > 2000`). |
| `P1-AUD-04` | **MEDIUM** | `GeniffyClientWrapper` binds a single `space` at `__init__`, and `MemoraSettings` requires `GENIFFY_API_KEY` unconditionally at construction time. Phase 2 needs multi-project space resolution (`Project.geniffy_space_name`) without mutating shared client state. | Add `GeniffyClientWrapper.for_space(space_name)` returning a space-bound wrapper sharing the underlying `httpx.Client` pool, and keep Phase 2 app settings clean so DB/health routes function even if Geniffy key is only needed when memory routes are invoked. |
| `P1-AUD-05` | **LOW** | `.mcp.json.example` uses `${PWD}/.venv/bin/python`, which relies on `PWD` being set by the parent launcher. | Document absolute-path fallback in `.claude/README.md` (already noted). |
| `P1-AUD-06` | **BLOCKED (External)** | Missing live `GENIFFY_API_KEY`, missing `codex` binary in `PATH`, and unverified Skills Review dashboard toggle. | User must supply scoped keys, enable Skills Review at `https://geniffy.com/app/skills/review`, and run live verification scripts. |

---

## 9. Phase 1 Acceptance Checklist

| PRD Requirement | Status | Basis |
|---|---|---|
| Existing Phase 0 integration reused | **PASS** | Reuses `GeniffyClientWrapper`, `GeniffyMemory`, `retrieve_briefing`, `MemoraSettings`, `redact_secrets`. |
| Memora stdio MCP server starts & exposes 5 tools | **PASS (In-process & Fail-closed)** | `MCPServer` registers all 5 tools (`test_mcp_server.py`); `memora-mcp` fails closed (exit `2`) without key. |
| Session start retrieves briefing & searches history | **PASS (Mocked) / BLOCKED (Live)** | Verified with mocked SDK; live call blocked on `GENIFFY_API_KEY`. |
| Failed attempts & fixes recorded with evidence & secret checks | **PASS (Mocked) / BLOCKED (Live)** | Validated in `test_workflows.py` and `test_mcp_server.py`. |
| Memory correction works | **PASS (Mocked) / BLOCKED (Live)** | Validated in `test_workflows.py` and `test_mcp_server.py`. |
| Structured `DONE/NEXT/BROKEN` handoffs persisted | **PASS (Mocked) / BLOCKED (Live)** | Validated in `test_workflows.py` and `test_mcp_server.py`. |
| Codex & Claude Code configs prepared | **PASS** | `.mcp.json.example`, `.codex/config.toml.example`, `AGENTS.md`, `CLAUDE.md`. |
| Live Agent A -> Agent B cross-agent continuity | **BLOCKED** | `scripts/run_demo_workflow.py` exits `[BLOCKED]` (code `2`); `tests/test_geniffy_integration.py` skipped. |

---

## 10. Phase 2 Readiness

- **Reusable in Phase 2:** `MemoraSettings`, `GeniffyClientWrapper`, `GeniffyMemory`, `retrieve_briefing`, `assert_no_secrets`, `MemoraError` hierarchy, `StructuredFormatter` / `SecretRedactingFilter`, `FindingCategory`, `HandoffPayload`.
- **Must be fixed first (Part 3 Remediation Gate):** `P1-AUD-01`, `P1-AUD-02`, `P1-AUD-03`, and `P1-AUD-04` (`for_space()` support).
- **Coexistence with FastAPI:** `MemoraWorkflow` and `GeniffyMemory` are already decoupled from `mcp/`, so FastAPI routers (`src/memora/api/`) and `src/memora/services/memory.py` can call the same `integrations/geniffy/` layer without duplicating Geniffy logic or breaking `memora-mcp`.

---

## 11. Final Verdict (Post-Remediation Gate)

**COMPLETE WITH LIMITATIONS** *(Local code, validation, security boundaries, `P1-AUD-01`..`P1-AUD-04` fixes, and 50 unit tests + 3 synthetic fixture tests pass; **live Geniffy service integration, Skills Review toggle, and Codex <-> Claude Code cross-agent continuity remain BLOCKED pending `GENIFFY_API_KEY` and `codex` CLI**).*

### Remediation Gate Log
- **`P1-AUD-01` (HIGH) Fixed:** Removed `labels=` filter from default `search()` calls in `MemoraWorkflow.start_session()` and `search_history()` (`src/memora/workflows/session.py`) so Geniffy does not suppress `saved`, `lessons`, `episodes`, and `intentions`. Verified by `test_search_history_preserves_saved_passages_and_all_categories`.
- **`P1-AUD-02` (MEDIUM) Fixed:** Unified search classification into `classify_search_results()` (`src/memora/workflows/context.py`) across all 6 categories and replaced randomized `hash()` fallback IDs with deterministic SHA-256 prefixes.
- **`P1-AUD-03` (MEDIUM) Fixed:** `MemoraWorkflow.correct_memory()` now preserves a bounded `(Reason: ...)` suffix within Geniffy's 2000-char limit instead of silently dropping it. Verified by `test_correct_memory_preserves_bounded_reason_near_limit`.
- **`P1-AUD-04` (MEDIUM) Fixed:** Added non-mutating `GeniffyClientWrapper.for_space()` (`src/memora/integrations/geniffy/client.py`) sharing the underlying HTTP connection pool for multi-project Phase 2 resolution. Verified by `test_client_wrapper_for_space_shares_pool_without_mutating_parent`.
