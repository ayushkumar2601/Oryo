export interface ErrorResponse {
  error: string;
  code: string;
  request_id: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface HealthResponse {
  status: string;
  service: string;
}

export interface ReadinessResponse {
  status: string;
  database: string;
  geniffy_configured: boolean;
}

export interface UserResponse {
  id: string;
  email: string;
  display_name: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthSessionResponse {
  user: UserResponse;
  expires_in_seconds?: number;
}

export type MemberRole = "owner" | "member";
export type KeySetupStatus = "pending" | "configured" | "revoked";
export type AgentProvider = "CODEX" | "CLAUDE_CODE" | "CURSOR" | "OPENCODE" | "OTHER";
export type ConnectionStatus = "registered" | "connected" | "disconnected" | "error";
export type MemoryMode = "on" | "off";
export type SessionStatus = "active" | "completed" | "abandoned" | "failed";
export type BriefingStatus = "pending" | "retrieved" | "empty" | "failed";
export type AttemptOutcome = "failed" | "succeeded" | "inconclusive";

export interface ProjectResponse {
  id: string;
  owner_id: string;
  name: string;
  slug: string;
  description: string;
  repository_url: string | null;
  default_branch: string;
  stack: string;
  geniffy_space_name: string;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreateRequest {
  name: string;
  slug?: string;
  description?: string;
  repository_url?: string | null;
  default_branch?: string;
  stack?: string;
  geniffy_space_name?: string;
}

export interface ProjectUpdateRequest {
  name?: string;
  description?: string;
  repository_url?: string | null;
  default_branch?: string;
  stack?: string;
}

export interface ProjectMemberResponse {
  id: string;
  project_id: string;
  user_id: string | null;
  teammate_identity: string;
  role: MemberRole | string;
  key_setup_status: KeySetupStatus | string;
  created_at: string;
  key_setup_instructions: Record<string, string> | null;
}

export interface ProjectMemberCreateRequest {
  teammate_identity: string;
  role?: MemberRole;
  key_setup_status?: KeySetupStatus;
  user_id?: string;
}

export interface ProjectMemberUpdateRequest {
  role?: MemberRole;
  key_setup_status?: KeySetupStatus;
}

export interface AuditEventResponse {
  id: string;
  project_id: string;
  actor_label: string;
  event_type: string;
  event_metadata: Record<string, unknown>;
  created_at: string;
}

export interface AgentResponse {
  id: string;
  project_id: string;
  member_id: string | null;
  provider: AgentProvider | string;
  display_name: string;
  connection_status: ConnectionStatus | string;
  last_seen_at: string | null;
  created_at: string;
}

export interface AgentCreateRequest {
  provider: AgentProvider;
  display_name: string;
  member_id?: string | null;
}

export interface AgentUpdateRequest {
  display_name?: string;
  connection_status?: ConnectionStatus;
  last_seen_at?: string;
}

export interface SessionResponse {
  id: string;
  project_id: string;
  agent_id: string | null;
  task_title: string;
  task_description: string;
  memory_mode: MemoryMode | string;
  started_at: string;
  ended_at: string | null;
  status: SessionStatus | string;
  briefing_requested: boolean;
  briefing_status: BriefingStatus | string;
  summary: string | null;
}

export interface SessionCreateRequest {
  agent_id?: string | null;
  task_title: string;
  task_description?: string;
  memory_mode?: MemoryMode;
  briefing_requested?: boolean;
  briefing_status?: BriefingStatus;
}

export interface SessionUpdateRequest {
  status?: SessionStatus;
  briefing_requested?: boolean;
  briefing_status?: BriefingStatus;
  summary?: string;
}

export interface AttemptResponse {
  id: string;
  session_id: string;
  approach: string;
  reason: string;
  outcome: AttemptOutcome | string;
  evidence: string;
  created_at: string;
}

export interface AttemptCreateRequest {
  approach: string;
  reason: string;
  outcome: AttemptOutcome;
  evidence?: string;
}

export interface HandoffResponse {
  id: string;
  session_id: string;
  done: string[];
  next: string[];
  broken: string[];
  created_at: string;
}

export interface HandoffCreateRequest {
  done: string[];
  next: string[];
  broken: string[];
}

export interface GeniffyMemoryItem {
  id: number;
  text: string;
  kind?: string;
  about?: string | null;
  status?: string;
  said_at?: string | null;
  learned_at?: string | null;
  quote?: string | null;
  source_id?: string | null;
  source_title?: string | null;
}

export interface BriefingRequest {
  cue: string;
  budget_chars?: number;
}

export interface BriefingApiResponse {
  project_slug: string;
  geniffy_space: string;
  cue: string;
  briefing_text: string;
  now: Array<Record<string, unknown>>;
  due: Array<Record<string, unknown>>;
  lessons: Array<Record<string, unknown>>;
  episodes: Array<Record<string, unknown>>;
  attempts: Array<Record<string, unknown>>;
  memories: Array<Record<string, unknown>>;
  is_empty: boolean;
  trust_notice: string;
}

export interface MemoryContextApiResponse {
  project_id: string;
  project_slug: string;
  geniffy_space: string;
  query: string | null;
  memories: GeniffyMemoryItem[];
  saved: Array<Record<string, unknown>>;
  lessons: Array<Record<string, unknown>>;
  episodes: Array<Record<string, unknown>>;
  intentions: Array<Record<string, unknown>>;
  trust_notice: string;
}

export interface AgentContributionCounts {
  memories: number;
  fixes: number;
  dead_ends: number;
}

export interface NeuralMemoryGraphItem {
  id: number;
  agent: string;
  kind: "fix" | "dead_end" | "memory";
  title: string;
}

export interface MemoryContributionsApiResponse {
  project_id: string;
  project_slug: string;
  geniffy_space: string;
  total_memories: number;
  attributed_memories: number;
  agents: Record<string, AgentContributionCounts>;
  items?: NeuralMemoryGraphItem[];
}

export interface MemoryCorrectApiRequest {
  memory_id: string;
  corrected_content: string;
  reason?: string;
}

export interface MemoryCorrectApiResponse {
  project_slug: string;
  geniffy_space: string;
  memory_id: number;
  corrected_text: string;
  status: string;
}

export interface MemoryForgetApiRequest {
  target_type: "memory" | "source";
  target_id: string;
  reason: string;
}

export interface MemoryForgetApiResponse {
  project_slug: string;
  geniffy_space: string;
  target_type: "memory" | "source";
  target_id: string;
  status: string;
}

export interface MemoryAskApiRequest {
  question: string;
}

export interface MemoryAskApiResponse {
  project_slug: string;
  geniffy_space: string;
  question: string;
  answer: string | null;
  memories: GeniffyMemoryItem[];
  message: string | null;
  clash: boolean;
  why: string | null;
  trust_notice: string;
}

export interface MemoryGraphNode {
  id: string | number;
  name?: string;
  label?: string;
  type?: string;
  kind?: string;
  [key: string]: unknown;
}

export interface MemoryGraphEdge {
  source?: string | number;
  target?: string | number;
  from?: string | number;
  to?: string | number;
  label?: string;
  relation?: string;
  current?: boolean;
  [key: string]: unknown;
}

export interface MemoryGraphApiResponse {
  project_slug: string;
  geniffy_space: string;
  nodes: MemoryGraphNode[];
  edges: MemoryGraphEdge[];
  possible_duplicates: Array<Record<string, unknown>>;
  typing: boolean;
  trust_notice: string;
}

export interface LocalChatTurn {
  role: "user" | "assistant";
  content: string;
}

export interface LocalChatApiRequest {
  message: string;
  history?: LocalChatTurn[];
  model?: string;
}

export interface LocalChatApiResponse {
  project_slug: string;
  geniffy_space: string;
  message: string;
  reply: string;
  model: string;
  context_chars: number;
  latency_ms: number;
  trust_notice: string;
}

export interface EvaluationResponse {
  id: string;
  project_id: string;
  session_id: string | null;
  task_label: string;
  memory_mode: MemoryMode | string;
  agent_provider: AgentProvider | string;
  outcome: AttemptOutcome | string | null;
  memory_retrieved: boolean | null;
  elapsed_seconds: number | null;
  steps_count: number | null;
  failed_attempts_count: number | null;
  token_count: number | null;
  repository_revision: string | null;
  methodology_notes: string;
  created_at: string;
}

export interface EvaluationCreateRequest {
  session_id?: string | null;
  task_label: string;
  memory_mode: MemoryMode;
  agent_provider: AgentProvider;
  outcome?: AttemptOutcome | null;
  memory_retrieved?: boolean | null;
  elapsed_seconds?: number | null;
  steps_count?: number | null;
  failed_attempts_count?: number | null;
  token_count?: number | null;
  repository_revision?: string | null;
  methodology_notes?: string;
}
