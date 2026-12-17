# Antigravity Workspace Plugin — Oryo Shared Memory (`oryo-memora`)

This Antigravity workspace plugin mounts Oryo's local stdio MCP server (`memora_mcp`) backed by Geniffy (`memora_studio1`) so **Antigravity** and **Kiro** share persistent engineering memory at **\$0 LLM API cost**.

## How It Works

- `plugin.json`: Registers the workspace plugin under `.agents/plugins/oryo-memora/`.
- `mcp_config.json`: Local gitignored MCP config (from `mcp_config.json.example`) running `.venv/bin/python -m memora.mcp.server` inside the repository root so it reads `GENIFFY_API_KEY` from `.env` automatically without storing any secret in JSON.
- [AGENTS.md](../../../AGENTS.md): Automatically loaded by Antigravity as always-on repository rules instructing `memora_start_session` (`agent_name: "antigravity"`), `memora_search_history`, `memora_record_finding`, and `memora_finish_session`.

## Reload / Fallback Verification

1. Put your `memora_studio1`-scoped `GENIFFY_API_KEY` in root `.env`.
2. Open **Additional Options (...) > MCP Servers** in Antigravity and verify **`memora`** tools are loaded.
3. If your Antigravity build only scans global `~/.gemini/config/mcp_config.json` (`~/.gemini/antigravity/mcp_config.json`), merge the `memora` block from `mcp_config.json` into `~/.gemini/config/mcp_config.json` (never committing `GENIFFY_API_KEY`).
