# Codex — Geniffy Shared Memory Setup

Codex uses TOML configuration (`~/.codex/config.toml` or project-local `.codex/config.toml` in trusted repositories) and reads the bearer token from `GENIFFY_API_KEY` via `bearer_token_env_var`.

## Option A: Bare Geniffy MCP Server (TOML)

1. Export a **space-scoped** `GENIFFY_API_KEY` for `memora_studio1` in your shell before starting Codex:
   ```bash
   export GENIFFY_API_KEY="gnf_live_..."
   ```
2. Add the following block to your Codex configuration (`~/.codex/config.toml` or `.codex/config.toml`):
   ```toml
   [mcp_servers.geniffy]
   url = "https://api.geniffy.com/mcp"
   bearer_token_env_var = "GENIFFY_API_KEY"
   ```
   (A copyable template is provided in `.codex/config.toml.example`.)

> **Important:** `codex mcp login geniffy` uses OAuth, which reaches your personal Geniffy memory rather than a team/project space (`https://docs.geniffy.com/mcp/sign-in`). Use `bearer_token_env_var = "GENIFFY_API_KEY"` with a space-scoped key so Codex and Claude Code share `memora_studio1`.

## Option B: Official Geniffy Codex Plugin

Per `https://docs.geniffy.com/mcp/codex`:
```bash
codex plugin marketplace add Geniffy/geniffy-codex
codex plugin add geniffy@geniffy
```
When `GENIFFY_API_KEY` is set in the environment, the Codex plugin uses it instead of interactive browser sign-in.
