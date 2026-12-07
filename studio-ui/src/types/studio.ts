export type Tier = "Lite" | "Standard" | "Full";
export type PrivacyMode = "local-only" | "private-git" | "public-git";
export type QuestionType =
  | "single_choice"
  | "multiple_choice"
  | "text"
  | "confirmation"
  | "recommendation"
  | "info";
export type AnswerKind =
  | "choice"
  | "multiple"
  | "text"
  | "dont_know"
  | "request_recommendation"
  | "other"
  | "confirm"
  | "revise"
  | "reject";

export interface AgentCapabilities {
  supports_connect: boolean;
  supports_launch: boolean;
  supports_tool_calling: boolean;
  supports_streaming: boolean;
  supports_interrupt: boolean;
  supports_resume: boolean;
  requires_special_config: boolean;
  config_notes: string;
}

export interface AgentDetection {
  agent_id: string;
  display_name: string;
  status: "available" | "installed_unauthenticated" | "not_installed" | "experimental" | "test_only";
  executable_path: string | null;
  version: string | null;
  auth_status: string;
  capabilities: AgentCapabilities;
  notes: string;
  limitations: string[];
}

export interface ProjectSummary {
  id: string;
  slug: string;
  display_name: string;
  tier: Tier;
  privacy_mode: PrivacyMode;
  root_path: string;
  idea_summary: string;
  status: string;
  created_at: string;
  updated_at: string;
  progress?: {
    required_total: number;
    required_approved: number;
    awaiting_approval: number;
    completion_percent: number;
  };
  latest_session?: SessionInfo | null;
}

export interface SessionInfo {
  id: string;
  project_id: string;
  status: "created" | "waiting_agent" | "active" | "paused" | "stopped" | "completed" | "error";
  mode: "connect" | "launch" | "manual";
  agent_id: string | null;
  current_topic: string;
  current_stage: string;
  questions_asked_count: number;
  questions_answered_count: number;
  summary_checkpoint: string;
  created_at: string;
  updated_at: string;
}

export interface QuestionOption {
  id: string;
  label: string;
  description?: string;
}

export interface InterviewQuestion {
  id: string;
  session_id: string;
  sequence_no: number;
  topic: string;
  question_type: QuestionType;
  prompt: string;
  helper_text: string;
  options: QuestionOption[];
  allow_free_text: boolean;
  allow_dont_know: boolean;
  allow_recommendation: boolean;
  allow_other: boolean;
  metadata: Record<string, unknown>;
  status: "pending" | "answered" | "cancelled" | "timed_out";
  created_at: string;
  answered_at: string | null;
  answer?: {
    answer_id: string;
    answer_kind: AnswerKind;
    selected_options: string[];
    free_text: string;
    created_at?: string;
  } | null;
}

export interface ConversationEvent {
  id: number;
  session_id: string;
  event_type: string;
  actor: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface AgentConnection {
  id: string;
  session_id: string;
  agent_id: string;
  mode: "connect" | "launch";
  status: string;
  transport: string;
  last_heartbeat_at: string | null;
  last_error: string | null;
  updated_at: string;
}

export interface DocumentItem {
  number: number;
  relative_path: string;
  title: string;
  plain_desc: string;
  group_id: string;
  group_title: string;
  requirement: "Required" | "Optional" | "Conditional" | "N/A";
  exists: boolean;
  status: string;
  placeholder_count: number;
  sha256: string | null;
  unconfirmed_assumptions_count: number;
}

export interface DocumentGroup {
  group_id: string;
  title: string;
  description: string;
  documents: DocumentItem[];
}

export interface DecisionRecord {
  id: string;
  project_id: string;
  session_id: string | null;
  decision_code: string;
  topic: string;
  proposal: string;
  rationale: string;
  impact: string;
  affected_documents: string[];
  info_status: "confirmed" | "proposed" | "assumed" | "pending" | "rejected";
  lifecycle_state: "PROPOSED" | "UNDER_REVIEW" | "APPROVED" | "REJECTED" | "SUPERSEDED";
  approved_by: string | null;
  approval_note: string | null;
  created_at: string;
  updated_at: string;
}

export interface ReadinessFinding {
  finding_id: string;
  rule_id: string;
  severity: "BLOCKER" | "REVIEW" | "INFO" | "ACKNOWLEDGED";
  message: string;
  path: string | null;
  acknowledgeable: boolean;
}

export interface ReadinessReport {
  project: string;
  state: "READY" | "NEEDS REVIEW" | "BLOCKED";
  tier: Tier | null;
  fingerprint: string | null;
  approval_state: string;
  conditional_state: string | null;
  traceability_state: string;
  privacy: {
    declared_mode: string | null;
    git_available: boolean;
    repository_found: boolean;
    tracked_file_count: number;
    remote_visibility: string;
  };
  findings: ReadinessFinding[];
}

export type ReferenceScope = "global" | "project";

export interface ReferenceNote {
  liked: string;
  avoid: string;
  notes: string;
  updated_at: string;
}

export interface ReferenceItem {
  filename: string;
  scope: ReferenceScope;
  project_slug: string | null;
  relative_path: string;
  size_bytes: number;
  mime_type: string;
  is_image: boolean;
  modified_at: string;
  preview_url: string;
  note?: ReferenceNote;
}

export interface ReferenceListResponse {
  scope: ReferenceScope;
  project_slug: string | null;
  folder_relative: string;
  folder_path: string;
  items: ReferenceItem[];
  allowed_extensions: string[];
  max_upload_bytes: number;
}

export interface GlobalContextCheckbox {
  line: number;
  label: string;
  checked: boolean;
  is_other: boolean;
  other_value: string;
}

export interface GlobalContextField {
  line: number;
  label: string;
  value: string;
}

export interface GlobalContextSection {
  id: string;
  title: string;
  helper: string;
  checkboxes: GlobalContextCheckbox[];
  fields: GlobalContextField[];
}

export interface GlobalContextFile {
  filename: string;
  title: string;
  short_label: string;
  description: string;
  editable: boolean;
  relative_path: string;
  sha256: string;
  content: string;
  status: string;
  configured: boolean;
  checked_count: number;
  filled_fields_count: number;
  sections: GlobalContextSection[];
}

export interface GlobalContextListResponse {
  folder_relative: string;
  folder_path: string;
  configured_count: number;
  editable_total: number;
  items: GlobalContextFile[];
}

export interface GlossaryItem {
  term: string;
  definition: string;
}

export interface ExampleProjectSummary {
  slug: string;
  display_name: string;
  tier: Tier;
  summary: string;
  documents: string[];
}

export interface IdeGuide {
  id: string;
  name: string;
  config_path: string;
  recommended_format: "http" | "stdio" | "cli";
  snippet: string;
  tip: string;
}

export type PageId =
  | "dashboard"
  | "create"
  | "global-context"
  | "references"
  | "examples"
  | "agent-setup"
  | "interview"
  | "overview"
  | "documents"
  | "review"
  | "handoff";
