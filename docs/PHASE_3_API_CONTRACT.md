# Memora — Phase 3 API Contract & Gap Audit

- **Audit Date:** 2026-12-17
- **Backend Entrypoint:** `memora.api.main:app` (`create_app()`)
- **Backend Framework:** FastAPI + SQLAlchemy 2.x + Pydantic v2
- **Auth Mechanism:** HS256 Bearer JWT (`memora.auth.tokens`) via `HTTPBearer` (`get_current_user`); Frontend BFF wraps JWT inside an `HttpOnly`, `SameSite=Lax` session cookie (`memora_session`) so tokens are never persisted in `localStorage`.
- **CORS:** Configured in `BackendSettings.memora_cors_origins` (default `["http://localhost:3000"]`, extended to also allow `http://127.0.0.1:3000` in dev template).
- **Error Envelope:** `ErrorResponse` (`{ "error": string, "code": string, "request_id": string | null }`), propagated with `X-Request-ID` response header from `RequestContextMiddleware`. Validation errors from FastAPI/Pydantic return `422` (`detail`).

---

## 1. Existing Backend Endpoint Contract Map

| Feature | Backend Endpoint | Request / Query Schema | Response Schema | Authentication / RBAC | Audit Status |
|---|---|---|---|---|---|
| **Health** | `GET /health` | — | `HealthResponse` (`status`, `service`) | Public | Verified |
| **Readiness** | `GET /health/ready` | — | `ReadinessResponse` (`status`, `database`, `geniffy_configured`) | Public | Verified (503 when DB unreachable) |
| **Register** | `POST /api/auth/register` | `UserRegisterRequest` (`email`, `display_name`, `password`) | `TokenResponse` (`access_token`, `token_type`, `expires_in_seconds`, `user`) | Public | Verified (201; 409 duplicate email) |
| **Login** | `POST /api/auth/login` | `UserLoginRequest` (`email`, `password`) | `TokenResponse` | Public | Verified (200; 401 bad credentials) |
| **Current User** | `GET /api/auth/me` | — | `UserResponse` (`id`, `email`, `display_name`, `is_active`, `created_at`) | Protected (`Bearer`) | Verified |
| **Create Project** | `POST /api/projects` | `ProjectCreateRequest` (`name`, `slug?`, `description`, `repository_url?`, `default_branch`, `stack`, `geniffy_space_name?`) | `ProjectResponse` | Protected (`Bearer`) | Verified (201; 409 slug/space conflict) |
| **List Projects** | `GET /api/projects` | `limit` (1–100, default 20), `offset` (>=0) | `PaginatedResponse[ProjectResponse]` | Protected (`Bearer`; owner or member) | Verified |
| **Get Project** | `GET /api/projects/{project_id}` | — | `ProjectResponse` | Protected (`require_project_access`) | Verified (403/404 enforced) |
| **Update Project** | `PATCH /api/projects/{project_id}` | `ProjectUpdateRequest` (`name?`, `description?`, `repository_url?`, `default_branch?`, `stack?`) | `ProjectResponse` | Protected (`require_project_owner`) | Verified (owner only; `geniffy_space_name` immutable) |
| **Add Member** | `POST /api/projects/{project_id}/members` | `ProjectMemberCreateRequest` (`teammate_identity`, `role`, `key_setup_status`, `user_id?`) | `ProjectMemberResponse` (includes `key_setup_instructions`, never keys) | Protected (`require_project_owner`) | Verified (201; 409 duplicate member) |
| **List Members** | `GET /api/projects/{project_id}/members` | `limit`, `offset` | `PaginatedResponse[ProjectMemberResponse]` | Protected (`require_project_access`) | Verified |
| **List Agents** | `GET /api/projects/{project_id}/agents` | `limit`, `offset` | `PaginatedResponse[AgentResponse]` | Protected (`require_project_access`) | Verified |
| **Register Agent** | `POST /api/projects/{project_id}/agents` | `AgentCreateRequest` (`provider`, `display_name`, `member_id?`) | `AgentResponse` (`connection_status` defaults to `"registered"`) | Protected (`require_project_access`) | Verified (201) |
| **Update Agent** | `PATCH /api/agents/{agent_id}` | `AgentUpdateRequest` (`display_name?`, `connection_status?`, `last_seen_at?`) | `AgentResponse` | Protected (project membership via `agent.project_id`) | Verified |
| **Create Session** | `POST /api/projects/{project_id}/sessions` | `SessionCreateRequest` (`agent_id?`, `task_title`, `task_description`, `memory_mode`, `briefing_requested`, `briefing_status`) | `SessionResponse` | Protected (`require_project_access`) | Verified (201) |
| **List Sessions** | `GET /api/projects/{project_id}/sessions` | `status?` (`active`/`completed`/`abandoned`/`failed`), `limit`, `offset` | `PaginatedResponse[SessionResponse]` | Protected (`require_project_access`) | Verified |
| **Get Session** | `GET /api/sessions/{session_id}` | — | `SessionResponse` | Protected (`require_session_access`) | Verified |
| **Update Session** | `PATCH /api/sessions/{session_id}` | `SessionUpdateRequest` (`status?`, `briefing_requested?`, `briefing_status?`, `summary?`) | `SessionResponse` | Protected (`require_session_access`) | Verified |
| **Create Attempt** | `POST /api/sessions/{session_id}/attempts` | `AttemptCreateRequest` (`approach`, `reason`, `outcome`, `evidence`) | `AttemptResponse` | Protected (`require_session_access`) | Verified (201) |
| **List Attempts** | `GET /api/sessions/{session_id}/attempts` | `limit`, `offset` | `PaginatedResponse[AttemptResponse]` | Protected (`require_session_access`) | Verified |
| **Create Handoff** | `POST /api/sessions/{session_id}/handoff` | `HandoffCreateRequest` (`done: string[]`, `next: string[]`, `broken: string[]`) | `HandoffResponse` | Protected (`require_session_access`) | Verified (201; canonical 1 per session -> 409 on duplicate) |
| **List Handoffs** | `GET /api/projects/{project_id}/handoffs` | `limit`, `offset` | `PaginatedResponse[HandoffResponse]` | Protected (`require_project_access`) | Verified |
| **Memory Briefing** | `POST /api/projects/{project_id}/memory/briefing` | `BriefingRequest` (`cue`, `budget_chars`) | `BriefingApiResponse` (`now`, `due`, `lessons`, `episodes`, `attempts`, `memories`, `briefing_text`, `is_empty`, `trust_notice`) | Protected (`require_project_access`) | Verified (project-scoped `space_for(project)` + mocked unit tested; requires live `GENIFFY_API_KEY` at runtime) |
| **Memory Context / Search** | `GET /api/projects/{project_id}/memory/context` | `query?` (max 2000), `limit` (1–50, default 12) | Untyped dict (`project_id`, `project_slug`, `geniffy_space`, `query`, `memories`, `saved`, `lessons`, `episodes`, `intentions`, `trust_notice`) | Protected (`require_project_access`) | Verified (recommend typing response schema in Phase 3 gap fix) |
| **Correct Memory** | `POST /api/projects/{project_id}/memory/correct` | `MemoryCorrectApiRequest` (`memory_id: str`, `corrected_content`, `reason?`) | `MemoryCorrectApiResponse` (`project_slug`, `geniffy_space`, `memory_id: int`, `corrected_text`, `status`) | Protected (`require_project_access`) | Verified (422 on secret content or invalid ID; 503 if `GENIFFY_API_KEY` unset) |
| **Record Evaluation** | `POST /api/projects/{project_id}/evaluations` | `EvaluationCreateRequest` (`session_id?`, `task_label`, `memory_mode`, `agent_provider`, `outcome?`, `memory_retrieved?`, `elapsed_seconds?`, `steps_count?`, `failed_attempts_count?`, `token_count?`, `repository_revision?`, `methodology_notes`) | `EvaluationResponse` | Protected (`require_project_access`) | Verified (201; migration `0002` adds `session_id`, `outcome`, `memory_retrieved`) |
| **List Evaluations** | `GET /api/projects/{project_id}/evaluations` | `memory_mode?` (`on`/`off`), `limit`, `offset` | `PaginatedResponse[EvaluationResponse]` | Protected (`require_project_access`) | Verified |

