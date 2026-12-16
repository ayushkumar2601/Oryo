# Claude Code — Geniffy Shared Memory Setup

Claude Code connects to Geniffy's official MCP server (`https://api.geniffy.com/mcp`) using project-scoped configuration without committing credentials.

## Option A: Bare Geniffy MCP Server (Project `.mcp.json`)

1. Ensure `GENIFFY_API_KEY` is exported in your shell environment using a **space-scoped key** for `memora_studio1`:
   ```bash
   export GENIFFY_API_KEY="gnf_live_..."
   ```
2. Copy the example MCP config to the project root (`.mcp.json` is gitignored):
   ```bash
   cp .mcp.json.example .mcp.json
   ```
3. Or register via the Claude Code CLI at project scope:
   ```bash
   claude mcp add --scope project --transport http geniffy https://api.geniffy.com/mcp \
     --header 'Authorization: Bearer ${GENIFFY_API_KEY}'
   ```
4. Start `claude` inside the project root, approve the `.mcp.json` server when prompted, and verify with `/mcp`.

> **Important:** With browser OAuth (`/mcp` -> Authenticate without `GENIFFY_API_KEY`), Geniffy connects to your personal memory rather than the shared `memora_studio1` project space. For cross-agent team sharing, use a space-scoped `GENIFFY_API_KEY`.

## Option B: Official Geniffy Claude Code Plugin

Per `https://docs.geniffy.com/mcp/claude-code`:
```text
/plugin marketplace add Geniffy/geniffy-claude-code
/plugin install geniffy@geniffy
```
When `GENIFFY_API_KEY` is set in the environment, the plugin uses it for both its hooks and MCP tools in the scoped space.
