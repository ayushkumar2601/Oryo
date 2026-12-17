# Claude Code — Oryo MCP Setup

Oryo runs as a local **stdio MCP server** (`memora_mcp`, retained for compatibility) wrapping Geniffy (`memora_studio1`) and exposing the five workflow tools (`memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`).

## Setup (Project-Scoped)

1. Ensure the Python 3.12 virtual environment is installed (`pip install -e ".[dev]"`).
2. Export a **space-scoped** `GENIFFY_API_KEY` for `memora_studio1`:
   ```bash
   export GENIFFY_API_KEY="gnf_live_..."
   export GENIFFY_PROJECT_SPACE="memora_studio1"
   export MEMORA_PROJECT_ID="memora_studio1"
   ```
3. Copy `.mcp.json.example` to `.mcp.json` (gitignored) and replace `${PWD}` if your client does not expand it (or use `claude mcp add` below):
   ```bash
   claude mcp add --scope project memora -- "$PWD/.venv/bin/python" -m memora.mcp.server
   ```
4. Start `claude` in the project root, approve the `memora` server, and verify with `/mcp`.

## Optional Direct Geniffy MCP Fallback

If you also want Geniffy's raw MCP tools (`briefing`, `search`, `remember`, `correct`) as an optional fallback, add `geniffy` pointing to `https://api.geniffy.com/mcp` with `Authorization: Bearer ${GENIFFY_API_KEY}`. Oryo's compatibility tools are all prefixed `memora_*`, so there are no tool-name collisions; prefer `memora_*` during normal development so sessions, categories, and `DONE/NEXT/BROKEN` handoffs remain structured.