---

## 2. Identified Gaps & Minimal Justified Backend Additions

Audit of Phase 3 dashboard requirements (`Section 6`) against the routes above identified **three minimal gaps** where the database/services already capture the data or the frontend needs explicit endpoints:

1. **Project Activity / Audit Events Read Endpoint (`GET /api/projects/{project_id}/audit-events`) — Implemented**
   - **Why needed:** Phase 2 persists `AuditEvent` records on every mutation (`project.created`, `project.member_added`, `agent.registered`, `session.created`, `session.handoff_created`, `memory.briefing_requested`, `memory.corrected`, `evaluation.recorded`), but no router exposes them for the Dashboard Overview (`/dashboard`) recent-activity timeline.
   - **Minimal addition:** Added `AuditEventResponse`, `list_project_audit_events(...)`, and `GET /api/projects/{project_id}/audit-events` (`PaginatedResponse[AuditEventResponse]`) guarded by `require_project_access`.

2. **Project Member Key-Setup Status Update (`PATCH /api/projects/{project_id}/members/{member_id}`) — Implemented**
   - **Why needed:** Owners track whether each teammate has provisioned their Geniffy space-scoped key (`pending` -> `configured` -> `revoked`), but Phase 2 only implemented `POST` and `GET` on `/members`.
   - **Minimal addition:** Added `ProjectMemberUpdateRequest` (`role?`, `key_setup_status?`), `update_project_member(...)`, and `PATCH /api/projects/{project_id}/members/{member_id}` guarded by `require_project_owner`. Still never generates or stores plaintext Geniffy keys.

3. **Session Handoff Lookup (`GET /api/sessions/{session_id}/handoff`) — Implemented**
   - **Why needed:** On `/projects/[projectId]/sessions/[sessionId]`, displaying the canonical handoff for that single session directly avoids scanning all project handoffs and paginating blindly when a project has many handoffs.
   - **Minimal addition:** Added `get_session_handoff(...)` and `GET /api/sessions/{session_id}/handoff` returning `HandoffResponse` (404 when no handoff has been recorded yet) guarded by `require_session_access`.

### Explicitly Kept Client-Side / Honest Limitations (No Backend Inflation)
- **Evaluations comparison (`memory-on` vs `memory-off`):** Derived strictly in the UI by pairing real `EvaluationRun` records that share the same `task_label` and contrasting `memory_mode: "on"` vs `memory_mode: "off"`. If only one mode exists, the UI explicitly states `"Paired baseline not recorded"`.
- **Overview totals:** Derived from real `total` counts returned by `PaginatedResponse` endpoints (`projects`, `agents`, `sessions`, `handoffs`, `evaluations`, `audit-events`), never fabricated.
- **No plaintext Geniffy keys or arbitrary space overrides:** Preserved strictly.
