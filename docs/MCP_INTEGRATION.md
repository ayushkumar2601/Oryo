# Geniffy MCP Integration Guide (`https://api.geniffy.com/mcp`)

Oryo connects coding agents to Geniffy using Geniffy's official remote MCP server alongside the local `memora_mcp` workflow server.

---

## 1. MCP Server Protocol & Transport

Per [docs.geniffy.com/mcp](https://docs.geniffy.com/mcp) and [docs.geniffy.com/mcp/other-clients](https://docs.geniffy.com/mcp/other-clients):

- **Endpoint**: `https://api.geniffy.com/mcp`
- **Transport**: Streamable HTTP (`POST` JSON-RPC 2.0; `GET` returns `405 Method Not Allowed`).
- **Supported MCP protocol versions**: `2025-11-25`, `2025-06-18`, `2025-03-26`, `2024-11-05`.
- **Available Tools (13 total)**:
  - **Read-only (8)**: `briefing`, `search`, `fetch`, `ask`, `profile`, `list_memories`, `skills`, `sessions`
  - **Mutating (5)**: `remember`, `correct`, `forget`, `check_skill`, `skill_outcome`

## 2. Authentication: OAuth vs. Space-Scoped API Key

- **OAuth 2.1 browser sign-in** (`codex mcp login geniffy`, Claude `/mcp -> Authenticate`): reaches the signed-in user's **personal** Geniffy memory only — **not** shared team spaces (`https://docs.geniffy.com/mcp/sign-in`).
- **API key (`Authorization: Bearer $GENIFFY_API_KEY`)**: required for shared team spaces (`memora_studio1`).
  - With a **space-scoped key** (`POST /v1/keys`), all 13 MCP tools automatically operate inside `memora_studio1` and do not accept/require a `space` parameter.
  - With an account-level key, tools accept an optional `space` argument (`"space": "memora_studio1"`).

## 3. Codex Configuration (TOML)

Codex uses TOML (`~/.codex/config.toml` or `.codex/config.toml` in trusted repos) with `bearer_token_env_var`:

```toml
[mcp_servers.geniffy]
url = "https://api.geniffy.com/mcp"
bearer_token_env_var = "GENIFFY_API_KEY"
```

Template file: [`.codex/config.toml.example`](../.codex/config.toml.example).

Before starting Codex:
```bash
export GENIFFY_API_KEY="gnf_live_..."   # space-scoped key for memora_studio1
```

Optional official plugin (`Geniffy/geniffy-codex`):
```bash
codex plugin marketplace add Geniffy/geniffy-codex
codex plugin add geniffy@geniffy
```
When `GENIFFY_API_KEY` is exported, the plugin uses it instead of interactive browser sign-in.

## 4. Claude Code Configuration (`.mcp.json`)

Claude Code uses project-root `.mcp.json` with `${GENIFFY_API_KEY}` header interpolation:

```json
{
  "mcpServers": {
    "geniffy": {
      "type": "http",
      "url": "https://api.geniffy.com/mcp",
      "headers": {
        "Authorization": "Bearer ${GENIFFY_API_KEY}"
      }
    }
  }
}
```

Template file: [`.mcp.json.example`](../.mcp.json.example).

Setup commands:
```bash
export GENIFFY_API_KEY="gnf_live_..."   # space-scoped key for memora_studio1
cp .mcp.json.example .mcp.json
# Or via CLI:
claude mcp add --scope project --transport http geniffy https://api.geniffy.com/mcp \
  --header 'Authorization: Bearer ${GENIFFY_API_KEY}'
```

Optional official plugin (`Geniffy/geniffy-claude-code`):
```text
/plugin marketplace add Geniffy/geniffy-claude-code
/plugin install geniffy@geniffy
```

## 5. Manual Endpoint Smoke Check

You can test MCP connectivity using the MCP Inspector or `scripts/verify_geniffy.py`:

```bash
npx @modelcontextprotocol/inspector
# Choose Streamable HTTP -> https://api.geniffy.com/mcp
```
