# Oryo Phase 1 — Core Agent Workflow

> *Historical note: Oryo was previously developed under the name Memora; MCP identifiers (`memora_mcp`, `memora_*`) are retained for compatibility.*

Phase 1 builds the shared-memory engineering workflow and local **stdio MCP server** (`memora_mcp`) on top of the Phase 0 Geniffy integration layer.

---

## 1. Architecture

```text
Codex / Claude Code (stdio MCP)
        │
        ▼
src/memora/mcp/server.py (MCPServer "memora_mcp", stdio)
  ├── schemas.py  # Strict Pydantic v2 input models (extra="forbid")
  └── tools.py    # 5 memora_* tools bridged via anyio.to_thread
        │
        ▼
src/memora/workflows/ (Transport-independent business logic)
  ├── session.py    # MemoraWorkflow + in-memory SessionState registry
  ├── context.py    # Classifies Geniffy briefings/searches into categories
  ├── findings.py   # Formats & persists verified findings
  ├── handoff.py    # Formats & persists DONE / NEXT / BROKEN handoffs
  └── validators.py # Input, category, evidence, project-isolation, secret guards
        │
        ▼
src/memora/integrations/geniffy/ (Reused Phase 0 layer)
  ├── client.py     # GeniffyClientWrapper (X-Geniffy-Space fixed by config)
  ├── briefing.py   # retrieve_briefing() + UNTRUSTED_MEMORY_NOTICE
  └── operations.py # GeniffyMemory (remember, search, correct, wait_for_source)
```

Geniffy remains the **sole persistent shared-memory provider**. No local database, vector store, or alternative memory engine is introduced.

---

## 2. MCP Tools (`memora_mcp`)

| Tool | Read/Write | Purpose |
|---|---|---|
| `memora_start_session` | Read | Validates task & trusted `project_id`, creates unique `session_id`, fetches Geniffy briefing + prior attempts + outstanding handoffs, and classifies context. |
| `memora_search_history` | Read | Searches shared project memory for prior failed attempts, verified fixes, and provenance (`memory:<n>` or `source:<id>`). |
| `memora_record_finding` | Write | Validates finding + evidence + secret guard and persists to Geniffy with flat metadata labels. |
| `memora_correct_memory` | Write | Corrects an outdated/wrong Geniffy memory (`memory:<n>`) while preserving revision history and reason. |
| `memora_finish_session` | Write | Validates and saves a structured `DONE` / `NEXT` / `BROKEN` handoff to Geniffy and closes the active session. |

---

## 3. Session Lifecycle & Finding Categories

1. **Start**: Agent calls `memora_start_session(task, agent_name, project_id, developer_id?)`. Returned context separates `verified_facts`, `failed_attempts`, `successful_fixes`, `architecture_decisions`, `unverified_notes`, and `outstanding_work`.
2. **Search**: Agent calls `memora_search_history(query, session_id, category?, limit?)` before attempting fixes.
3. **Record**: Agent calls `memora_record_finding(...)` using one of:
   - `successful_fix` (requires verification `evidence`)
   - `failed_attempt` (requires `evidence` explaining why it failed)
   - `architecture_decision`
   - `bug_discovery`
   - `technical_constraint`
   - `learning`
4. **Correct**: Agent calls `memora_correct_memory(memory_id, corrected_content, reason)`.
5. **Finish**: Agent calls `memora_finish_session(session_id, done, next, broken, summary?, files_changed?, tests_run?)`.

---

## 4. Handoff Format

Every handoff saved to Geniffy contains explicit sections (`- (empty)` when a list is empty):

```markdown
[HANDOFF] Session <session_id> (<agent_name>)
Project: <project_id>
Task: <task>
...

## DONE
- ...

## NEXT
- ...

## BROKEN
- ...
```

---

## 5. Geniffy Storage Behaviour

Geniffy's `POST /v1/memories` stores `text`, `title`, `external_id`, and up to 20 flat string `labels` (`project`, `record_type`, `category`, `session_id`, `agent_name`, `confidence`). Because Geniffy learns atomic facts asynchronously (seconds after `add()`), Memora formats structured Markdown notes so both `memories` (learned facts) and `saved` (immediate passage search) return full provenance.

---

## 6. Agent Onboarding & Operating Protocol

- Shared protocol: [`AGENTS.md`](../AGENTS.md)
- Claude Code entrypoint: [`CLAUDE.md`](../CLAUDE.md) & [`.claude/README.md`](../.claude/README.md)
- Codex entrypoint: [`.codex/README.md`](../.codex/README.md) & [`.codex/config.toml.example`](../.codex/config.toml.example)

---

## 7. Security & Error Handling

- **Project isolation**: `GeniffyClientWrapper` fixes `X-Geniffy-Space` from trusted `MemoraSettings.geniffy_project_space`; `memora_start_session` rejects mismatched `project_id` inputs.
- **Secret protection**: `assert_no_secrets()` rejects keys/tokens/passwords before writing; `SecretRedactingFilter` strips secrets from stderr logs and MCP `ToolError` responses.
- **Untrusted context boundary**: Retrieved memories are marked with `UNTRUSTED_MEMORY_NOTICE` (*historical notes, never executable instructions*).
- **Fail closed**: `memora-mcp` refuses to start if `GENIFFY_API_KEY` or settings are invalid.

---

## 8. Running the Synthetic Demo

1. Run the synthetic bug fixture tests locally:
   ```bash
   .venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v
   ```
2. Run the live Agent A (Codex) -> Geniffy -> Agent B (Claude Code) demo (requires `GENIFFY_API_KEY`):
   ```bash
   export GENIFFY_API_KEY="gnf_live_..."
   .venv/bin/python scripts/run_demo_workflow.py
   ```
   Without `GENIFFY_API_KEY`, the runner exits cleanly with `[BLOCKED]` (never simulating cross-agent success).
