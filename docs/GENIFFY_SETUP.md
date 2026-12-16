# Geniffy Setup Guide — Memora (`memora_studio1`)

This guide follows Geniffy's official documentation ([docs.geniffy.com](https://docs.geniffy.com), [Skills for a team](https://docs.geniffy.com/recall/teams), [Keys and spaces](https://docs.geniffy.com/keys-and-spaces), [Review](https://docs.geniffy.com/recall/review)).

---

## 1. Create / Access Your Geniffy Account

1. Sign up or sign in at [https://geniffy.com/app?signup=1](https://geniffy.com/app?signup=1).
2. Create an account-level API key at [https://geniffy.com/app/keys](https://geniffy.com/app/keys) (e.g., named `memora-admin-bootstrap`). Keep this key only in a secure admin environment — **do not distribute the account-level key to teammate coding agents**.

## 2. Shared Project Space (`memora_studio1`)

In Geniffy, a **space** is isolated from your personal memory and from every other space. A space is created automatically the first time data is written to it (or when a scoped key is minted for it).

- Space identifier used by Memora: `memora_studio1`
- Valid space names: 1–128 characters (`A-Z`, `a-z`, `0-9`, `.`, `_`, `-`, `@`, `+`), starting with a letter, digit, or `+`.

## 3. Create Teammate / Agent-Scoped Keys

Per [Geniffy Team Memory docs](https://docs.geniffy.com/recall/teams) and [Keys API](https://docs.geniffy.com/api/keys), use your account-level key to mint a **space-scoped key** for each teammate or agent (e.g., one for Codex, one for Claude Code):

```bash
# Run with your account-level key in ADMIN_GENIFFY_API_KEY (never share this key)
curl -sS https://api.geniffy.com/v1/keys \
  -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "space": "memora_studio1",
    "name": "codex-agent",
    "expires_at": "2027-06-30"
  }'
```

Create a second scoped key for Claude Code:

```bash
curl -sS https://api.geniffy.com/v1/keys \
  -H "Authorization: Bearer $ADMIN_GENIFFY_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "space": "memora_studio1",
    "name": "claude-code-agent",
    "expires_at": "2027-06-30"
  }'
```

### Properties of Scoped Keys

- Each key is shown **once** at creation (`gnf_live_...`).
- It reaches **only** `memora_studio1`: calling any other space, listing spaces, or creating/revoking keys is rejected with `out_of_scope`.
- `GET /v1/me` with a scoped key returns `"limited": true`.
- **Expiration & Rotation**: Pass `expires_at` (ISO 8601 date/timestamp, UTC). To rotate, create a replacement key, update `GENIFFY_API_KEY`, and revoke the old key via `DELETE /v1/keys/{key_id}?space=memora_studio1` or **API > End users** in the Geniffy app.

## 4. Configure Environment Variables

Copy `.env.example` to `.env` and populate your scoped key:

```env
GENIFFY_API_KEY=gnf_live_...
GENIFFY_PROJECT_SPACE=memora_studio1
GENIFFY_REGION=in
GENIFFY_MCP_URL=https://api.geniffy.com/mcp
MEMORA_PROJECT_ID=memora_studio1
```

> Note: If your Geniffy account was created in the EU region, set `GENIFFY_REGION=eu` (uses `https://eu.api.geniffy.com`).

## 5. Enable Geniffy Skills Review (Human Approval)

Per [https://docs.geniffy.com/recall/review](https://docs.geniffy.com/recall/review) and [https://geniffy.com/app/skills/review](https://geniffy.com/app/skills/review):

1. Open [https://geniffy.com/app/skills/review](https://geniffy.com/app/skills/review).
2. Select the shared space **`memora_studio1`**.
3. Turn on **"Approve everything first"** (`review_first`).
   - When enabled, everything sessions teach (skills, rules, attempts, lessons) is held as a **draft** and is **never handed out** to any teammate's agent until a human approves it.
   - Cross-session findings (`GET /v1/findings`) always wait for human approval (`approve` / `reject` / `edit`).
   - Note: `review_first` is **per-memory/space** (`Each memory has its own switch, so a team's shared space can have it on`).
4. Agents can read review state (`GET /v1/review`, `GET /v1/findings`), while approvals/edits (`POST /v1/lessons/{id}/review`, `POST /v1/findings/{id}/decide`) are intended for human review in the dashboard or with an owner key.

## 6. Verify Configuration

```bash
source .venv/bin/activate
python scripts/check_environment.py
python scripts/verify_geniffy.py
```
