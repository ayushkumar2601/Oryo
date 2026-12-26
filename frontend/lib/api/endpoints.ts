import { apiRequest } from "@/lib/api/client";
import type {
  AgentCreateRequest,
  AgentResponse,
  AgentUpdateRequest,
  AttemptCreateRequest,
  AttemptResponse,
  AuditEventResponse,
  AuthSessionResponse,
  BriefingApiResponse,
  BriefingRequest,
  EvaluationCreateRequest,
  EvaluationResponse,
  HandoffCreateRequest,
  HandoffResponse,
  HealthResponse,
  LocalChatApiRequest,
  LocalChatApiResponse,
  MemoryAskApiRequest,
  MemoryAskApiResponse,
  MemoryContextApiResponse,
  MemoryContributionsApiResponse,
  MemoryCorrectApiRequest,
  MemoryCorrectApiResponse,
  MemoryForgetApiRequest,
  MemoryForgetApiResponse,
  MemoryGraphApiResponse,
  MemoryMode,
  PaginatedResponse,
  ProjectCreateRequest,
  ProjectMemberCreateRequest,
  ProjectMemberResponse,
  ProjectMemberUpdateRequest,
  ProjectResponse,
  ProjectUpdateRequest,
  ReadinessResponse,
  SessionCreateRequest,
  SessionResponse,
  SessionStatus,
  SessionUpdateRequest,
  UserResponse,
} from "@/types/api";

function buildQuery(params: Record<string, string | number | undefined | null>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && String(v) !== "") {
      sp.set(k, String(v));
    }
  }
  const qs = sp.toString();
  return qs ? `?${qs}` : "";
}

export const authApi = {
  register: (payload: { email: string; display_name: string; password: string }) =>
    apiRequest<AuthSessionResponse>("/api/auth/register", {
      method: "POST",
      body: payload,
      suppressUnauthorizedRedirect: true,
    }),
  login: (payload: { email: string; password: string }) =>
    apiRequest<AuthSessionResponse>("/api/auth/login", {
      method: "POST",
      body: payload,
      suppressUnauthorizedRedirect: true,
    }),
  logout: () => apiRequest<{ ok: boolean }>("/api/auth/logout", { method: "POST" }),
  me: (signal?: AbortSignal) => apiRequest<UserResponse>("/api/auth/me", { signal }),
};

export const systemApi = {
  health: (signal?: AbortSignal) => apiRequest<HealthResponse>("/api/memora/health", { signal }),
  readiness: (signal?: AbortSignal) =>
    apiRequest<ReadinessResponse>("/api/memora/health/ready", { signal }),
};

