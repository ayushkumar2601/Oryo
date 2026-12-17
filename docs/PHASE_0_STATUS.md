# Phase 0 Status — Memora

- **Phase:** Phase 0 (Geniffy Integration Foundation)
- **Status:** **Code Complete / Blocked on Live Credentials & Cross-Agent Run**
- **Target Shared Space:** `memora_studio1`
- **Last Verified:** 2026-12-16

## Checklist

- [x] Repository has a clean integration-oriented structure (`src/memora/`, `scripts/`, `tests/`, `docs/`, `config/`).
- [x] Official Geniffy documentation consulted (`docs.geniffy.com`, `/recall/teams`, `/recall/review`, `/mcp`, `/sdks/python`, `/api/keys`).
- [x] Environment & secret safeguards implemented (`.gitignore`, `.env.example`, `SecretStr`, log redaction, pre-write secret guard).
- [x] Static checks and 36 unit tests pass (`compileall`, `ruff check`, `pytest`).
- [x] Codex & Claude Code MCP example configs and onboarding docs created (without touching global configs).
- [ ] Shared project memory space `memora_studio1` verified live with `GENIFFY_API_KEY`.
- [ ] Teammate/agent space-scoped keys minted and verified (`limited=True`).
- [ ] Live Geniffy briefing, write, persistence, and MCP search verified via `scripts/verify_geniffy.py`.
- [ ] Skills Review (`Approve everything first`) enabled in Geniffy dashboard and verified via `/v1/review`.
- [ ] Live cross-agent retrieval (Codex -> Claude Code) verified in fresh sessions.
