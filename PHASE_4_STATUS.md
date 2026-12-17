# Phase 4 Status — Oryo (formerly Memora)

- **Phase:** Phase 4 (Demo Hardening, End-to-End Validation & Buildathon Submission)
- **Status:** **`BLOCKED`** *(Offline code, security/isolation, frontend, and BFF HTTP smoke tests pass; live PostgreSQL, live Geniffy `GENIFFY_API_KEY`, live Agent A -> Agent B execution, evaluation trials, video, and feedback form require user action)*
- **Target Shared Space:** `memora_studio1`
- **Last Verified:** 2026-12-17
- **Detailed Verification Report:** [docs/PHASE_4_STATUS.md](docs/PHASE_4_STATUS.md)
- **Audit / Security / Evaluation:** [docs/PHASE_4_AUDIT.md](docs/PHASE_4_AUDIT.md) · [docs/PHASE_4_SECURITY_AUDIT.md](docs/PHASE_4_SECURITY_AUDIT.md) · [docs/PHASE_4_EVALUATION.md](docs/PHASE_4_EVALUATION.md)
- **Demo & Submission Package:** [docs/PHASE_4_DEMO_GUIDE.md](docs/PHASE_4_DEMO_GUIDE.md) · [docs/PHASE_4_VIDEO_SCRIPT.md](docs/PHASE_4_VIDEO_SCRIPT.md) · [docs/PHASE_4_SUBMISSION_CHECKLIST.md](docs/PHASE_4_SUBMISSION_CHECKLIST.md) · [phase4.md](phase4.md)

## Checklist

- [x] Repository & environment audit documented ([docs/PHASE_4_AUDIT.md](docs/PHASE_4_AUDIT.md)).
- [x] Synthetic bug fixture hardened with deterministic runner & documentation ([demo/synthetic_pool_app/](demo/synthetic_pool_app/README.md)).
- [x] Evaluation trial schema enriched with `session_id`, `outcome`, `memory_retrieved` (`alembic/versions/0002_evaluation_trial_fields.py`), service validation, and UI columns.
- [x] Phase 4 fail-closed orchestration & preflight script built ([scripts/run_phase4_demo.py](scripts/run_phase4_demo.py)).
- [x] Security & project isolation suite added & verified (`tests/test_phase4_security_and_isolation.py`, `BUNDLE_SECRET_SCAN_CLEAN`, [docs/PHASE_4_SECURITY_AUDIT.md](docs/PHASE_4_SECURITY_AUDIT.md)).
- [x] Backend (`68 passed, 1 skipped` + `3` demo tests), Frontend (`11` Vitest tests, `tsc`, `eslint`, `next build`), and HTTP BFF <-> FastAPI E2E smoke test (`PHASE4_HTTP_E2E_SMOKE_PASS`) pass.
- [x] README (Mermaid architecture + Phase 4 docs), demo guide, 3-minute video script, and submission checklist prepared.
- [ ] Live Docker PostgreSQL 16 container started and migrated (`docker compose up -d postgres && .venv/bin/alembic upgrade head`).
- [ ] Live `GENIFFY_API_KEY` configured in `.env` and Skills Review enabled in Geniffy dashboard.
- [ ] Live Agent A -> Agent B cross-agent workflow executed (`scripts/run_phase4_demo.py --run` + CLI sessions).
- [ ] Real Memory-OFF vs. Memory-ON comparison trials recorded ([docs/PHASE_4_EVALUATION.md](docs/PHASE_4_EVALUATION.md)).
- [ ] 3-minute demo video recorded and developer feedback form submitted (`https://forms.gle/mLqomeCAViCzQPEN7`).