export const projectsApi = {
  list: (params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<ProjectResponse>>(
      `/api/memora/api/projects${buildQuery({ limit: params?.limit ?? 50, offset: params?.offset ?? 0 })}`,
      { signal }
    ),
  create: (payload: ProjectCreateRequest) =>
    apiRequest<ProjectResponse>("/api/memora/api/projects", { method: "POST", body: payload }),
  get: (projectId: string, signal?: AbortSignal) =>
    apiRequest<ProjectResponse>(`/api/memora/api/projects/${projectId}`, { signal }),
  update: (projectId: string, payload: ProjectUpdateRequest) =>
    apiRequest<ProjectResponse>(`/api/memora/api/projects/${projectId}`, {
      method: "PATCH",
      body: payload,
    }),
  auditEvents: (projectId: string, params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<AuditEventResponse>>(
      `/api/memora/api/projects/${projectId}/audit-events${buildQuery({
        limit: params?.limit ?? 20,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
};

export const membersApi = {
  list: (projectId: string, params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<ProjectMemberResponse>>(
      `/api/memora/api/projects/${projectId}/members${buildQuery({
        limit: params?.limit ?? 50,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
  add: (projectId: string, payload: ProjectMemberCreateRequest) =>
    apiRequest<ProjectMemberResponse>(`/api/memora/api/projects/${projectId}/members`, {
      method: "POST",
      body: payload,
    }),
  update: (projectId: string, memberId: string, payload: ProjectMemberUpdateRequest) =>
    apiRequest<ProjectMemberResponse>(`/api/memora/api/projects/${projectId}/members/${memberId}`, {
      method: "PATCH",
      body: payload,
    }),
};

export const agentsApi = {
  list: (projectId: string, params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<AgentResponse>>(
      `/api/memora/api/projects/${projectId}/agents${buildQuery({
        limit: params?.limit ?? 50,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
  register: (projectId: string, payload: AgentCreateRequest) =>
    apiRequest<AgentResponse>(`/api/memora/api/projects/${projectId}/agents`, {
      method: "POST",
      body: payload,
    }),
  update: (agentId: string, payload: AgentUpdateRequest) =>
    apiRequest<AgentResponse>(`/api/memora/api/agents/${agentId}`, {
      method: "PATCH",
      body: payload,
    }),
};

export const sessionsApi = {
  list: (
    projectId: string,
    params?: { status?: SessionStatus; limit?: number; offset?: number },
    signal?: AbortSignal
  ) =>
    apiRequest<PaginatedResponse<SessionResponse>>(
      `/api/memora/api/projects/${projectId}/sessions${buildQuery({
        status: params?.status,
        limit: params?.limit ?? 30,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
  create: (projectId: string, payload: SessionCreateRequest) =>
    apiRequest<SessionResponse>(`/api/memora/api/projects/${projectId}/sessions`, {
      method: "POST",
      body: payload,
    }),
  get: (sessionId: string, signal?: AbortSignal) =>
    apiRequest<SessionResponse>(`/api/memora/api/sessions/${sessionId}`, { signal }),
  update: (sessionId: string, payload: SessionUpdateRequest) =>
    apiRequest<SessionResponse>(`/api/memora/api/sessions/${sessionId}`, {
      method: "PATCH",
      body: payload,
    }),
  listAttempts: (sessionId: string, params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<AttemptResponse>>(
      `/api/memora/api/sessions/${sessionId}/attempts${buildQuery({
        limit: params?.limit ?? 50,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
  createAttempt: (sessionId: string, payload: AttemptCreateRequest) =>
    apiRequest<AttemptResponse>(`/api/memora/api/sessions/${sessionId}/attempts`, {
      method: "POST",
      body: payload,
    }),
  getSessionHandoff: (sessionId: string, signal?: AbortSignal) =>
    apiRequest<HandoffResponse>(`/api/memora/api/sessions/${sessionId}/handoff`, { signal }),
  createHandoff: (sessionId: string, payload: HandoffCreateRequest) =>
    apiRequest<HandoffResponse>(`/api/memora/api/sessions/${sessionId}/handoff`, {
      method: "POST",
      body: payload,
    }),
};

export const handoffsApi = {
  list: (projectId: string, params?: { limit?: number; offset?: number }, signal?: AbortSignal) =>
    apiRequest<PaginatedResponse<HandoffResponse>>(
      `/api/memora/api/projects/${projectId}/handoffs${buildQuery({
        limit: params?.limit ?? 30,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
};

export const memoryApi = {
  briefing: (projectId: string, payload: BriefingRequest, signal?: AbortSignal) =>
    apiRequest<BriefingApiResponse>(`/api/memora/api/projects/${projectId}/memory/briefing`, {
      method: "POST",
      body: payload,
      signal,
    }),
  context: (
    projectId: string,
    params?: { query?: string; limit?: number },
    signal?: AbortSignal
  ) =>
    apiRequest<MemoryContextApiResponse>(
      `/api/memora/api/projects/${projectId}/memory/context${buildQuery({
        query: params?.query,
        limit: params?.limit ?? 20,
      })}`,
      { signal }
    ),
  correct: (projectId: string, payload: MemoryCorrectApiRequest) =>
    apiRequest<MemoryCorrectApiResponse>(`/api/memora/api/projects/${projectId}/memory/correct`, {
      method: "POST",
      body: payload,
    }),
  forget: (projectId: string, payload: MemoryForgetApiRequest) =>
    apiRequest<MemoryForgetApiResponse>(`/api/memora/api/projects/${projectId}/memory/forget`, {
      method: "POST",
      body: payload,
    }),
  ask: (projectId: string, payload: MemoryAskApiRequest, signal?: AbortSignal) =>
    apiRequest<MemoryAskApiResponse>(`/api/memora/api/projects/${projectId}/memory/ask`, {
      method: "POST",
      body: payload,
      signal,
    }),
  graph: (projectId: string, history = false, signal?: AbortSignal) =>
    apiRequest<MemoryGraphApiResponse>(
      `/api/memora/api/projects/${projectId}/memory/graph${buildQuery({ history: history ? "true" : "false" })}`,
      { signal }
    ),
  localChat: (projectId: string, payload: LocalChatApiRequest, signal?: AbortSignal) =>
    apiRequest<LocalChatApiResponse>(`/api/memora/api/projects/${projectId}/memory/local-chat`, {
      method: "POST",
      body: payload,
      signal,
    }),
  contributions: (projectId: string, signal?: AbortSignal) =>
    apiRequest<MemoryContributionsApiResponse>(
      `/api/memora/api/projects/${projectId}/memory/contributions`,
      { signal }
    ),
  exportUrl: (projectId: string, format: "markdown" | "json" | "prompt", limit = 50) =>
    `/api/memora/api/projects/${projectId}/memory/export${buildQuery({ format, limit })}`,
};

export const evaluationsApi = {
  list: (
    projectId: string,
    params?: { memory_mode?: MemoryMode; limit?: number; offset?: number },
    signal?: AbortSignal
  ) =>
    apiRequest<PaginatedResponse<EvaluationResponse>>(
      `/api/memora/api/projects/${projectId}/evaluations${buildQuery({
        memory_mode: params?.memory_mode,
        limit: params?.limit ?? 50,
        offset: params?.offset ?? 0,
      })}`,
      { signal }
    ),
  create: (projectId: string, payload: EvaluationCreateRequest) =>
    apiRequest<EvaluationResponse>(`/api/memora/api/projects/${projectId}/evaluations`, {
      method: "POST",
      body: payload,
    }),
};
