# Phase 3 Status — Oryo (formerly Memora)

- **Phase:** Phase 3 (Web Dashboard, Frontend Integration & Product Experience)
- **Status:** **COMPLETE WITH LIMITATIONS (Frontend Build, Tests & HTTP BFF Verified / Pending Live PostgreSQL & Geniffy Credentials)**
- **Target Shared Space:** `memora_studio1`
- **Last Verified:** 2026-12-17
- **Detailed Verification Report:** [docs/PHASE_3_STATUS.md](docs/PHASE_3_STATUS.md)
- **API Contract Audit:** [docs/PHASE_3_API_CONTRACT.md](docs/PHASE_3_API_CONTRACT.md)
- **Implementation Summary:** [phase3.md](phase3.md)

## Checklist

- [x] API contract audit completed and documented ([docs/PHASE_3_API_CONTRACT.md](docs/PHASE_3_API_CONTRACT.md)).
- [x] Minimal justified backend additions implemented & regression-tested (`GET /api/projects/{id}/audit-events`, `PATCH /api/projects/{id}/members/{member_id}`, `GET /api/sessions/{id}/handoff`, dev CORS origins).
- [x] Next.js 16 + React 19 + TypeScript strict + Tailwind CSS 4 + TanStack Query + React Hook Form/Zod dashboard built under `frontend/`.
- [x] HttpOnly `SameSite=Lax` cookie BFF auth (`/api/auth/*`) & CSRF-guarded upstream proxy (`/api/memora/[...path]`) implemented (zero JWTs in `localStorage`, zero `GENIFFY_API_KEY` in browser).
- [x] All required dashboard routes built and compiled: `/login`, `/register`, `/dashboard`, `/projects`, `/projects/new`, `/projects/[projectId]`, `/memory`, `/sessions`, `/sessions/[sessionId]`, `/handoffs`, `/agents`, `/evaluations`, `/team`, `/settings`.
- [x] Frontend checks passed (`npm run typecheck` PASS, `npm run lint` PASS, `npm run test` -> `4` files / `11` tests PASS, `npm run build` PASS).
- [x] Backend regression checks passed (`compileall` PASS, `ruff check` PASS, `pytest -v` -> `64 passed, 1 skipped`, `demo/synthetic_pool_app/test_pool_lifecycle.py` -> `3 passed`).
- [x] Live Next.js (`next start`) <-> FastAPI (`uvicorn`) HTTP integration smoke check passed (`E2E_HTTP_BFF_PROXY_PASS`, on ephemeral SQLite DB).
- [ ] Live PostgreSQL 16 end-to-end verification (`docker compose up -d postgres` + `alembic upgrade head`) — Docker daemon stopped/unavailable locally.
- [ ] Live Geniffy briefing/search/correction verification through Memory Explorer UI (`GENIFFY_API_KEY` unset; fail-closed `503` behavior verified over live HTTP).
- [ ] Automated Chromium/Playwright browser UI suite — `playwright` not installed locally.

## Transparency: Verified vs. Mocked vs. Blocked

| Area | What Is Verified | What Remains Mocked, SQLite, or Blocked |
|---|---|---|
| **Frontend UI & BFF** | `tsc --noEmit`, `eslint .`, `vitest run` (`11 passed`), `next build` (20 routes), live HTTP BFF proxy smoke test against `uvicorn`. | Vitest suite mocks `fetch`; Chromium/Playwright browser automation not run (`playwright` absent). |
| **Backend + DB** | `pytest -v` (`64 passed, 1 skipped`), live HTTP E2E flow covering auth, RBAC (`403`), projects, agents, sessions, attempts, handoffs, audit feed. | SQLite used instead of PostgreSQL 16 (local Docker daemon stopped/unavailable; `psql` absent). |
| **Geniffy Memory Explorer** | Untrusted-memory banner, escaped plain-text rendering (`<script>` assertion), fail-closed `503 configuration_error` propagation via HTTP BFF. | Live `GENIFFY_API_KEY` not configured, so real Geniffy recall/correction through UI was not executed. |
