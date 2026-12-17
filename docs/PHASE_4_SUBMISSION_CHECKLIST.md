# Oryo — Studio1 Buildathon 2026 Submission Checklist

> **Honesty Rule:** Every placeholder marked `[USER TO FILL]` requires actual user input or live execution before submission. Never fabricate video links, deployments, or form submission confirmations.

---

## 1. Submission Metadata

- **Project Name:** Oryo *(previously developed under the name Memora; legacy `memora_*` compatibility identifiers preserved)*
- **Problem Statement:** PS-05 — Shared Memory for Coding Agents (Path 2: Shared Memory Across Coding Agents)
- **GitHub Repository URL:** `https://github.com/ayushkumar2601/Oryo.git`
- **Primary Memory Provider:** Geniffy (`geniffy>=0.8.0`, space `memora_studio1`)
- **Developer Feedback Form URL (verified in [`rules.md`](../rules.md#L279)):** `https://forms.gle/mLqomeCAViCzQPEN7`
- **Team Details:** `[USER TO FILL: Team / Developer Name(s), Email, Discord Handle]`
- **Demo Video URL (Max 3 min):** `[USER TO FILL: Record using docs/PHASE_4_VIDEO_SCRIPT.md]`
- **Deployment URL (Optional):** `[USER TO FILL / Local demonstration if not deployed]`

---

## 2. Official Checklist Verification

| Item | Status | Notes |
|---|---|---|
| Demo shows save, return, retrieve, and continue | **READY IN CODE / PENDING LIVE RUN** | Implemented in `MemoraWorkflow`, `memora_mcp`, and `scripts/run_phase4_demo.py`; requires `GENIFFY_API_KEY` |
| Geniffy saves & retrieves information in core flow | **VERIFIED IN UNIT/WORKFLOW; LIVE PENDING KEY** | Mock-tested across `MemoraWorkflow` & `ApplicationMemoryService`; live requires `GENIFFY_API_KEY` |
| Path 2: agents share one project space (`memora_studio1`) | **CONFIGURED / LIVE PENDING KEY** | Space enforced in `MemoraSettings`, `.mcp.json.example`, `.codex/config.toml.example`, and `ApplicationMemoryService` |
| `GENIFFY_API_KEY` server/terminal only & `.env` ignored | **PASS** | Verified in `.gitignore`, Next.js BFF security tests, and Phase 4 bundle scan |
| Synthetic/consented data only | **PASS** | Uses synthetic `demo/synthetic_pool_app/` fixture |
| README explains where/how Geniffy is used with file links | **PASS** | Documented in root [`README.md`](../README.md) |
| Bonus: Skills Review turned on for team space | **MANUAL VERIFICATION REQUIRED** | Toggle `Approve everything first` at `https://geniffy.com/app/skills/review` |
| 3-minute demo video recorded | **NOT DONE** | Script ready in [`docs/PHASE_4_VIDEO_SCRIPT.md`](PHASE_4_VIDEO_SCRIPT.md) |
| Developer feedback form submitted | **NOT SUBMITTED** | User to submit at `https://forms.gle/mLqomeCAViCzQPEN7` after recording |

---

## 3. Ready-to-Review Project Description (Copyable Summary)

> **Oryo (PS-05: Shared Memory for Coding Agents)** gives AI coding tools (`Codex`, `Claude Code`, `Cursor`) one shared **Geniffy** project space (`memora_studio1`) so findings, failed debugging approaches, architectural decisions, and canonical `DONE / NEXT / BROKEN` handoffs persist across tools and sessions. It pairs a compatibility stdio MCP server (`memora-mcp`, exposing `memora_*` tools), a FastAPI + PostgreSQL metadata and RBAC API (`Oryo API`), and a Next.js 16 observability dashboard (Memory Explorer with untrusted-memory notice and audited corrections, Session/Attempt logs, Handoffs, Agent registry, and Memory-OFF vs. Memory-ON Evaluations).
