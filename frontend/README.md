# Oryo Web Dashboard (`frontend/`)

Next.js 16 (App Router) + React 19 + TypeScript + Tailwind CSS 4 + shadcn/ui observability and workspace control plane for Oryo.

## Security & Architecture Highlights

- **HttpOnly Cookie BFF (`app/api/auth/*`, `app/api/memora/[...path]`):** FastAPI Bearer JWT tokens returned from `/api/auth/login` and `/api/auth/register` are stored exclusively inside an `HttpOnly`, `SameSite=Lax` cookie (`memora_session`). Tokens are never stored in `localStorage` or exposed to browser JavaScript.
- **CSRF Guard & Allowlist:** Mutating requests require `X-Memora-CSRF: 1` and same-host `Origin` verification. The proxy path `/api/memora/*` is preserved for API compatibility and forwards requests strictly to FastAPI `/health*` and `/api/*` (excluding `/api/auth/*`).
- **Untrusted Memory Rendering:** Retrieved Geniffy memories are rendered strictly as plain text with an explicit untrusted-memory notice; no HTML injection or command execution is performed.
- **No Geniffy Keys in Browser:** `GENIFFY_API_KEY` stays server-side in Python FastAPI. Neither forms nor `NEXT_PUBLIC_*` environment variables accept or expose Geniffy keys.

## Prerequisites

1. Node.js 20+ (verified on `v24.15.0`) and npm (`11.12.1`).
2. Running Oryo FastAPI backend (`uvicorn memora.api.main:app --reload`) backed by PostgreSQL.

## Environment Variables

Configure in root `.env` or `frontend/.env.local` (never commit `.env*`):

```env
MEMORA_API_BASE_URL=http://127.0.0.1:8000
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## Development & Verification Commands

```bash
cd frontend
npm install
npm run typecheck
npm run lint
npm run test
npm run build
npm run dev
```

Open `http://localhost:3000`. Unauthenticated requests redirect cleanly to `/login`.
