# Memora — Shared Memory Infrastructure for Coding Agents (Phase 0)

**Memora** is shared memory infrastructure for multi-agent engineering workflows (Studio1 Buildathon 2026 — PS-05). It gives coding agents (such as Codex and Claude Code) a single shared project memory backed by **Geniffy** so that verified fixes, failed approaches, architectural decisions, and constraints persist across tools and fresh sessions.

> **Scope notice:** This repository currently contains **Phase 0** only — the Geniffy integration foundation, MCP/agent setup, verification scripts, unit tests, and audit documentation. No Phase 1 dashboard, database schema, or session UI has been implemented yet.

---

## Architecture (Phase 0)

```text
Memora Project (space: memora_studio1)
    │
    ├── Official Geniffy MCP Server (https://api.geniffy.com/mcp, Streamable HTTP)
    │     ├── Codex Agent      (TOML config + GENIFFY_API_KEY env var)
    │     └── Claude Code Agent (.mcp.json + ${GENIFFY_API_KEY})
    │
    └── Python 3.12 Integration Layer (src/memora/)
          ├── config/settings.py               # Pydantic settings + validation
          ├── integrations/geniffy/client.py   # Space-scoped Geniffy SDK + review check
          ├── integrations/geniffy/briefing.py # Task-specific briefing retrieval
          ├── integrations/geniffy/operations.py # remember / search / correct + secret guard
          ├── integrations/geniffy/mcp_client.py # Streamable HTTP MCP probe
          ├── core/exceptions.py               # Secret-safe error hierarchy
          └── utils/logging.py                 # Structured JSON logs + redaction
```

**Geniffy is the sole persistent shared-memory provider.** No competing vector store or memory server is used.

---

## Prerequisites

- **Python 3.12+** (tested on Python 3.12.16)
- **Geniffy account**: [https://geniffy.com/app?signup=1](https://geniffy.com/app?signup=1)
- **Space-scoped Geniffy API key(s)** for `memora_studio1` (created from an account key via `POST /v1/keys` or the Geniffy dashboard)
- **Node.js 18+** (required by Geniffy coding-agent plugins / MCP Inspector)
- **Coding agents**: Claude Code CLI and/or Codex CLI / IDE extension

---

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Environment Setup

1. Copy `.env.example` to `.env` (`.env` is ignored by Git):
   ```bash
   cp .env.example .env
   ```
2. Set `GENIFFY_API_KEY` (prefer a **space-scoped teammate key** restricted to `memora_studio1`) and verify `GENIFFY_PROJECT_SPACE=memora_studio1`.
3. Validate local configuration without exposing secrets:
   ```bash
   python scripts/check_environment.py
   ```

## Connecting Codex & Claude Code

- **Codex**: See [`.codex/README.md`](.codex/README.md) and [`.codex/config.toml.example`](.codex/config.toml.example).
- **Claude Code**: See [`.claude/README.md`](.claude/README.md) and [`.mcp.json.example`](.mcp.json.example).
- **Full MCP guide**: See [`docs/MCP_INTEGRATION.md`](docs/MCP_INTEGRATION.md).

## Running Tests & Live Verification

```bash
# Static checks & unit tests (mocked Geniffy)
ruff check src tests scripts
pytest

# Live Geniffy integration verification (requires valid GENIFFY_API_KEY)
python scripts/verify_geniffy.py
```

## Current Limitations (Phase 0)

- Live Geniffy integration and cross-agent (Codex -> Claude Code) retrieval require a valid `GENIFFY_API_KEY` and manual execution in Codex and Claude Code sessions (see [`docs/PHASE_0_VERIFICATION.md`](docs/PHASE_0_VERIFICATION.md)).
- `codex` CLI binary is not currently on `PATH` in this environment (`claude` CLI `2.1.181` is installed).
- Skills Review (`Approve everything first`) must be toggled manually in the Geniffy web app if not already enabled (`https://geniffy.com/app/skills/review`).
