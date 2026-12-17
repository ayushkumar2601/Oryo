# Kiro IDE — Oryo MCP Setup

Kiro connects to the local **Oryo stdio MCP server** (`memora_mcp`, retained for compatibility) to share Geniffy project memory (`memora_studio1`) with **Antigravity** and other coding agents.

## Workspace Files Created

- `.kiro/settings/mcp.json` (gitignored local workspace config, copied from `.kiro/settings/mcp.json.example`)
- `.kiro/steering/oryo-protocol.md` (always-on steering rules enforcing `memora_start_session` with `agent_name: "kiro"`, `memora_search_history`, `memora_record_finding`, and `memora_finish_session`)

## Setup

1. Ensure `.venv` exists (`pip install -e ".[dev]"`).
2. Add your `memora_studio1`-scoped `GENIFFY_API_KEY` to root `.env` (`cp .env.example .env`).
   - `.kiro/settings/mcp.json` intentionally omits a hardcoded key (and avoids unexpanded `${GENIFFY_API_KEY}` strings in GUI launches) so `memora.mcp.server` reads `GENIFFY_API_KEY` directly from `.env` in the workspace root (or from your shell env if already exported).
3. Open this folder (`/Users/ayush/Desktop/oryo`) in Kiro IDE (`kiro .`), verify the `memora` MCP server shows connected in the MCP panel, and confirm all 5 `memora_*` tools appear.
