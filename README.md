# Memora — Shared Memory Infrastructure for Coding Agents

**Memora** is shared memory infrastructure for multi-agent engineering workflows (Studio1 Buildathon 2026 — PS-05). Coding agents (Codex, Claude Code) share one **Geniffy** project space (`memora_studio1`) through Memora's workflow layer and local stdio MCP server (`memora_mcp`) so verified fixes, failed attempts, architectural decisions, and `DONE / NEXT / BROKEN` handoffs persist across fresh sessions and tools.

---

## Architecture (Phase 0 + Phase 1)

```text
Codex / Claude Code
  ├── Primary: Memora stdio MCP (src/memora/mcp/server.py)
  │     ├── memora_start_session
  │     ├── memora_search_history
  │     ├── memora_record_finding
  │     ├── memora_correct_memory
  │     └── memora_finish_session
  └── Optional fallback: Official Geniffy MCP (https://api.geniffy.com/mcp)
        │
        ▼
Workflow Layer (src/memora/workflows/)
  ├── session.py    # Session lifecycle + active session checks
  ├── context.py    # Categorizes Geniffy briefings & searches
  ├── findings.py   # Formats & saves verified findings
  ├── handoff.py    # Formats & saves DONE/NEXT/BROKEN handoffs
  └── validators.py # Evidence, project-isolation, and secret checks
        │
        ▼
Geniffy Integration Layer (src/memora/integrations/geniffy/)
  ├── client.py     # GeniffyClientWrapper (space-scoped SDK + review check)
  ├── briefing.py   # retrieve_briefing() + untrusted context notice
  ├── operations.py # GeniffyMemory (remember, search, correct, wait)
  └── mcp_client.py # Streamable HTTP JSON-RPC probe
```

**Geniffy is the sole persistent shared-memory provider.** No Phase 2 UI, PostgreSQL schema, or alternative memory engine is included yet.

---

## Installation & Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Set a space-scoped `GENIFFY_API_KEY` for `memora_studio1` in `.env` or your shell (see [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md)), then check your environment:

```bash
python scripts/check_environment.py
```

## Starting & Connecting the Memora MCP Server

Run manually over stdio:
```bash
.venv/bin/python -m memora.mcp.server
# or via installed console script:
.venv/bin/memora-mcp
```

Configure coding agents:
- **Shared agent protocol**: [`AGENTS.md`](AGENTS.md) and [`CLAUDE.md`](CLAUDE.md)
- **Claude Code**: [`.claude/README.md`](.claude/README.md) and [`.mcp.json.example`](.mcp.json.example)
- **Codex**: [`.codex/README.md`](.codex/README.md) and [`.codex/config.toml.example`](.codex/config.toml.example)
- **Full Phase 1 guide**: [`docs/PHASE_1_WORKFLOW.md`](docs/PHASE_1_WORKFLOW.md)

## Testing & Synthetic Demo

```bash
# Lint & unit tests (mocked Geniffy)
ruff check src tests scripts demo
pytest

# Live Geniffy SDK + MCP verification (requires GENIFFY_API_KEY)
python scripts/verify_geniffy.py

# Synthetic connection-pool demo fixture tests
pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v

# Live cross-agent demo runner (requires GENIFFY_API_KEY; prints [BLOCKED] if unset)
python scripts/run_demo_workflow.py
```

## Documentation Index

- [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md) — Space-scoped keys & Skills Review setup
- [`docs/MCP_INTEGRATION.md`](docs/MCP_INTEGRATION.md) — Direct Geniffy MCP details
- [`docs/PHASE_1_WORKFLOW.md`](docs/PHASE_1_WORKFLOW.md) — Phase 1 tools, workflow, and demo guide
- [`docs/AGENT_ONBOARDING.md`](docs/AGENT_ONBOARDING.md) — Coding agent protocol
- [`docs/PHASE_0_VERIFICATION.md`](docs/PHASE_0_VERIFICATION.md) — Phase 0 audit & verification status
