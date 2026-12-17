# Oryo — Pre-Rebrand Repository Audit (`Memora -> Oryo`)

- **Audit Date:** 2026-12-17
- **Repository Root:** `/Users/ayush/Desktop/oryo`
- **Scope:** Full scan of tracked & source files (excluding `.git`, `.venv`, `node_modules`, `.next`, `.pytest_cache`, `.ruff_cache`, `__pycache__`).

---

## 1. Repository Scan Metrics (Exact Pre-Rename Counts)

- **Total files inspected:** `312`
- **Files containing `Memora`/`memora`/`MEMORA`:** `150`
- **Total occurrences by exact casing:**
  - `Memora`: `382`
  - `memora`: `988`
  - `MEMORA`: `65`
  - **Total:** `1,435`
- **Key compatibility tokens observed within those counts:**
  - `memora_mcp`: `17`
  - `memora_*` identifiers (`memora_studio1`, `memora_start_session`, `memora_pgdata`, etc.): `389`
  - `MEMORA_*` env/test markers (`MEMORA_AUTH_SECRET`, `MEMORA_PROJECT_ID`, `MEMORA_PHASE0_TEST`, etc.): `65`

---

## 2. Classification & Action Matrix

| Category | Representative Examples & Locations | Observed Volume | Action Decision |
|---|---|---|---|
| **User-facing branding** | `Memora`, `Memora Studio1`, `Memora Backend` in UI, `README.md`, `config/project.example.json`, `docs/` | ~260 hits | **Rename to Oryo** |
| **Documentation identity** | Root `README.md`, `technicaldocumentation.md`, `AGENTS.md`, `CLAUDE.md`, `frontend/README.md`, `docs/*.md`, `demo/synthetic_pool_app/README.md` | ~450 hits | **Rename current product identity to Oryo**; clarify legacy origin once |
| **Frontend UI text & metadata** | `frontend/app/layout.tsx` (`title`), `frontend/components/app-shell.tsx` (`M` badge + sidebar + breadcrumb), `frontend/features/auth/auth-form.tsx`, `dashboard`, `evaluations`, `settings`, `team`, `project-create`, BFF error strings | `17` UI/route hits | **Rename to Oryo / Oryo Dashboard**; update `M` -> `O` emblem |
| **Frontend tests** | `frontend/__tests__/*.test.tsx` asserting updated Oryo UI text & BFF errors | `34` hits (incl. mock project names) | **Update test expectations** where UI text changed; preserve `/api/memora/*` path tests |
| **Package & import identifiers** | `pyproject.toml` (`name = "memora"`), `src/memora/**`, `from memora...`, `memora-mcp`, `frontend/package.json` (`name = "memora-frontend"`) | ~520 hits | **Preserve `memora` import/package compatibility**; update package `description` strings to **Oryo** |
| **MCP tool names & server ID** | `memora_mcp`, `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session` | `17` `memora_mcp` + tool names in `mcp/`, `AGENTS.md`, `CLAUDE.md`, `.mcp.json.example`, `.codex/config.toml.example` | **Preserve strictly for compatibility**; add clarification note in docs |
| **REST API paths & health ID** | `/api/memora/[...path]`, `HealthResponse.service = "memora-api"` | `28` route hits (`frontend/lib/api/endpoints.ts`, `route.ts`, `schemas/common.py`) | **Preserve strictly** so zero existing HTTP consumers break |
| **Database tables, columns & migrations** | `alembic/versions/0001_initial_schema.py`, `0002_evaluation_trial_fields.py`, `docker-compose.yml` (`postgres`, `memora`, `memora_pgdata`, `memora-postgres`) | `13` hits | **Preserve strictly**; no schema rewrite |
| **Environment variables & shared space** | `MEMORA_AUTH_SECRET`, `MEMORA_API_BASE_URL`, `MEMORA_PROJECT_ID`, `MEMORA_ENV`, `MEMORA_CORS_ORIGINS`, `memora_studio1` | `65+` hits across `.env.example`, `settings.py`, docs | **Preserve `MEMORA_*` and `memora_studio1` as canonical compatibility inputs** |
| **FastAPI app metadata** | `src/memora/api/main.py` (`title="Memora API"`, OpenAPI `description`) | `2` hits | **Update `title="Oryo API"` and `description`** |
| **Historical phase reports** | `phase0.md`–`phase4.md`, `PHASE_0_STATUS.md`–`PHASE_4_STATUS.md`, `docs/PHASE_*_STATUS.md` | ~180 hits | **Preserve historical accuracy**; add note that Oryo was previously named Memora |
| **Excluded generated/skill files** | `.agents/skills/frontend-design/SKILL.md` (`memorable`), `frontend/tsconfig.tsbuildinfo`, `prd.md`, `rules.md` | `28+` | **Do not modify** (`prd.md`/`rules.md` are upstream reference specs; `memorable` is English word) |

---

## 3. Verification Guardrails

1. Keep `tests/test_api.py`, `tests/test_workflows.py`, `tests/test_mcp_server.py`, and `tests/test_phase4_security_and_isolation.py` green without relaxing assertions.
2. Re-run `compileall`, `ruff check`, `pytest -v`, `demo/synthetic_pool_app/test_pool_lifecycle.py`, `frontend` `typecheck`/`lint`/`vitest`/`next build`, and a post-rebrand search classifying every remaining `Memora` match.
