# Codex — Oryo MCP Setup

Codex connects to the local **Oryo stdio MCP server** (`memora_mcp`, retained for compatibility) using TOML configuration and reads `GENIFFY_API_KEY` from the environment.

## Setup

1. Ensure the Python 3.12 virtual environment is installed (`pip install -e ".[dev]"`).
2. Export your **space-scoped** `GENIFFY_API_KEY` for `memora_studio1`:
   ```bash
   export GENIFFY_API_KEY="gnf_live_..."
   export GENIFFY_PROJECT_SPACE="memora_studio1"
   export MEMORA_PROJECT_ID="memora_studio1"
   ```
3. Add `[mcp_servers.memora]` from `.codex/config.toml.example` into your Codex configuration (`~/.codex/config.toml` or `.codex/config.toml` in a trusted repo), using the absolute path to `.venv/bin/python` if launching outside the repo root.

## Optional Direct Geniffy MCP Fallback

Direct Geniffy MCP (`https://api.geniffy.com/mcp` with `bearer_token_env_var = "GENIFFY_API_KEY"`) is included commented out in `.codex/config.toml.example`. Prefer Oryo's `memora_*` tools for structured findings and `DONE/NEXT/BROKEN` handoffs; there is no tool-name overlap with Geniffy's raw tools.
