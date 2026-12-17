# Memora — 3-Minute Buildathon Demo Video Script

> **Recording Status:** Script prepared; **video has not been recorded yet**.
> **Privacy Rule:** Never display `.env`, raw `GENIFFY_API_KEY`, `MEMORA_AUTH_SECRET`, or personal emails/tokens on screen. Use synthetic demo data (`demo/synthetic_pool_app/`, `demo@memora.local`) only.

---

## Timed Shot List (Max 3:00)

| Time | Section | On-Screen Visuals & Commands | Spoken Narration (Summary) |
|---|---|---|---|
| **0:00–0:25** | **Problem & Intro** | Title slide / split terminal showing Codex + Claude Code + Memora repo root | "Coding agents start every session blank. When Agent A hits a dead end and switches tools to Agent B, teams waste tokens repeating the same failed fix. Memora fixes that using Geniffy as shared project memory." |
| **0:25–0:55** | **Architecture & MCP** | Briefly show `README.md` Mermaid diagram + `.mcp.json.example` & `memora-mcp` tool list | "Memora gives Codex and Claude Code five structured MCP tools backed by one shared Geniffy space (`memora_studio1`), paired with a FastAPI + PostgreSQL metadata backend and Next.js dashboard." |
| **0:55–1:30** | **Agent A: Discover & Save** | Terminal 1 running Agent A (or `scripts/run_phase4_demo.py`) against `demo/synthetic_pool_app/` | "In Agent A, we hit `PoolExhaustedError` across restarts. Agent A sees that bumping `max_connections=5` still fails, verifies `close_pool_on_shutdown=True` passes pytest, records both the failed attempt and verified fix into Geniffy, and ends with a `DONE / NEXT / BROKEN` handoff." |
| **1:30–2:10** | **Fresh Agent B: Retrieve & Adapt** | Close Terminal 1 cleanly. Open fresh Terminal 2 with Agent B calling `memora_start_session` + `memora_search_history` | "Now Agent A is completely closed. A fresh Agent B starts with zero shared chat history, retrieves Agent A's dead-end warning from Geniffy via MCP, explicitly skips bumping pool size, verifies the shutdown close fix cleanly on the first try, and saves its handoff." |
| **2:10–2:40** | **Memora Web Dashboard** | Browser at `http://localhost:3000`: `/dashboard`, `/memory` (search + untrusted notice + correct modal), `/sessions/[id]`, `/handoffs` | "In the Memora dashboard, developers see both sessions, the failed vs. successful attempts, canonical `DONE / NEXT / BROKEN` handoffs, and the Memory Explorer with untrusted-memory protection and audited corrections." |
| **2:40–3:00** | **Evaluations & Close** | Browser at `/projects/[id]/evaluations` + terminal showing passing verification suite | "Observed evaluation trials track `memory: off` vs. `memory: on` side by side without synthetic inflation. Save, return, retrieve, continue — powered by Geniffy." |

---

## Pre-Recording Checklist

1. Close any terminal tabs or files containing `.env` or personal credentials.
2. Confirm `docker compose up -d postgres`, `uvicorn`, and `npm run dev` are healthy (`GET /health/ready` shows `database: ok`, `geniffy_configured: true`).
3. Confirm font size (`15pt+`) in terminal and browser zoom (`110%`) for legible text on 1080p capture.
4. Keep a backup raw screen recording of `.venv/bin/python scripts/run_phase4_demo.py --run` in case live LLM rate limits slow down interactive CLI capture.
