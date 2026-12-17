# Oryo — External Credential Setup Guide

Step-by-step instructions for generating, configuring, verifying, and rotating every external credential needed for Oryo testing. **Never commit secrets or paste keys into chat.**

---

## 1. Geniffy Credentials (`ADMIN_GENIFFY_API_KEY` & Space-Scoped `GENIFFY_API_KEY`)

- **Provider:** Geniffy ([https://geniffy.com](https://geniffy.com), Docs: [https://docs.geniffy.com](https://docs.geniffy.com))
- **Why needed:** Sole persistent shared-memory engine used by both the `memora_mcp` stdio MCP server and FastAPI `ApplicationMemoryService`.

### Step 1A — Generate Admin Bootstrap Key (`ADMIN_GENIFFY_API_KEY`)
1. Sign up or sign in at [https://geniffy.com/app?signup=1](https://geniffy.com/app?signup=1).
2. Open **API Keys** at [https://geniffy.com/app/keys](https://geniffy.com/app/keys).
3. Create an account-level API key (e.g., `oryo-admin-bootstrap`) and store it only in a temporary admin shell or password manager.
4. **Security rule:** Never place this unrestricted account-level key into `.env`, `.mcp.json`, or teammate terminals (per [Geniffy Team Memory docs](https://docs.geniffy.com/recall/teams), OAuth login and account-level keys can reach personal memory and manage all spaces).

### Step 1B — Mint Space-Scoped Teammate/Agent Keys (`GENIFFY_API_KEY`)
Export your admin key **only** in the current terminal while minting scoped keys for `memora_studio1`:

```bash
read -s ADMIN_GENIFFY_API_KEY   # paste silently without echoing to shell history
export ADMIN_GENIFFY_API_KEY

# Key 1: Codex / Backend local testing
curl -sS https://api.geniffy.com/v1/keys \
  -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "space": "memora_studio1",
    "name": "codex-agent",
    "expires_at": "2027-06-30"
  }'

# Key 2: Claude Code agent
curl -sS https://api.geniffy.com/v1/keys \
  -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "space": "memora_studio1",
    "name": "claude-code-agent",
    "expires_at": "2027-06-30"
  }'

unset ADMIN_GENIFFY_API_KEY
```

*(If your Geniffy account is in the EU region, replace `https://api.geniffy.com` with `https://eu.api.geniffy.com`.)*

- **Required Scope/Permissions:** Scoped strictly to `"space": "memora_studio1"`. Geniffy displays each generated `gnf_live_...` token **once**.
- **Where to place locally:**
  - Put one `memora_studio1`-scoped key in root `.env` as `GENIFFY_API_KEY=gnf_live_...`.
  - Keep `.env` untracked (`.gitignore` already ignores `.env` and `.env.*`).
  - For distinct agent attribution, export the agent's own scoped `GENIFFY_API_KEY` in that agent's terminal session.

### Step 1C — Enable Geniffy Skills Review
1. Open [https://geniffy.com/app/skills/review](https://geniffy.com/app/skills/review).
2. Select space **`memora_studio1`**.
3. Turn on **"Approve everything first"** (`review_first`) so agent-learned lessons wait in draft/pending review before distribution.

### Verification & Rotation
- **Verify:**
  ```bash
  .venv/bin/python scripts/check_environment.py
  .venv/bin/python scripts/verify_geniffy.py
  ```
  Confirm output reports `limited=True` and `space='memora_studio1'`.
- **Rotate / Revoke:** Mint a replacement key with `POST /v1/keys`, update `GENIFFY_API_KEY` in `.env`, then delete the old key via `DELETE /v1/keys/{key_id}?space=memora_studio1` or in the Geniffy dashboard (`https://geniffy.com/app/keys` / **API > End users**).

---

## 2. Local JWT Signing Secret (`MEMORA_AUTH_SECRET`)

- **Provider:** Generated locally (no external account).
- **Used by:** FastAPI backend (`BackendSettings.memora_auth_secret`) to sign HS256 JWT tokens stored inside Next.js's `HttpOnly` `memora_session` cookie.
- **How to generate locally:**
  ```bash
  openssl rand -hex 32
  ```
- **Requirements:**
  - Optional in `development`/`test` (but generates an ephemeral per-process secret if unset, breaking logins on `--reload`).
  - **Mandatory (`>= 32` characters)** when `MEMORA_ENV=staging` or `MEMORA_ENV=production`.
- **Where to place locally:** Root `.env` only (`MEMORA_AUTH_SECRET=...`). Never put it in `frontend/.env.local` or `NEXT_PUBLIC_*`.
- **Verify & Rotate:** Restart FastAPI, register/login on `http://localhost:3000/login`, restart FastAPI again, and confirm your session remains valid. To rotate, replace the value and restart FastAPI (invalidates older JWTs).

---

## 3. PostgreSQL Credentials (`DATABASE_URL`, `POSTGRES_*`)

- **Provider:** Local Docker container (`postgres:16-alpine` in [docker-compose.yml](file:///Users/ayush/Desktop/oryo/docker-compose.yml)) or managed PostgreSQL.
- **Where to place locally:** Root `.env` (`DATABASE_URL=postgresql+psycopg://<user>:<password>@localhost:5432/<db>`). For local dev via Docker Compose, defaults in `docker-compose.yml` are `memora` / `memora` / `memora` (customize `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` in root `.env` if you change them).
- **Verify:**
  ```bash
  docker compose up -d postgres
  docker compose exec postgres pg_isready -U memora -d memora
  .venv/bin/alembic upgrade head
  ```
- **Rotate:** Update `POSTGRES_PASSWORD` (and run `ALTER USER ... WITH PASSWORD ...` inside Postgres), update `DATABASE_URL` in `.env`, and restart FastAPI.

---

## 4. Claude Code CLI Credentials (Level 3 — Agent B)

- **Provider:** Anthropic ([https://claude.ai](https://claude.ai) or [https://platform.claude.com](https://platform.claude.com))
- **CLI Status:** Installed locally (`/Users/ayush/.local/bin/claude`, `2.1.181`).

Choose **one** authentication method:

### Option A — Claude Pro / Max / Ultra / Team Subscription (Recommended if subscribed)
1. Ensure `ANTHROPIC_API_KEY` is **NOT** set in `.env` or shell (`unset ANTHROPIC_API_KEY`). Official Anthropic docs warn that an active `ANTHROPIC_API_KEY` env var overrides your subscription and charges Console PAYG billing!
2. Run `claude` in the project directory; follow the browser OAuth sign-in prompt (or run `/logout` then `/login` if switching).
3. Verify auth status inside Claude Code with `/status` and MCP tools with `/mcp`.

### Option B — Anthropic Console API Key (`ANTHROPIC_API_KEY`)
1. Sign in at [https://platform.claude.com](https://platform.claude.com) -> **API Keys** -> **Create Key** (requires active developer billing/credits).
2. Export locally in your terminal session (`export ANTHROPIC_API_KEY="..."`; **do not** store it in `.env` or `frontend/.env.local`).
3. Revoke/rotate anytime in `platform.claude.com` -> API Keys.

---

## 5. OpenAI Codex CLI Credentials (Level 3 — Agent A)

- **Provider:** OpenAI ([https://chatgpt.com](https://chatgpt.com) or [https://platform.openai.com](https://platform.openai.com))
- **CLI Status:** Currently **not installed** in `PATH`. Install via `npm install -g @openai/codex` (or OpenAI's official Codex CLI instructions) before Level 3 Codex testing.

Choose **one** authentication method:

### Option A — ChatGPT Plus / Pro / Team / Enterprise Subscription
1. Ensure `OPENAI_API_KEY` and `CODEX_API_KEY` are **unset** in your shell if you intend to use your flat-rate ChatGPT subscription.
2. Run `codex` (or `codex login`) and complete the **Sign in with ChatGPT** browser OAuth flow.

### Option B — OpenAI Platform API Key (`OPENAI_API_KEY`)
1. Sign in at [https://platform.openai.com](https://platform.openai.com) -> **API Keys** -> **Create new secret key** (note: consumer ChatGPT Plus subscriptions do **not** include API Platform credits; API billing is separate).
2. Authenticate via shell (`export OPENAI_API_KEY="..."` or `printenv OPENAI_API_KEY | codex login --with-api-key`).
3. **Where to place:** Keep in shell/keychain or `codex` auth store (`.codex/auth.json` is already gitignored). Never commit or place into `frontend/.env.local`.
4. Rotate/revoke anytime under **API Keys** in `platform.openai.com`.
