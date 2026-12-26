<div align="center">

<img src="readme-assets/readme-banner.jpg" alt="Buildathon 2026 by Studio1" width="100%" />

<br /><br />

<img src="public/logo-oryo.png" alt="Oryo logo" width="112" />

# Oryo

**Memory that moves with your code.**

Oryo is a project-scoped persistent memory and structured handoff layer that lets independent AI coding agents (**Kiro**, **Antigravity**, **Gemini CLI**, **Claude Code**, **OpenAI Codex**, Cursor, Windsurf, and more) share debugging discoveries, skip previously recorded dead ends, and continue engineering work across editors without re-explaining the codebase.

*Built by **Team Hell Code** ([**Ayush Kumar**](https://github.com/ayushkumar2601) & [**Subhasree Paul**](https://github.com/6289subhasree)) for Studio1 Buildathon 2026 · Problem Statement PS-05*

<p align="center">
  <img src="readme-assets/buildathon-icon.png" alt="Buildathon 2026" height="28" />
  &nbsp;&nbsp;&nbsp;
  <img src="readme-assets/buildathon-logo.png" alt="Buildathon by Studio1" height="30" />
  &nbsp;&nbsp;&nbsp;
  <img src="readme-assets/studio1-logo.svg" alt="Studio1" height="24" />
</p>

[![Buildathon 2026](https://img.shields.io/badge/Buildathon-2026-2f8cff?style=flat-square)](https://www.buildathon.studio1hq.com)
[![Problem Statement PS-05](https://img.shields.io/badge/Problem%20statement-PS--05-f26a1b?style=flat-square)](https://www.buildathon.studio1hq.com/problem-statements)
[![Memory Layer Geniffy](https://img.shields.io/badge/Memory-Geniffy%20SDK%20%E2%89%A50.8-17b26a?style=flat-square)](https://docs.geniffy.com)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-14161c?style=flat-square&labelColor=27272a)](pyproject.toml)
[![MCP stdio + HTTP](https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP%20%C2%B7%208%20tools-14161c?style=flat-square&labelColor=27272a)](src/memora/mcp/server.py)
[![Live Site](https://img.shields.io/badge/Live-oryo.kumarayush.tech-14161c?style=flat-square&labelColor=27272a)](https://oryo.kumarayush.tech)

[Demo](#demo) · [How Geniffy Is Used](#how-geniffy-is-used) · [Workflow Diagrams](#workflow-diagrams) · [Architecture](#architecture) · [Visual Walkthrough](#visual-walkthrough-repository-evidence) · [Quick Start](#installation-and-quick-start) · [MCP Integration](#mcp-integration) · [Verification](#testing-and-reliability) · [Team](#team)

<br />

<img src="public/landingss/l1.png" alt="Oryo live landing page at oryo.kumarayush.tech showcasing the WebGL Sky Tear hero and one-shared-memory positioning across Claude Code, Kiro, Antigravity, and Codex" width="100%" />

</div>

---

## <img src="readme-assets/buildathon-icon.png" alt="Buildathon 2026" width="24" align="absmiddle" /> Demo

| Artifact | Link / Details |
|---|---|
| **Problem statement** | **PS-05 · Shared Memory for Coding Agents** ([all statements](https://www.buildathon.studio1hq.com/problem-statements)) |
| **Live landing & Docs** | [oryo.kumarayush.tech](https://oryo.kumarayush.tech) · [oryo.kumarayush.tech/docs](https://oryo.kumarayush.tech/docs) |
| **Team (`Hell Code`)** | **Ayush Kumar** ([`@ayushkumar2601`](https://github.com/ayushkumar2601)) · **Subhasree Paul** ([`@6289subhasree`](https://github.com/6289subhasree)) |
| **3-Minute Demo Video** | *Pending final video upload — full shot-by-shot script in [`docs/PHASE_4_VIDEO_SCRIPT.md`](docs/PHASE_4_VIDEO_SCRIPT.md)* |
| **Slides (PDF)** | *Pending `docs/slides.pdf` upload* |

<p align="left">
  <img src="readme-assets/studio1-logo.svg" alt="Studio1" height="22" />
</p>

---

## Core Facts

- **Project-scoped persistence:** All coding agents attached to a repository read and write through a single Geniffy memory space (`memora_studio1` by default), enforced server-side via `X-Geniffy-Space` headers and validated against `trusted_project_id`.
- **8-tool MCP runtime (stdio + Streamable HTTP):** `oryo-mcp` (compatibility entrypoint `memora-mcp`) exposes `memora_start_session`, `memora_search_history`, `memora_record_finding`, `memora_correct_memory`, `memora_finish_session`, `memora_forget`, `memora_check_diff`, and `memora_local_brief` with strict Pydantic v2 (`extra="forbid"`) schemas — locally over `stdio` or remotely via `oryo mcp --http` with opt-in **Clerk OAuth 2.1 + RFC 9728** discovery.
- **One-command multi-IDE setup:** `oryo init` verifies Geniffy `/v1/me`, saves keys cleanly at `~/.config/oryo/credentials.env` (`chmod 0600`), and wires **Kiro**, **Antigravity**, **Gemini CLI**, **Claude Code**, and **Codex** without embedding `GENIFFY_API_KEY` inside editor configs.
- **Measurable dead-end reduction:** Across controlled `n=3` vs. `n=3` two-subprocess `stdio` evaluations (`demo/synthetic_pool_app`), repeated dead-end failures fell from **`3/3` (`1.0`/trial, Memory OFF)** to **`0/3` (`0.0`/trial, Memory ON)** with **`18` relevant findings** recalled per run; and in the live `oryo-demo-app` IDE handoff, a fresh **Antigravity** session inherited **Kiro**'s exact root-cause fix and passed all `5` pytest specs on its first edit.

---

## The Problem

Modern developer teams switch constantly between AI coding tools — **Kiro**, **Antigravity**, **Claude Code**, **Gemini CLI**, **Codex**, and **Cursor** — yet every chat starts with blank working memory:

1. **Session amnesia:** When a chat window closes or context compacts, the debugging trail explaining *which hypothesis broke and why* vanishes.
2. **Repeated dead ends:** Git commits capture working code, never failed experiments. The next agent in another IDE pays the same time and token cost rediscovering broken fixes.
3. **Fragmented IDE state:** Instructions written for Claude Code (`CLAUDE.md`) or Kiro (`.kiro/steering/`) do not synchronize dynamic runtime findings across tools.
4. **Missing handoff contract:** Switching engineers or agents mid-incident lacks a canonical, machine-readable record of **what finished (`DONE`)**, **what comes next (`NEXT`)**, and **what remains broken (`BROKEN`)**.

---

## The Solution

Oryo introduces a focused **Workflow, Safety & Telemetry Plane** on top of **Geniffy** (`geniffy>=0.8.0`):

- **Briefing before first edit:** `memora_start_session` runs a Geniffy `briefing()` plus categorized searches across `failed_attempt`, `successful_fix`, `architecture_decision`, and `handoff` records before any file is modified.
- **Evidence-backed findings:** `memora_record_finding` persists structured Markdown with category metadata, affected file paths, confidence, and reproducible verification output (e.g., pytest traces).
- **Secret guardrails & untrusted memory framing:** `assert_no_secrets()` rejects Geniffy keys (`gnf_*`), OpenAI/Anthropic keys (`sk-*`), AWS keys (`AKIA*`), private keys, and credentials before persistence; every retrieved note carries `UNTRUSTED_MEMORY_NOTICE` so agents verify against live source code before executing anything.
- **Canonical handoffs & full observability:** `memora_finish_session` writes an immutable `DONE / NEXT / BROKEN` Markdown handoff, mirrored cleanly to the optional **FastAPI + PostgreSQL 16 + Next.js 16** control plane and live CLI telemetry (`oryo stats`).

> **Naming compatibility notice:** Oryo was originally scaffolded under the working name **Memora**. Legacy technical identifiers (`memora` Python package, `memora_*` MCP tool names, `memora-mcp` binary, `memora_studio1` default space, and `MEMORA_*` env vars) remain supported alongside `oryo`, `oryo-mcp`, and `oryo-setup`.

---

## How Geniffy Is Used

| Step | What happens | Implementation |
|---|---|---|
| **Save** | Stores evidence-backed findings (`failed_attempt`, `successful_fix`, `architecture_decision`, `bug_discovery`, `technical_constraint`, `learning`) via `memories.add()`, and closes each work unit with canonical `DONE / NEXT / BROKEN` handoffs via `remember()`. | [`src/memora/workflows/findings.py`](src/memora/workflows/findings.py), [`src/memora/workflows/handoff.py`](src/memora/workflows/handoff.py), [`src/memora/integrations/geniffy/operations.py`](src/memora/integrations/geniffy/operations.py) |
| **Return** | After Agent A exits and local edits are wiped (`git checkout -- . && git clean -fd`), Agent B starts cleanly in a separate IDE/OS subprocess with zero conversation history. | [`src/memora/mcp/tools.py`](src/memora/mcp/tools.py), [`tests/test_mcp_subprocess_e2e.py`](tests/test_mcp_subprocess_e2e.py) |
| **Retrieve** | Before touching repository files, `memora_start_session` and `memora_search_history` invoke Geniffy `briefing()` and multi-store `search_full()` (`memories`, `saved`, `lessons`, `episodes`, `intentions`), wrapping output with `UNTRUSTED_MEMORY_NOTICE`. | [`src/memora/workflows/session.py`](src/memora/workflows/session.py), [`src/memora/integrations/geniffy/briefing.py`](src/memora/integrations/geniffy/briefing.py) |
| **Continue** | Agent B bypasses documented `failed_attempt` dead ends, applies the verified fix in a single pass, supersedes stale facts via `memora_correct_memory` (`memories.correct()`), and persists the next handoff. | [`src/memora/workflows/session.py`](src/memora/workflows/session.py), [`src/memora/integrations/geniffy/operations.py`](src/memora/integrations/geniffy/operations.py) |

- **Spaces:** One shared team project space (`memora_studio1`), isolated per project via server-side `X-Geniffy-Space` injection (`client.for_space(...)`).
- **Data & Safety:** Consented/synthetic test engineering data only; `assert_no_secrets()` blocks secrets at write time; Next.js BFF proxies API traffic using `HttpOnly` cookies and CSRF headers so `GENIFFY_API_KEY` never reaches the browser.

### Impact

| Metric | Memory OFF (`n=3`) | Memory ON (`n=3`) | Net Change |
|---|---|---|---|
| **Repeated dead-end rate** | `3/3` (`1.0` fail/trial) | **`0/3` (`0.0` fail/trial)** | **`-100%` repeated failures** |
| **Relevant findings recalled** | `0.0` | **`18.0` / trial** (`0` noise) | **Immediate root-cause recall** |
| **Cross-IDE recovery (`oryo-demo-app`)** | Fresh diagnosis required | **Single-pass fix (`5 passed`)** | **Zero re-explanation needed** |

---

## Workflow Diagrams

### 1. Cross-Agent Save → Return → Retrieve → Continue Sequence

```mermaid
%%{init: {'theme': 'neutral'}}%%
sequenceDiagram
    autonumber
    participant A as Agent A (Kiro IDE)
    participant MCP as oryo-mcp (stdio JSON-RPC)
    participant WF as MemoraWorkflow + Secret Guard
    participant G as Geniffy Space (memora_studio1)
    participant B as Fresh Agent B (Antigravity IDE)

    A->>MCP: memora_start_session(task, "kiro", project_id)
    MCP->>WF: enforce trusted_project_id & build cue
    WF->>G: briefing() + search_full()
    G-->>A: Context + UNTRUSTED_MEMORY_NOTICE
    Note over A: Reproduces failing pytest (3 failed, 2 passed)<br/>Records failed_attempt or successful_fix
    A->>MCP: memora_record_finding(category, title, content, evidence)
    WF->>WF: assert_no_secrets()
    WF->>G: memories.add(structured markdown + labels)
    A->>MCP: memora_finish_session(done[], next[], broken[])
    WF->>G: remember(HANDOFF external_id)
    G-->>A: persisted: true

    Note over A,B: Hard Reset — Kiro exits, working tree wiped (git checkout -- .)

    B->>MCP: memora_start_session(task, "antigravity", project_id)
    B->>MCP: memora_search_history(query, session_id)
    MCP->>G: briefing() + search_full()
    G-->>B: Recalls Kiro findings + prior failed_attempt traps
    Note over B: Skips dead ends, edits worker.py once, pytest -> 5 passed
    B->>MCP: memora_finish_session(done[], next[], broken[])
```

### 2. Memory Safety, Secret Guardrail & Handoff Lifecycle

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart LR
    START([Agent Task Trigger]) --> RECALL["memora_start_session / memora_search_history"]
    RECALL --> GENREAD[("Geniffy Space<br/>briefing · search_full")]
    GENREAD --> UNTRUST["Tag output with<br/>UNTRUSTED_MEMORY_NOTICE"]
    UNTRUST --> VERIFY["Verify against live repo files<br/>& skip known failed_attempts"]
    VERIFY --> CODE["Edit code & run pytest"]
    CODE -->|Outcome verified| WRITE["memora_record_finding"]
    WRITE --> GUARD{"assert_no_secrets()"}
    GUARD -->|Secret detected| REJECT["ToolError raised<br/>(write blocked)"]
    GUARD -->|Clean Markdown| GENWRITE[("Geniffy memories.add()<br/>+ Skills Review queue")]
    CODE -->|Fact outdated| CORRECT["memora_correct_memory<br/>(<= 2000 chars)"]
    CORRECT --> GENWRITE
    GENWRITE --> FINISH["memora_finish_session<br/>DONE / NEXT / BROKEN"]
    FINISH --> HANDOFF[("Canonical HANDOFF<br/>persisted: true")]
```

### 3. CLI Multi-IDE Provisioning & Telemetry Pipeline (`oryo`)

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart LR
    INIT["oryo init"] --> AUTH["Verify GENIFFY_API_KEY<br/>via Geniffy GET /v1/me"]
    AUTH --> CREDS["Save ~/.config/oryo/credentials.env<br/>(chmod 0600 · zero keys in IDE JSON)"]
    CREDS --> WIRE["Merge 'oryo' MCP server config"]
    WIRE --> K["~/.kiro/settings/mcp.json"]
    WIRE --> AG["~/.gemini/config/mcp_config.json"]
    WIRE --> GM["~/.gemini/settings.json"]
    WIRE --> CL[".mcp.json (Claude Code)"]
    WIRE --> CX["~/.codex/config.toml (Codex)"]
    INIT --> SCAF["--scaffold: AGENTS.md · CLAUDE.md<br/>.kiro/steering/oryo-protocol.md"]
    AUTH --> DOCTOR["oryo doctor / oryo stats<br/>Braille recall & readiness matrix"]
```

---

## Architecture

Oryo cleanly decouples semantic memory storage (**Geniffy**) from relational control-plane metadata (**PostgreSQL 16**), while keeping the CLI & `stdio` MCP workflow functional with zero web server dependency.

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart TB
    subgraph Clients["Coding Agents & Developer Surfaces"]
        CLI["Oryo CLI<br/>oryo init / doctor / stats / demo"]
        IDE["IDE Agents<br/>Kiro · Antigravity · Gemini CLI · Claude · Codex"]
        WEB["Web Dashboard & Docs<br/>Next.js 16 · React 19 · Tailwind 4"]
    end

    subgraph Runtime["Local MCP & Agent Protocol"]
        SKILL["skills/oryo-shared-memory/SKILL.md"]
        MCPSRV["oryo-mcp (memora.mcp.server)<br/>5 memora_* tools · Credentials Resolver"]
        WF["MemoraWorkflow<br/>SessionState · Findings · Handoffs"]
    end

    subgraph ControlPlane["FastAPI Control Plane (Optional Web Backend)"]
        BFF["Next.js BFF Proxy<br/>HttpOnly Cookie · CSRF · Path Allowlist"]
        API["FastAPI App (10 Routers)<br/>Argon2id · HS256 JWT · Project RBAC"]
        MEMSVC["ApplicationMemoryService<br/>.for_space()"]
        PG[("PostgreSQL 16<br/>9 ORM Tables · Alembic 0002")]
    end

    subgraph MemoryProvider["External Persistent Memory"]
        GEN["GeniffyClientWrapper (geniffy>=0.8.0)<br/>X-Geniffy-Space: memora_studio1<br/>briefing · search_full · memories.add · correct · /v1/review"]
    end

    CLI -->|writes 0600 creds & merges configs| IDE
    IDE -->|stdio JSON-RPC| MCPSRV
    IDE -.->|reads protocol| SKILL
    MCPSRV --> WF
    WF --> GEN

    WEB -->|Same-origin + X-Memora-CSRF| BFF
    BFF -->|Authorization: Bearer| API
    API --> PG
    API --> MEMSVC
    MEMSVC --> GEN
```

---

## Core Capabilities

| Capability | Verified Engineering Behavior | Primary Module |
|---|---|---|
| **Shared Project Memory** | Reads briefings & searches across `memories`, `saved`, `lessons`, `episodes`, and `intentions` scoped strictly to `memora_studio1`. | [`src/memora/integrations/geniffy/operations.py`](src/memora/integrations/geniffy/operations.py) |
| **Canonical Handoffs** | Persists deterministic Markdown with `## DONE`, `## NEXT`, and `## BROKEN` arrays tagged `handoff-{session_id}`. | [`src/memora/workflows/handoff.py`](src/memora/workflows/handoff.py) |
| **Dead-End & Fix Tracking** | Enforces strict Pydantic validation, affected file lists, confidence scores, and reproducible test evidence. | [`src/memora/workflows/findings.py`](src/memora/workflows/findings.py) |
| **Memory Corrections & Forget** | Supersedes stale notes with bounded audit explanations (`<= 2000` chars) via `memories.correct()`, and permanently deletes memories/sources via `memora_forget` (`POST /memory/forget`) with required audit reasons. | [`src/memora/integrations/geniffy/operations.py`](src/memora/integrations/geniffy/operations.py) |
| **Proof-Gated Fixes & Zero-LLM Retest** | Anchors `successful_fix` records to non-empty `verification_command` + literal integer `exit_code == 0` (rejects booleans); `oryo retest` replays saved commands locally (`shell=False`, `--dry-run`/`--yes`) with **0 LLM calls**. | [`src/memora/workflows/retest.py`](src/memora/workflows/retest.py) |
| **PR Diff Guardrail & Pre-Commit Hook** | `oryo check` / `memora_check_diff` scans added lines of unified diffs (64 KB cap) against `failed_attempt` & `STALE:` memories (`text\|markdown\|json`); `oryo hook install` enforces `oryo check --staged` before every Git commit. | [`src/memora/workflows/guardrail.py`](src/memora/workflows/guardrail.py), [`src/memora/workflows/hooks.py`](src/memora/workflows/hooks.py) |
| **Ask Oryo, Graph & Scrubbed Export** | Grounded Q&A with `#id` citations & contradiction (`clash`) flags (`oryo ask`, `POST /memory/ask`), interactive Knowledge Graph (`GET /memory/graph`), and secret-redacted `MEMORY.md` / JSON / Prompt export with `<memory>` tag escaping. | [`src/memora/workflows/export.py`](src/memora/workflows/export.py), [`frontend/features/memory/memory-graph-panel.tsx`](frontend/features/memory/memory-graph-panel.tsx) |
| **On-Device Ollama Memory Steward** | Opt-in edge `qwen2.5-coder:7b-instruct` integration: `oryo distill` (local log → structured JSON), `oryo recall --local` / `memora_local_brief` (measured **90.0%** compression), and dashboard **Local Ollama Memory Chat**. | [`src/memora/integrations/ollama.py`](src/memora/integrations/ollama.py), [`frontend/features/memory/local-ollama-chat-panel.tsx`](frontend/features/memory/local-ollama-chat-panel.tsx) |
| **Multi-IDE CLI, Shortcuts & TUI** | `oryo init`, `oryo doctor`, `oryo stats` (full-space telemetry iter + 24-bit ANSI Braille graphs), `oryo demo`, plus one-word shortcuts: `oryo demo-guardrail`, `oryo demo-ollama`, `oryo verify-all`. | [`src/memora/cli/main.py`](src/memora/cli/main.py), [`src/memora/cli/telemetry.py`](src/memora/cli/telemetry.py) |
| **Agent Work Contribution Graphs** | Interactive Agents dashboard chart visualizing per-agent contribution activity across shared sessions and memory records. | [`frontend/features/agents/agent-contributions-chart.tsx`](frontend/features/agents/agent-contributions-chart.tsx) |
| **Portable Agent Skill** | `SKILL.md` package installable via `npx skills add` teaching agents the full start → search → record → handoff loop. | [`skills/oryo-shared-memory/SKILL.md`](skills/oryo-shared-memory/SKILL.md) |
| **Secret & Prompt Isolation** | Blocks leaked keys & DB URIs before Geniffy writes, redacts structured logs, and attaches `UNTRUSTED_MEMORY_NOTICE`. | [`src/memora/utils/logging.py`](src/memora/utils/logging.py), [`src/memora/integrations/geniffy/briefing.py`](src/memora/integrations/geniffy/briefing.py) |
| **Skills Review Governance** | Queries Geniffy `GET /v1/review` & `/v1/findings` to inspect `review_first` approval gating and waiting lesson counts. | [`src/memora/integrations/geniffy/client.py`](src/memora/integrations/geniffy/client.py) |
| **Web Control Plane & RBAC** | FastAPI (`10` routers) + PostgreSQL 16 (`9` ORM tables) tracking owners/members, audit logs, and OFF/ON evaluations. | [`src/memora/services/evaluation.py`](src/memora/services/evaluation.py), [`src/memora/services/project.py`](src/memora/services/project.py) |

---

## Visual Walkthrough (Repository Evidence)

Every image in [`public/`](public) is catalogued below in architectural order — from the public product experience and cross-IDE debugging proof down to the CLI telemetry TUI, web control plane, and Geniffy cloud metrics.

### Level 1 · Public Landing Page, Interactive Terminal & Docs Portal (`public/landingss/*`, `public/landing.png`)

Deployed as a fast static public front door at [`oryo.kumarayush.tech`](https://oryo.kumarayush.tech) featuring the custom WebGL Sky Tear canvas, copy-ready setup commands, `SKILL.md` download, and Mintlify-inspired [`/docs`](https://oryo.kumarayush.tech/docs).

<table>
  <tr>
    <td width="50%">
      <img src="public/landingss/l2.png" alt="Shared Memory for Coding Agents serif headline and scrolling IDE marquee" />
      <br /><sub><strong>1.2 IDE Ecosystem Strip (<code>l2.png</code>):</strong> Infinite-scroll integration strip spanning Claude Code, Kiro, Antigravity, Codex, Cursor, VS Code, Windsurf, Gemini CLI, Zed, JetBrains, and Neovim.</sub>
    </td>
    <td width="50%">
      <img src="public/landingss/l3.png" alt="Oryo workflow tabs and floating Handoffs chart" />
      <br /><sub><strong>1.3 Workflow Showcase (<code>l3.png</code>):</strong> Interactive 4-stage workflow tabs (<code>Install</code>, <code>Recall</code>, <code>Record</code>, <code>Handoff</code>) paired with a live tilt-responsive telemetry card.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/landingss/l4.png" alt="Ayush-Macbook interactive terminal demo and MCP installation guide" />
      <br /><sub><strong>1.4 Terminal Setup &amp; MCP Configurator (<code>l4.png</code>):</strong> Animated macOS terminal showing <code>pip install</code>, <code>oryo init</code>, <code>npx skills add</code>, and <code>oryo doctor</code> with one-click copy controls.</sub>
    </td>
    <td width="50%">
      <img src="public/landingss/l5.png" alt="SKILL.md download card, Read Documentation CTA, and Night Sky Tear footer band" />
      <br /><sub><strong>1.5 SKILL.md CTA &amp; Night Sky Tear (<code>l5.png</code>):</strong> One-click <code>skills.md</code> download and docs portal launch above the daytime-to-starry-night cursor tear band.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/landingss/docs.png" alt="Oryo online documentation portal at oryo.kumarayush.tech/docs" />
      <br /><sub><strong>1.6 Online Docs Portal (<code>docs.png</code>):</strong> Deployed static <code>/docs</code> reference covering Quickstart, MCP Tools, CLI Commands, Trust Boundaries, and dark/light theme toggling.</sub>
    </td>
    <td width="50%">
      <img src="public/landing.png" alt="Initial Sky Tear WebGL landing prototype" />
      <br /><sub><strong>1.7 Early WebGL Prototype (<code>landing.png</code>):</strong> Initial hero layout showing early navigation &amp; Kiro/Antigravity/Gemini avatar strip prior to final production polish.</sub>
    </td>
  </tr>
</table>

---

### Level 2 · Live Cross-Agent Proof: Kiro IDE → Hard Reset → Antigravity IDE (`public/terminal-pytest/*`, `public/ide-prompt-results/*`)

Demonstrated end-to-end on **`oryo-demo-app`** (`worker.py` — Payflow Settlement Worker with a floating-point paise truncation bug in `parse_inr_to_paise` and a check-then-insert TOCTOU concurrency bug in `SettlementWorker.process_webhook`):

- **Stage 2A — Baseline Failure & Save in Kiro IDE:**
<table>
  <tr>
    <td width="50%">
      <img src="public/terminal-pytest/t1.png" alt="Baseline pytest failure output part 1 showing precision truncation failure" />
      <br /><sub><strong>2.1 Baseline Failure (<code>t1.png</code>):</strong> Initial <code>python3 -m pytest -v</code> exposes <code>AssertionError: assert 1999 == 2000</code> in <code>test_exact_decimal_paise_precision</code>.</sub>
    </td>
    <td width="50%">
      <img src="public/terminal-pytest/t2.png" alt="Baseline pytest summary showing 3 failed and 2 passed" />
      <br /><sub><strong>2.2 Concurrency Failures (<code>t2.png</code>):</strong> Concurrent webhook threads and separate worker instances double-credit accounts — <code>3 failed, 2 passed in 0.31s</code>.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/ide-prompt-results/kiro1.png" alt="Kiro IDE connected to oryo MCP with 5 tools and steering protocol active" />
      <br /><sub><strong>2.3 Agent A Connected in Kiro (<code>kiro1.png</code>):</strong> Left MCP sidebar confirms <code>oryo Connected (5 tools)</code>; <code>.kiro/steering/oryo-protocol.md</code> enforces briefing/search before editing <code>worker.py</code>.</sub>
    </td>
    <td width="50%">
      <img src="public/ide-prompt-results/kiro2.png" alt="Kiro IDE finishes worker.py fix with 5 passed and persists session sess-kiro-123181a354" />
      <br /><sub><strong>2.4 Agent A Saves &amp; Closes (<code>kiro2.png</code>):</strong> Kiro fixes both bugs (<code>round()</code> + atomic <code>INSERT OR IGNORE</code> + <code>cursor.rowcount</code>), passes <code>5 passed in 0.26s</code>, and saves session <code>sess-kiro-123181a354</code>.</sub>
    </td>
  </tr>
</table>

- **Stage 2B — Hard Workspace Reset → Return & Retrieve in Fresh Antigravity IDE:**
<table>
  <tr>
    <td width="50%">
      <img src="public/terminal-pytest/t3-a.png" alt="Terminal after git checkout and git clean showing baseline precision failure returned" />
      <br /><sub><strong>2.5 Hard Code Reset (<code>t3-a.png</code>):</strong> Kiro is closed and <code>git checkout -- . &amp;&amp; git clean -fd</code> strips every fix cleanly off disk.</sub>
    </td>
    <td width="50%">
      <img src="public/terminal-pytest/t3-b.png" alt="Pytest after git reset confirming 3 failed, 2 passed in 0.33s" />
      <br /><sub><strong>2.6 Re-verified Broken State (<code>t3-b.png</code>):</strong> Re-running pytest confirms <code>3 failed, 2 passed in 0.33s</code> before launching a completely fresh editor.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/ide-prompt-results/anti2.png" alt="Fresh Antigravity session pulling dead ends and fix guidance from memora_studio1" />
      <br /><sub><strong>2.7 Agent B Recalls Shared Memory (<code>anti2.png</code>):</strong> Fresh Antigravity session calls <code>memora_start_session</code> + <code>memora_search_history</code>, retrieving prior <code>failed_attempt</code> warnings (<code>pool_service.py</code>) and <code>worker.py</code> fix patterns.</sub>
    </td>
    <td width="50%">
      <img src="public/ide-prompt-results/anti3.png" alt="Antigravity completes single-pass fix, passes all 5 pytest tests, and persists handoff" />
      <br /><sub><strong>2.8 Single-Pass Fix &amp; Handoff (<code>anti3.png</code>):</strong> Agent B edits <code>worker.py</code> in one pass, passes all <code>5 passed in 0.28s</code>, and persists <code>sess-antigravity-237e594f35</code> (<code>persisted: true</code>).</sub>
    </td>
  </tr>
</table>

---

### Level 3 · Terminal CLI Telemetry, Braille Graphs & Automated Showcase (`public/oryo-cli/*`)

Zero-dependency 24-bit ANSI / Braille terminal dashboards built in [`src/memora/cli/`](src/memora/cli/graphs.py) for verifying Geniffy auth, credential safety, stdio tool discovery, and IDE wiring right from bash/zsh.

<table>
  <tr>
    <td colspan="2">
      <img src="public/oryo-cli/cli1.png" alt="Oryo CLI stats displaying Braille memory recall curve, telemetry gauges, category bar chart, and 5-agent readiness matrix" />
      <br /><sub><strong>3.1 Live Telemetry &amp; Readiness Matrix (<code>cli1.png</code>):</strong> Output of <code>.venv/bin/oryo stats</code> plotting Memory-ON Recall (<code>100%</code>) vs. Repeated Fails (<code>0%</code>), Geniffy Auth latency, category bar counts (<code>Tools: 5</code>, <code>Agents: 3</code>, <code>WaitQ: 12</code>), and live config hygiene check.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/oryo-cli/cli2.png" alt="oryo demo steps 1 to 3 showing version, doctor diagnostics, and sandboxed 0600 credential init" />
      <br /><sub><strong>3.2 Interactive Demo Steps 1–3 (<code>cli2.png</code>):</strong> <code>oryo demo</code> inspecting binaries (<code>oryo version</code>), auditing live configs (<code>oryo doctor</code>), and sandboxing <code>chmod 0600</code> credentials &amp; IDE wiring via <code>oryo init</code>.</sub>
    </td>
    <td width="50%">
      <img src="public/oryo-cli/cli3.png" alt="oryo demo steps 4 to 5 showing stdio JSON-RPC tool discovery and live telemetry output" />
      <br /><sub><strong>3.3 Interactive Demo Steps 4–5 (<code>cli3.png</code>):</strong> Spawning <code>oryo mcp</code> over real stdio JSON-RPC (<code>5 tools exposed</code>), cleaning up the sandbox, and rendering live <code>oryo stats</code> telemetry.</sub>
    </td>
  </tr>
</table>

---

### Level 4 · Full-Stack Control Plane Web Application (`public/web-app/*`)

Backed by FastAPI + PostgreSQL 16 + Next.js 16 BFF proxy (`HttpOnly` JWT cookies + CSRF protection) for project governance, memory auditability, session timelines, and paired evaluations.

#### 4.1 Authentication Artwork, Project Creation & Project Directory

<table>
  <tr>
    <td width="34%">
      <img src="public/web-app/halftone-lap-signup.jpeg" alt="Classical scholar with laptop halftone background artwork used on Oryo login and registration screens" />
      <br /><sub><strong>Auth Visual Backdrop (<code>halftone-lap-signup.jpeg</code>):</strong> Halftone engraving art backing the Next.js <code>/login</code> and <code>/register</code> screens (also stored at <code>public/halftone-lap-signup.jpeg</code>).</sub>
    </td>
    <td width="33%">
      <img src="public/web-app/create-proj.png" alt="Oryo Create Project form binding a repository to a dedicated Geniffy space" />
      <br /><sub><strong>Project Provisioning (<code>create-proj.png</code>):</strong> Binding a repository slug, stack, and default branch 1:1 to a dedicated Geniffy memory space.</sub>
    </td>
    <td width="33%">
      <img src="public/web-app/proj.png" alt="Oryo Projects table listing Payflow Settlement Worker bound to memora_studio1" />
      <br /><sub><strong>Project Registry (<code>proj.png</code>):</strong> Active projects index displaying <code>Payflow Settlement Worker</code> linked to space <code>memora_studio1</code>.</sub>
    </td>
  </tr>
</table>

#### 4.2 Workspace Overview & PostgreSQL Audit Stream

<table>
  <tr>
    <td width="50%">
      <img src="public/web-app/dash1.png" alt="Oryo Workspace Overview showing project, agent, session, handoff, and evaluation counters" />
      <br /><sub><strong>Overview Telemetry (<code>dash1.png</code>):</strong> Live counters (<code>1</code> project, <code>5</code> agents, <code>2</code> sessions, <code>2</code> canonical handoffs, <code>1</code> evaluation run) alongside backend &amp; Geniffy health indicators.</sub>
    </td>
    <td width="50%">
      <img src="public/web-app/dash2.png" alt="Sanitized PostgreSQL audit activity table logging evaluations, handoffs, sessions, attempts, and agent events" />
      <br /><sub><strong>Audit Log Stream (<code>dash2.png</code>):</strong> Sanitized PostgreSQL audit log capturing <code>evaluation.recorded</code>, <code>handoff.created</code>, <code>session.created</code>, <code>attempt.recorded</code>, and <code>agent.registered</code> events.</sub>
    </td>
  </tr>
</table>

#### 4.3 Shared Memory Explorer & Live Geniffy Memories

<table>
  <tr>
    <td width="50%">
      <img src="public/web-app/memory1.png" alt="Shared Memory Explorer UI showing Untrusted Historical Memory notice, Briefing query box, and Context categories" />
      <br /><sub><strong>Memory Explorer Controls (<code>memory1.png</code>):</strong> Server-proxied <code>/memory/briefing</code> and <code>/memory/context</code> querying with explicit <code>UNTRUSTED_CONTEXT_ONLY</code> boundary notice and category pills (<code>25</code> memories).</sub>
    </td>
    <td width="50%">
      <img src="public/web-app/memory2.png" alt="Learned Memories feed listing Antigravity fix facts #31569 through #31573 with Correct buttons" />
      <br /><sub><strong>Learned Geniffy Facts (<code>memory2.png</code>):</strong> Real learned memories (<code>#31569</code>–<code>#31573</code>) extracted from <code>sess-antigravity-237e594f35</code> (`worker.py` fix details) with inline <code>Correct</code> supersede buttons.</sub>
    </td>
  </tr>
</table>

#### 4.4 Sessions, Canonical Handoffs & Agent Registry

<table>
  <tr>
    <td width="33%">
      <img src="public/web-app/sessions.png" alt="Coding Sessions table showing Agent A and Agent B completed runs with briefing retrieved" />
      <br /><sub><strong>Session Timeline (<code>sessions.png</code>):</strong> Paired <code>PHASE4_F15B0F12</code> coding sessions showing <code>completed</code> status, <code>briefing: retrieved</code>, and <code>mode: on</code>.</sub>
    </td>
    <td width="34%">
      <img src="public/web-app/handoffs.png" alt="Canonical DONE, NEXT, and BROKEN handoff cards persisted across sessions" />
      <br /><sub><strong>Handoff Board (<code>handoffs.png</code>):</strong> Structured <code>DONE / NEXT / BROKEN</code> cards linked by deterministic handoff &amp; session IDs.</sub>
    </td>
    <td width="33%">
      <img src="public/web-app/agents.png" alt="Coding Agents registry showing Claude Code, Codex, Gemini CLI, Antigravity, and Kiro IDE" />
      <br /><sub><strong>Registered Agents (<code>agents.png</code>):</strong> Per-project inventory tracking Claude Code, Codex, Gemini CLI, Antigravity, and Kiro IDE connection states.</sub>
    </td>
  </tr>
</table>

#### 4.5 Paired Evaluations, Team RBAC & Security Guarantees

<table>
  <tr>
    <td width="33%">
      <img src="public/web-app/evaluations.png" alt="Evaluations page comparing Memory OFF vs ON runs without fabricated baseline rows" />
      <br /><sub><strong>Honest Evaluations (<code>evaluations.png</code>):</strong> Recorded trials view strictly comparing real observed <code>off</code> vs. <code>on</code> runs without synthesizing missing baseline data.</sub>
    </td>
    <td width="34%">
      <img src="public/web-app/team.png" alt="Project Team RBAC view with external Geniffy space-scoped key setup instructions" />
      <br /><sub><strong>Team RBAC (<code>team.png</code>):</strong> Owner/member role management plus teammate Geniffy space-scoped key status (never generating or storing plaintext keys).</sub>
    </td>
    <td width="33%">
      <img src="public/web-app/settings.png" alt="Project Settings locking immutable Geniffy space memora_studio1 and summarizing security architecture" />
      <br /><sub><strong>Project Settings (<code>settings.png</code>):</strong> Metadata management with immutable bound space (`memora_studio1`) and server-side credential guarantees.</sub>
    </td>
  </tr>
</table>

---

### Level 5 · Geniffy Cloud Memory Provider (`public/genify/*`)

Direct verification inside the hosted Geniffy console (`geniffy.com/app`) showing live API traffic and distilled coding skills, rules, and dead ends scoped to `memora_studio1`:

<table>
  <tr>
    <td width="50%">
      <img src="public/genify/g1.png" alt="Geniffy dashboard showing 311 calls, 456 memories, 143ms response time, POST /v1/memories and GET /v1/sources" />
      <br /><sub><strong>5.1 Write &amp; Learning Telemetry (<code>g1.png</code>):</strong> <code>311</code> API calls, <code>456</code> memories, <code>143 ms</code> median response time, and live <code>POST /v1/memories</code> + <code>GET /v1/sources/{source_id}</code> calls scoped to <code>memora_studio1</code>.</sub>
    </td>
    <td width="50%">
      <img src="public/genify/g2.png" alt="Geniffy dashboard showing 358 calls, 492 memories, 125ms response time, GET /v1/findings and /v1/review" />
      <br /><sub><strong>5.2 Retrieval &amp; Review Telemetry (<code>g2.png</code>):</strong> Increased to <code>358</code> calls and <code>492</code> memories at <code>125 ms</code> median latency alongside live <code>GET /v1/findings</code>, <code>/v1/review</code>, and <code>/v1/me</code> calls.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="public/genify/genify-skills.png" alt="Geniffy Skills tab showing 3 learned coding skills extracted from memora_studio1" />
      <br /><sub><strong>5.3 Distilled Coding Skills (<code>genify-skills.png</code>):</strong> <code>3</code> reusable skills synthesized from verified fixes across Testing and Database topics in <code>memora_studio1</code>.</sub>
    </td>
    <td width="50%">
      <img src="public/genify/genify-rules.png" alt="Geniffy Rules tab showing 7 learned rules and lessons including worker.py atomic INSERT OR IGNORE" />
      <br /><sub><strong>5.4 Learned Rules &amp; Lessons (<code>genify-rules.png</code>):</strong> <code>7</code> actionable rules/lessons including Oryo’s Kiro/Antigravity fix (<code>Claim events atomically with INSERT OR IGNORE and check rowcount</code>).</sub>
    </td>
  </tr>
  <tr>
    <td colspan="2">
      <img src="public/genify/genify-triednfailed.png" alt="Geniffy Tried and failed tab showing 2 dead ends recorded in memora_studio1" />
      <br /><sub><strong>5.5 Tried &amp; Failed Catalog (<code>genify-triednfailed.png</code>):</strong> <code>2</code> documented dead ends (raising pool size / shortening idle timeout) with <em>Applies when</em> and <em>Why it did not work</em> explanations.</sub>
    </td>
  </tr>
</table>

---

## Installation and Quick Start

### Option A — CLI + Agent Skill (Fastest Path for Any Repo)

Requires **Python 3.12+** and **Node.js 20+** (for `npx skills`).

```bash
# 1. Install Oryo CLI and stdio MCP server directly from GitHub
pip install git+https://github.com/ayushkumar2601/Oryo.git

# 2. Authenticate with your space-scoped GENIFFY_API_KEY and wire local IDEs
#    Keys are stored cleanly at ~/.config/oryo/credentials.env (chmod 0600)
oryo init --agents all --scope both --scaffold

# 3. Install the agent memory protocol skill across editors
npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y

# 4. Verify live Geniffy auth, credential permissions, and MCP wiring
oryo doctor

# 5. View live Braille telemetry graphs or run the interactive 5-step CLI demo
oryo stats
oryo demo
```

Or run setup without a global install via `uvx`:

```bash
uvx --from git+https://github.com/ayushkumar2601/Oryo.git oryo-setup
```

#### CLI Subcommand Summary (`src/memora/cli/main.py`)

| Command | Purpose | Key Options |
|---|---|---|
| `oryo init` / `oryo setup` | Verifies Geniffy key, saves `0600` credentials, merges MCP configs | `--space`, `--project-id`, `--scope {global,workspace,both}`, `--agents {kiro,antigravity,gemini,claude,codex,all}`, `--scaffold`, `--api-key-stdin`, `-y` |
| `oryo doctor` | Validates Python runtime, Geniffy `/v1/me`, credentials mode, and IDE MCP files | `--home`, `--workspace` |
| `oryo stats` / `oryo graphs` | Renders live Braille recall curve, telemetry gauges, category counts, and matrix | `--home`, `--workspace` |
| `oryo demo` | Runs 5-step sandboxed end-to-end showcase (`version`, `doctor`, `init`, `mcp`, `stats`) | `--fast` |
| `oryo mcp` | Starts the stdio MCP JSON-RPC server (`oryo-mcp` / `memora-mcp`) | Reads env / `.env` / `~/.config/oryo/credentials.env` |

### Option B — Full Local Stack (FastAPI + PostgreSQL 16 + Next.js 16 Dashboard)

```bash
git clone https://github.com/ayushkumar2601/Oryo.git
cd oryo

python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Set `GENIFFY_API_KEY` (from [geniffy.com/app/keys](https://geniffy.com/app/keys)) and a 32+ character `MEMORA_AUTH_SECRET` in `.env`. Never commit `.env`.

| Variable | Purpose | Default / Example |
|---|---|---|
| `GENIFFY_API_KEY` | Space-scoped Geniffy API key (server/CLI only; never browser) | *(set locally)* |
| `GENIFFY_PROJECT_SPACE` | Shared Geniffy memory space for MCP & CLI | `memora_studio1` |
| `MEMORA_PROJECT_ID` | Trusted project ID enforced by `MemoraWorkflow` | `memora_studio1` |
| `ORYO_CREDENTIALS_FILE` | Optional override path for CLI credentials | `~/.config/oryo/credentials.env` |
| `DATABASE_URL` | PostgreSQL 16 SQLAlchemy URL | `postgresql+psycopg://memora:memora@localhost:5432/memora` |
| `MEMORA_AUTH_SECRET` | HS256 JWT signing secret (`>= 32` chars in prod/staging) | *(generate random secret)* |
| `MEMORA_CORS_ORIGINS` | Allowed dashboard origins | `'["http://localhost:3000","http://127.0.0.1:3000"]'` |
| `MEMORA_API_BASE_URL` | Server-side FastAPI URL used by Next.js BFF handlers | `http://127.0.0.1:8000` |
| `NEXT_PUBLIC_API_BASE_URL` | Non-secret public API reference URL | `http://localhost:8000` |

Validate environment and launch services in separate terminals:

```bash
.venv/bin/python scripts/check_environment.py

# Terminal 1: PostgreSQL 16 + Alembic migrations
docker compose up -d postgres
.venv/bin/alembic upgrade head

# Terminal 2: FastAPI backend API (OpenAPI docs at http://127.0.0.1:8000/docs)
.venv/bin/uvicorn memora.api.main:app --reload

# Terminal 3: Next.js 16 dashboard & static /docs portal (http://localhost:3000)
cd frontend && npm install && npm run dev
```

---

## MCP Integration

`oryo-mcp` (and compatibility binary `memora-mcp`) exposes **8 workflow tools** using strict Pydantic v2 input schemas (`extra="forbid"`) in [`src/memora/mcp/schemas.py`](src/memora/mcp/schemas.py), over both local **`stdio`** and remote stateless **Streamable HTTP** (`oryo mcp --http --port 8001`):

| Tool Name | Key Arguments | Output / Behavior |
|---|---|---|
| `memora_start_session` | `task`, `agent_name`, `project_id`, `developer_id?` | Returns `session_id`, `briefing_text`, categorized `context`, and `outstanding_handoffs`. |
| `memora_search_history` | `query`, `session_id`, `category?`, `limit?` | Returns matching `findings` and `briefing_text` scoped to `trusted_project_id`. |
| `memora_record_finding` | `session_id`, `category`, `title`, `content`, `evidence`, `files_affected`, `confidence`, `verification_command?`, `exit_code?`, `commit_sha?` | Runs `assert_no_secrets()`, enforces proof-gating (`exit_code === 0`, rejecting booleans) when proof fields are supplied on `successful_fix`, persists Markdown + labels to Geniffy. |
| `memora_correct_memory` | `memory_id`, `corrected_content`, `reason` | Calls Geniffy `memories.correct()` (`<= 2000` chars) and rejects invalid/nonexistent IDs safely. |
| `memora_finish_session` | `session_id`, `done[]`, `next[]`, `broken[]`, `summary?`, `files_changed[]`, `tests_run[]` | Persists canonical handoff Markdown (`persisted: true`) and closes the session. |
| `memora_forget` | `target_type` (`memory`\|`source`), `target_id`, `reason` | Permanently deletes a learned memory fact or ingested source from Geniffy with a required audit reason. |
| `memora_check_diff` | `session_id`, `diff_text` (max 64 KB), `limit?` | Scans added lines of a unified git diff against recorded `failed_attempt` and `STALE:` memories to catch reintroduced dead ends. |
| `memora_local_brief` | `task`, `model?` | Fetches a Geniffy briefing and compresses it locally via Ollama (`qwen2.5-coder:7b-instruct`) into ≤ 5 bullets with `% saved` telemetry. |

### Remote Streamable HTTP MCP & Opt-In Clerk OAuth 2.1

For web/mobile clients (e.g., ChatGPT Connectors / Claude Web) that cannot spawn local `stdio` processes:

```bash
# Unauthenticated local HTTP MCP (for local tunneling tests)
oryo mcp --http --port 8001

# Opt-in Clerk OAuth 2.1 (RS256 JWKS verification + RFC 9728 discovery)
oryo mcp --http --port 8001 \
  --oauth-issuer https://<your-instance>.clerk.accounts.dev \
  --public-url https://<your-public-host>/mcp
```

When `--oauth-issuer` (or `ORYO_OAUTH_ISSUER_URL`) is set, [`src/memora/mcp/oauth.py`](src/memora/mcp/oauth.py) validates Bearer JWTs against `{issuer}/.well-known/jwks.json` and exposes `/.well-known/oauth-protected-resource/mcp`. Local `stdio` and unauthenticated `--http` modes remain 100% unchanged when unset.

### Agent Setup Examples

Running `oryo init --agents all --scope both --scaffold` configures all supported editors automatically without embedding `GENIFFY_API_KEY`. For manual setup:

- **Claude Code (`.mcp.json`)** — see [`.mcp.json.example`](.mcp.json.example):

```json
{
  "mcpServers": {
    "oryo": {
      "type": "stdio",
      "command": "oryo-mcp",
      "args": [],
      "env": {
        "GENIFFY_PROJECT_SPACE": "memora_studio1",
        "MEMORA_PROJECT_ID": "memora_studio1"
      }
    }
  }
}
```

- **OpenAI Codex (`~/.codex/config.toml` or `.codex/config.toml`)** — see [`.codex/config.toml.example`](.codex/config.toml.example):

```toml
[mcp_servers.oryo]
command = "oryo-mcp"
args = []

[mcp_servers.oryo.env]
GENIFFY_PROJECT_SPACE = "memora_studio1"
MEMORA_PROJECT_ID = "memora_studio1"
```

- **Kiro / Antigravity / Gemini CLI:** Written cleanly to `~/.kiro/settings/mcp.json`, `~/.gemini/config/mcp_config.json`, and `~/.gemini/settings.json` by `oryo init`. Credential resolution reads `GENIFFY_API_KEY` env → workspace `.env` (if it defines `GENIFFY_API_KEY`) → `~/.config/oryo/credentials.env`.

---

## Technology Stack

- **Memory Layer:** `geniffy>=0.8.0` (verified on `0.9.0`) Python SDK + Streamable HTTP MCP (`https://api.geniffy.com/mcp`)
- **MCP Server, OAuth & CLI:** Python `3.12+`, `mcp>=2.0.0` (`MCPServer`, `stdio` + stateless Streamable HTTP), opt-in Clerk OAuth 2.1 (RS256 JWKS + RFC 9728), Pydantic v2, zero-dependency 24-bit ANSI/Braille TUI (`src/memora/cli/`)
- **Optional On-Device Edge LLM:** Local Ollama (`http://127.0.0.1:11434`, default `qwen2.5-coder:7b-instruct`) via `httpx` (zero extra pip dependencies)
- **Backend Control Plane:** FastAPI (`>=0.115.0`), SQLAlchemy (`>=2.0.35`), Alembic (`>=1.14.0`), PostgreSQL 16 (`psycopg[binary]`), Argon2id (`pwdlib[argon2]`), HS256 JWT (`pyjwt`), Uvicorn
- **Frontend & Docs Portal:** Next.js 16 (`^16.0.0`), React 19, TypeScript (`strict`), Tailwind CSS 4, TanStack Query (`^5.76.1`), Vitest + React Testing Library

---

## Testing and Reliability

Oryo separates offline unit/API suites from env-gated live Geniffy and multi-subprocess acceptance suites:

| Suite / Check | Command | Observed Result | Scope & Conditions |
|---|---|---|---|
| **Python Lint & Bytecode** | `.venv/bin/ruff check src tests scripts demo` | **PASS** (`All checks passed!`) | Verified after latest CLI edits |
| **Offline Python & CLI Suite** | `.venv/bin/pytest -v` | **`117 passed, 3 skipped`** (`3.51s`) | Covers config, workflows, CLI, API, Postgres (`test_postgres_integration.py`), proof-gate/retest, diff guardrail, forget, export, ask/graph/hook, Ollama steward, and security; 3 live-key tests skipped when `GENIFFY_API_KEY` is not exported |
| **Live Ollama + Geniffy Smoke Test** | `.venv/bin/oryo recall "Review oryo-demo-app" --local` & `oryo distill --json` | **`5,978 → 600 chars` (`90.0% saved`)** | Live `memora_studio1` briefing compressed on-device via `qwen2.5-coder:7b-instruct` with `UNTRUSTED_CONTEXT_ONLY` notice |
| **Live Clerk OAuth 2.1 HTTP MCP** | `curl -i .../mcp` & `/.well-known/oauth-protected-resource/mcp` | **`401` challenge + `200 OK` metadata** | Verified RS256 JWKS discovery & RFC 9728 protected-resource metadata over HTTPS |
| **Synthetic Pool Fixture** | `.venv/bin/pytest demo/synthetic_pool_app/test_pool_lifecycle.py -v` | **`3 passed`** | Deterministic bug, dead-end, and shutdown fix |
| **Live Geniffy + 2-Subprocess MCP E2E** | `set -a && source .env && set +a && .venv/bin/pytest -v` | **`79 passed, 0 skipped`** *(recorded prior to CLI addition; see [`docs/TEST_EXECUTION_RESULTS.md`](docs/TEST_EXECUTION_RESULTS.md))* | Real OS child processes (`antigravity` → `memora_studio1` → fresh `kiro`), real Geniffy SDK/MCP calls, Docker PostgreSQL 16 |
| **Controlled Evaluation Harness** | `.venv/bin/python scripts/run_phase4_demo.py --run ...` + `n=3` OFF/ON script | **`0/3` vs `3/3` repeated dead ends** | Persisted 6 `EvaluationRun` rows to Postgres (`~0.19s` OFF vs `~1.99s` ON due to HTTPS roundtrips) |
| **CLI Demo & Telemetry Graphs** | `./scripts/run_cli_demo.sh --fast` & `.venv/bin/oryo stats` | **PASS** (`exit 0`) | Live `memora_studio1` auth + 8 MCP tools + Braille telemetry |
| **Frontend Checks & Build** | `cd frontend && npm run typecheck && npm run lint && npm run test && npm run build` | **`19 passed (7 files)`**, build **PASS** | Covers BFF path-traversal/CSRF security, Memory Explorer (Ask, Forget, Export, Local Ollama Chat), Replay Widget, `/docs` light/dark & TOC, landing terminal |

### Known Limitations & Honest Disclosure

- **Automated harness vs. live LLMs:** Automated `n=3` vs. `n=3` evaluation runs execute deterministic Python verification scripts rather than stochastic LLM multi-turn chats; interactive **Kiro GUI ↔ Antigravity GUI** screenshots (`public/ide-prompt-results/`) show live IDE execution separately.
- **Codex & Playwright gaps:** `codex` CLI is not installed on the development machine (`codex: MISSING` in `oryo stats`); headless Playwright browser tests were not run (`playwright` not installed).
- **Skills Review governance:** `review_first` is an external Geniffy dashboard toggle (`geniffy.com/app/skills/review`). Live CLI checks report its real boolean state (`review_first=False`, `waiting_lessons=12` in the latest snapshot).
- **No coverage % claimed:** `pytest-cov` / `coverage` is not configured, so no percentage figure is reported.

---

## Project Structure

```text
oryo/
├── alembic/                       # Migrations: 0001_initial_schema, 0002_evaluation_trial_fields
├── config/                        # agents.example.json, project.example.json
├── demo/synthetic_pool_app/       # Synthetic pool shutdown leak fixture, verifier & pytest suite
├── docs/                          # Phase 0–4 reports, Geniffy/MCP guides, audit & security docs
├── frontend/                      # Next.js 16 Dashboard, Sky Tear one-pager (/), static Docs (/docs)
│   ├── app/                       # App Router pages, BFF /api/auth/* & /api/memora/[...path], /docs
│   ├── components/ui/             # Design primitives (Button, Card, Select, StatusBadge, etc.)
│   ├── features/                  # auth, dashboard, landing (+ replay widget), docs, memory (+ graph & Ollama chat), agents (+ contributions chart), sessions, handoffs, evals
│   ├── public/                    # Static assets + downloadable SKILL.md
│   └── __tests__/                 # 7 Vitest test suites (19 tests)
├── public/                        # Complete hierarchical screenshots: landingss, ide-prompt-results, terminal-pytest, oryo-cli, web-app, genify
├── readme-assets/                 # Studio1 Buildathon 2026 official banners, icons & template specs
├── scripts/                       # check_environment.py, verify_geniffy.py, run_demo_workflow.py, run_phase4_demo.py, run_cli_demo.sh
├── skills/oryo-shared-memory/     # Portable Agent Skill (SKILL.md) installable via npx skills
├── src/memora/
│   ├── api/                       # FastAPI factory + 10 routers (auth, projects, memory, sessions, etc.)
│   ├── auth/                      # Argon2id hashing, HS256 JWT, project RBAC dependencies
│   ├── cli/                       # oryo CLI (init, doctor, demo, stats), Braille graphs, MCP config mergers
│   ├── config/                    # Pydantic BaseSettings & secret validators
│   ├── core/                      # Typed exception hierarchy & workflow Pydantic models
│   ├── db/                        # SQLAlchemy 2.x engine, session & 9 ORM models
│   ├── integrations/geniffy/      # Client wrapper, briefings, memory operations, Streamable HTTP MCP client
│   ├── mcp/                       # Stdio MCP server (oryo-mcp / memora-mcp), schemas & 5 tools
│   ├── services/                  # ApplicationMemoryService + PostgreSQL CRUD & audit services
│   ├── utils/                     # Secret-redacting JSON logger & URI masking
│   └── workflows/                 # MemoraWorkflow (context, findings, handoffs, validators)
├── tests/                         # Pytest suite (unit, API, Postgres, security, CLI, live Geniffy & stdio MCP)
├── AGENTS.md / CLAUDE.md          # Workspace agent memory protocol instructions
├── docker-compose.yml             # PostgreSQL 16 service definition
├── pyproject.toml                 # Package metadata, dependencies, CLI entrypoints & Ruff config
└── technicaldocumentation.md      # Living engineering log and architecture reference
```

---

## Documentation and Roadmap

### Shipped

- Core Geniffy integration (`MemoraSettings`, `GeniffyClientWrapper`, `GeniffyMemory`, secret rejection, `UNTRUSTED_MEMORY_NOTICE`)
- Local `stdio` MCP server (`oryo-mcp` / `memora-mcp`) with 5 Pydantic-validated tools
- PostgreSQL 16 + Alembic + FastAPI REST API (10 routers) + Argon2id / JWT RBAC + `ApplicationMemoryService`
- Next.js 16 Control Plane + `HttpOnly` cookie BFF + public one-pager (`oryo.kumarayush.tech`) + static `/docs` portal
- Distributable `oryo` CLI (`init`, `doctor`, `stats`, `demo`) with Braille/bar graphs + `skills/oryo-shared-memory/SKILL.md`

### Planned / Next

- Publish `memora` / `oryo-cli` directly to PyPI so `pip install oryo` replaces `pip install git+...`
- Add Playwright E2E browser coverage for interactive dashboard workflows
- Add live OpenTelemetry / SSE streaming for active agent sessions and PostgreSQL-backed telemetry aggregation inside `oryo stats`

### Key Documentation Links

- **Online Docs Portal:** [`https://oryo.kumarayush.tech/docs`](https://oryo.kumarayush.tech/docs)
- **Living Architecture Log:** [`technicaldocumentation.md`](technicaldocumentation.md)
- **Geniffy & Credential Setup:** [`docs/GENIFFY_SETUP.md`](docs/GENIFFY_SETUP.md) · [`docs/CREDENTIAL_SETUP_GUIDE.md`](docs/CREDENTIAL_SETUP_GUIDE.md)
- **MCP Integration & Onboarding:** [`docs/MCP_INTEGRATION.md`](docs/MCP_INTEGRATION.md) · [`docs/AGENT_ONBOARDING.md`](docs/AGENT_ONBOARDING.md)
- **Audit & Acceptance Reports:** [`docs/ORYO_FINAL_HEALTH_REPORT.md`](docs/ORYO_FINAL_HEALTH_REPORT.md) · [`docs/MULTI_AGENT_ACCEPTANCE_TEST.md`](docs/MULTI_AGENT_ACCEPTANCE_TEST.md) · [`docs/TEST_EXECUTION_RESULTS.md`](docs/TEST_EXECUTION_RESULTS.md)

---

## Contributing and License

- **Contributing:** Run `.venv/bin/ruff check src tests scripts demo`, `.venv/bin/pytest -v`, and `cd frontend && npm run typecheck && npm run lint && npm run test` before opening a pull request. Never commit `.env`, `.env.*`, `.mcp.json`, or `*.key` / `*.pem` files (all excluded via [`.gitignore`](.gitignore)).
- **License:** No root `LICENSE` file is currently present in the repository; the distributable agent skill in [`skills/oryo-shared-memory/SKILL.md`](skills/oryo-shared-memory/SKILL.md) declares `MIT`.

---

## Team

**Team Name:** `Hell Code`

| Name | Role | GitHub |
|---|---|---|
| **Ayush Kumar** | Creator · Architecture, MCP Server, CLI Telemetry & Control Plane | [@ayushkumar2601](https://github.com/ayushkumar2601) |
| **Subhasree Paul** | Tester, Bug Raiser & Documentation | [@6289subhasree](https://github.com/6289subhasree) |

## <img src="readme-assets/buildathon-icon.png" alt="Buildathon 2026" width="24" align="absmiddle" /> Submission Checklist

- [x] Demo flow shows **save**, **return**, **retrieve**, and **continue** across separate IDEs/subprocesses (`Kiro` ↔ `Antigravity` and 2-subprocess `stdio` MCP E2E)
- [x] Geniffy saves and retrieves information in the core workflow (`briefing()`, `search_full()`, `memories.add()`, `correct()`, canonical `DONE / NEXT / BROKEN` handoffs)
- [x] Path 2 shared project space (`memora_studio1`) configured via space-scoped `GENIFFY_API_KEY`; `.env.example` included and `.env` excluded in `.gitignore`
- [x] `README.md` documents where and how Geniffy is used with direct file links and complete hierarchical proof screenshots
- [x] Turn on **"Approve before agents use them"** in Geniffy Skills Review ([`geniffy.com/app/skills/review`](https://geniffy.com/app/skills/review)) *(live check currently reports `review_first: false`, `waiting_lessons: 12`)*
- [ ] Add final 3-minute demo video link & `docs/slides.pdf`, and submit the [developer feedback form](https://forms.gle/mLqomeCAViCzQPEN7)

---

<p align="center">
  <img src="public/logo-oryo.png" alt="Oryo" height="28" />
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <img src="readme-assets/buildathon-icon.png" alt="Buildathon 2026" height="26" />
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <img src="readme-assets/buildathon-logo.png" alt="Buildathon by Studio1" height="26" />
  &nbsp;&nbsp;·&nbsp;&nbsp;
  <img src="readme-assets/studio1-logo.svg" alt="Studio1" height="22" />
</p>

<p align="center">
  Made by <strong>Team Hell Code</strong> (<a href="https://github.com/ayushkumar2601">Ayush Kumar</a> &amp; <a href="https://github.com/6289subhasree">Subhasree Paul</a>) at <a href="https://www.buildathon.studio1hq.com">Buildathon 2026</a> by Studio1 · Memory by <a href="https://geniffy.com">Geniffy</a>
</p>
