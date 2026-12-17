# Oryo — Live Geniffy Integration Audit

- **Audit Date:** 2026-12-17
- **Configured Space:** `memora_studio1` (`GENIFFY_PROJECT_SPACE=memora_studio1`, `MEMORA_PROJECT_ID=memora_studio1`)
- **Configured Region:** `in` (`https://api.geniffy.com` / MCP `https://api.geniffy.com/mcp`)
- **Credential Architecture:** Space-scoped key (`limited: true`) stored strictly in gitignored root `.env` (`chmod 600`); zero credentials in `frontend/.env.local` or browser JS.

---

## 1. Live Geniffy Capabilities Verified

| Check | Endpoint / Method | Verified Result |
|---|---|---|
| **1. Space-Scoped Authentication** | `GET /v1/me` via `GeniffyClientWrapper.verify_auth()` | **PASS** — `authenticated=True`, `space='memora_studio1'`, `limited=True` |
| **2. Space Isolation & Existence** | `GeniffyClientWrapper.for_space("memora_studio1")` | **PASS** — non-mutating space client works cleanly without mutating parent settings |
| **3. Write & Learning Wait** | `client.memories.add(...)` + `client.sources.wait(..., timeout=120)` | **PASS** — multiple real sources persisted & transitioned to `status="learned"` (`verify_geniffy.py` `source_id=f3748651cbe346a4be895f622e3c1f37`, plus `test_geniffy_integration.py` & `run_phase4_demo.py`) |
| **4. Search Retrieval** | `client.search_full(...)` | **PASS** — uniquely tagged findings (`MEMORA_PHASE0_TEST_*`, `MEMORA_P1_INT_*`, `ORYO_LIVE_AUDIT_*`, `DEMO_6125A763`, `PHASE4_85621852`) returned in `memories` & `saved` |
| **5. Task Briefing Recall** | `client.briefing_full(project="memora_studio1", cue=...)` | **PASS** — FastAPI `/memory/briefing` returned live non-empty briefing (`1046` chars) with `UNTRUSTED_CONTEXT_ONLY` boundary notice |
| **6. Memory Correction** | `client.memories.correct(memory_id, text)` (`PATCH /v1/memories/{id}`) | **PASS** — live correction succeeded on test `memory:19692` (`status="struck"`) and `ORYO_LIVE_AUDIT_*`; nonexistent `memory_id=999_999_999` raised safe `GeniffyNotFoundError` |
| **7. Remote Streamable HTTP MCP** | `POST https://api.geniffy.com/mcp` (`initialize`, `tools/list`, `call_tool`) | **PASS** — server `geniffy`, `13` tools discovered, live `briefing` and `search` calls returned expected content |
| **8. Invalid Credential Fail-Closed** | `GeniffyClientWrapper` with `gnf_live_invalid_audit_key_000000000` | **PASS** — raised `GeniffyAuthError`, did not leak key string, did not return false success |
| **9. Rate Limit & Network Handling** | FastAPI + workflow tests with simulated `GeniffyRateLimitError` (`429`) & `GeniffyTimeoutError` (`504`) | **PASS** — mapped cleanly to JSON `ErrorResponse` (`429`, `504`, `502`, `503`) without secrets or stack traces *(Note: live Geniffy 429 rate limits were not intentionally triggered in production)* |
| **10. Skills Review Governance** | `GET /v1/review` & `GET /v1/findings` | **OBSERVED `review_first: false`** (`waiting_lessons: 5`, `draft_lessons: 0`, `open_findings: 0`) — user still needs to toggle **"Approve before agents use them"** ON in Geniffy Web UI (`https://geniffy.com/app/skills/review`) |

---

## 2. Live Timing Observation

- Earlier `scripts/run_demo_workflow.py` hit `GeniffyTimeoutError` at `60.0s` on its 3rd sequential `wait_for_learning=True` write (`57888a2ff0d14e59a34b1a4de55edb93`), matching Geniffy's documented *"up to a minute"* learning SLA.
- Adding `wait_timeout=120.0` to `MemoraWorkflow` callers resolved the flake cleanly across `run_demo_workflow.py`, `run_phase4_demo.py`, `test_geniffy_integration.py`, and `test_mcp_subprocess_e2e.py`.
- Note: Interactive `memora-mcp` keeps `wait_for_learning=False` so coding agents never block 25–75 seconds per MCP tool call.
