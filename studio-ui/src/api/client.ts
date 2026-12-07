import { AnswerKind, PrivacyMode, Tier } from "../types/studio";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail: unknown = null) {
    super(message);
    this.status = status;
    this.detail = detail;
  }
}

let csrfTokenCache: string | null = null;

export function setCsrfToken(token: string | null) {
  csrfTokenCache = token;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers || {});
  const isBinaryBody =
    typeof Blob !== "undefined" &&
    (options.body instanceof Blob || options.body instanceof ArrayBuffer || ArrayBuffer.isView(options.body));
  if (options.body && !isBinaryBody && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method || "GET").toUpperCase();
  if (method !== "GET" && method !== "HEAD" && csrfTokenCache) {
    headers.set("X-CSRF-Token", csrfTokenCache);
  }

  const res = await fetch(path, {
    ...options,
    headers,
    credentials: "include",
  });

  const text = await res.text();
  let parsed: unknown = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = text;
  }

  if (!res.ok) {
    const detail = (parsed as { detail?: unknown } | null)?.detail ?? parsed;
    const message =
      typeof detail === "string"
        ? detail
        : typeof detail === "object" && detail && "message" in detail
          ? String((detail as { message: unknown }).message)
          : `Permintaan gagal (kode ${res.status})`;
    throw new ApiError(message, res.status, detail);
  }

  return parsed as T;
}

export const studioApi = {
  health: () =>
    request<{
      status: string;
      version: string;
      host: string;
      port: number;
      schema_version: number;
    }>("/api/health"),

  checkSession: () =>
    request<{ authenticated: boolean; csrf_token: string | null }>("/api/auth/session"),

  bootstrapAuth: async (token: string) => {
    const res = await request<{ authenticated: boolean; csrf_token: string }>(
      "/api/auth/bootstrap",
      {
        method: "POST",
        body: JSON.stringify({ token }),
      }
    );
    setCsrfToken(res.csrf_token);
    return res;
  },

  systemInfo: () =>
    request<{
      version: string;
      repo_root: string;
      workspace_root: string;
      handoff_root: string;
      agents: import("../types/studio").AgentDetection[];
    }>("/api/system/info"),

  listProjects: () =>
    request<{
      projects: import("../types/studio").ProjectSummary[];
      workspace_root: string;
    }>("/api/projects"),

  recommendTier: (idea_text: string) =>
    request<{
      recommended_tier: Tier;
      title: string;
      reason_plain: string;
      document_count: number;
      highlights: string[];
    }>("/api/projects/recommend-tier", {
      method: "POST",
      body: JSON.stringify({ idea_text }),
    }),

  previewProjectInit: (payload: {
    slug: string;
    display_name: string;
    tier: Tier;
    privacy_mode: PrivacyMode;
    idea_summary: string;
  }) =>
    request<{
      slug: string;
      tier: Tier;
      destination: string;
      file_count: number;
      required: string[];
      optional: string[];
      conditional: string[];
      not_applicable: string[];
      confirmation_phrase: string;
    }>("/api/projects/init-preview", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createProject: (payload: {
    slug: string;
    display_name: string;
    tier: Tier;
    privacy_mode: PrivacyMode;
    idea_summary: string;
    confirmed: boolean;
    confirmation_phrase: string;
  }) =>
    request<{
      project: import("../types/studio").ProjectSummary;
      session: import("../types/studio").SessionInfo;
    }>("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  projectOverview: (slug: string) =>
    request<{
      project: import("../types/studio").ProjectSummary;
      summary: {
        required_total: number;
        required_approved: number;
        awaiting_approval: number;
        completion_percent: number;
      };
      completed_documents: import("../types/studio").DocumentItem[];
      incomplete_documents: import("../types/studio").DocumentItem[];
      pending_decisions: import("../types/studio").DecisionRecord[];
      decisions: import("../types/studio").DecisionRecord[];
      readiness: import("../types/studio").ReadinessReport;
      sessions: import("../types/studio").SessionInfo[];
    }>(`/api/projects/${encodeURIComponent(slug)}/overview`),

  listDocuments: (slug: string) =>
    request<{
      project_slug: string;
      tier: Tier;
      groups: import("../types/studio").DocumentGroup[];
      documents: import("../types/studio").DocumentItem[];
      summary: {
        required_total: number;
        required_approved: number;
        awaiting_approval: number;
        completion_percent: number;
      };
    }>(`/api/projects/${encodeURIComponent(slug)}/documents`),

  readDocument: (slug: string, relativePath: string) =>
    request<{
      relative_path: string;
      title: string;
      plain_desc: string;
      status: string;
      sha256: string;
      content: string;
      placeholder_count: number;
      placeholder_lines: number[];
      classifications: Record<string, Array<{ line: number; tag: string; text: string }>>;
      history: Array<{
        id: string;
        sha256: string;
        status: string;
        summary: string;
        actor: string;
        created_at: string;
      }>;
    }>(`/api/projects/${encodeURIComponent(slug)}/documents/${relativePath}`),

  updateDocument: (
    slug: string,
    relativePath: string,
    payload: { content: string; status?: string; base_sha256?: string; summary?: string }
  ) =>
    request<{
      relative_path: string;
      status: string;
      sha256: string;
      placeholder_count: number;
    }>(`/api/projects/${encodeURIComponent(slug)}/documents/${relativePath}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  approveDocument: (
    slug: string,
    relativePath: string,
    payload: { approved_by: string; expected_sha256?: string }
  ) =>
    request<{ relative_path: string; status: string; sha256: string }>(
      `/api/projects/${encodeURIComponent(slug)}/documents/${relativePath}/approve`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),

  createSession: (project_slug: string, mode: "connect" | "launch" | "manual", agent_id?: string) =>
    request<{ session: import("../types/studio").SessionInfo }>("/api/sessions", {
      method: "POST",
      body: JSON.stringify({ project_slug, mode, agent_id: agent_id || null }),
    }),

  getSessionState: (sessionId: string) =>
    request<{
      session: import("../types/studio").SessionInfo;
      project: import("../types/studio").ProjectSummary;
      active_question: import("../types/studio").InterviewQuestion | null;
      qa_history: import("../types/studio").InterviewQuestion[];
      events: import("../types/studio").ConversationEvent[];
      connection: import("../types/studio").AgentConnection | null;
      executions: Array<{
        id: string;
        agent_id: string;
        status: string;
        exit_code: number | null;
        summary: string;
        started_at: string;
      }>;
      progress: {
        topics: Array<{ id: string; order: number; stage: string; label: string }>;
        current_topic_index: number;
        total_topics: number;
        questions_asked: number;
        questions_answered: number;
        needs_summary_checkpoint: boolean;
        percent: number;
      };
    }>(`/api/sessions/${encodeURIComponent(sessionId)}`),

  pauseSession: (sessionId: string) =>
    request<{ session: import("../types/studio").SessionInfo }>(
      `/api/sessions/${encodeURIComponent(sessionId)}/pause`,
      { method: "POST" }
    ),

  resumeSession: (sessionId: string) =>
    request<{ session: import("../types/studio").SessionInfo }>(
      `/api/sessions/${encodeURIComponent(sessionId)}/resume`,
      { method: "POST" }
    ),

  stopSession: (sessionId: string) =>
    request<{ session: import("../types/studio").SessionInfo }>(
      `/api/sessions/${encodeURIComponent(sessionId)}/stop`,
      { method: "POST" }
    ),

  submitAnswer: (
    sessionId: string,
    payload: {
      question_id: string;
      answer_kind: AnswerKind;
      selected_options: string[];
      free_text: string;
    }
  ) =>
    request<{ answer: unknown }>(`/api/sessions/${encodeURIComponent(sessionId)}/answers`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  sendUserNote: (sessionId: string, message: string, target_document?: string) =>
    request<{ event: import("../types/studio").ConversationEvent }>(
      `/api/sessions/${encodeURIComponent(sessionId)}/notes`,
      {
        method: "POST",
        body: JSON.stringify({ message, target_document: target_document || null }),
      }
    ),

  listAgents: () =>
    request<{ agents: import("../types/studio").AgentDetection[] }>("/api/agents"),

  prepareConnect: (session_id: string, agent_id: string, client_name?: string) =>
    request<{
      session_id: string;
      connection: import("../types/studio").AgentConnection | null;
      setup: {
        agent_id: string;
        http_endpoint: string;
        mcp_http_config_json: string;
        mcp_stdio_config_json: string;
        claude_cli_command: string;
        kickoff_prompt: string;
        steps: string[];
      };
    }>("/api/agents/connect", {
      method: "POST",
      body: JSON.stringify({ session_id, agent_id, client_name }),
    }),

  launchAgent: (session_id: string, agent_id: string, confirmed: boolean, initial_prompt?: string) =>
    request<{
      session_id: string;
      launch: { launched: boolean; pid: number; execution_id: string; status: string };
      connection: import("../types/studio").AgentConnection | null;
    }>("/api/agents/launch", {
      method: "POST",
      body: JSON.stringify({ session_id, agent_id, confirmed, initial_prompt }),
    }),

  interruptAgent: (agent_id: string, session_id: string) =>
    request<{ interrupted: boolean }>(
      `/api/agents/${encodeURIComponent(agent_id)}/interrupt/${encodeURIComponent(session_id)}`,
      { method: "POST" }
    ),

  reviewData: (slug: string) =>
    request<{
      change_review: {
        approval_state: string;
        baseline_available: boolean;
        modified: string[];
        added: string[];
        deleted: string[];
        impacts: Array<{
          path: string;
          kind: string;
          affected_documents: string[];
          coverage: string;
        }>;
        findings: Array<{ rule_id: string; severity: string; message: string; path: string | null }>;
      };
      decisions: import("../types/studio").DecisionRecord[];
      assumptions: Array<{ relative_path: string; line: number; tag: string; text: string }>;
      conditional: { state: string; api_required: boolean | null; declaration: Record<string, string> | null };
      approval_details: {
        approval_state: string;
        message: string;
        fingerprint: string;
        file_count: number;
      };
    }>(`/api/projects/${encodeURIComponent(slug)}/review`),

  reviewDecision: (
    slug: string,
    decisionId: string,
    payload: { action: "approve" | "reject" | "revise"; approved_by: string; note: string }
  ) =>
    request<{ decision: import("../types/studio").DecisionRecord }>(
      `/api/projects/${encodeURIComponent(slug)}/decisions/${encodeURIComponent(decisionId)}/review`,
      { method: "POST", body: JSON.stringify(payload) }
    ),

  approveProject: (slug: string, expected_fingerprint: string, approved_by: string) =>
    request<{ approved: boolean; fingerprint: string; file_count: number }>(
      `/api/projects/${encodeURIComponent(slug)}/approve`,
      { method: "POST", body: JSON.stringify({ expected_fingerprint, approved_by }) }
    ),

  acknowledgeFinding: (
    slug: string,
    expected_fingerprint: string,
    finding_id: string,
    acknowledged_by: string
  ) =>
    request<{ acknowledged: boolean }>(
      `/api/projects/${encodeURIComponent(slug)}/acknowledge`,
      {
        method: "POST",
        body: JSON.stringify({ expected_fingerprint, finding_id, acknowledged_by }),
      }
    ),

  readiness: (slug: string) =>
    request<
      import("../types/studio").ReadinessReport & {
        approval_details: { approval_state: string; fingerprint: string; message: string };
      }
    >(`/api/projects/${encodeURIComponent(slug)}/readiness`),

  validateProject: (slug: string) =>
    request<{
      exit_code: number;
      findings: Array<{ rule_id: string; severity: string; message: string; path: string | null; line: number | null }>;
    }>(`/api/projects/${encodeURIComponent(slug)}/validate`),

  traceability: (slug: string) =>
    request<{
      state: string;
      nodes: Array<{ node_id: string; kind: string; path: string }>;
      edges: Array<{ from?: string; source?: string }>;
      findings: Array<{ rule_id: string; severity: string; message: string }>;
    }>(`/api/projects/${encodeURIComponent(slug)}/traceability`),

  previewHandoff: (slug: string, destination_name: string) =>
    request<{
      project: string;
      destination: string;
      full_destination: string;
      readiness: string;
      approval_state: string;
      fingerprint: string | null;
      included: string[];
      excluded: string[];
      confirmation_phrase: string;
      findings: import("../types/studio").ReadinessFinding[];
    }>(`/api/projects/${encodeURIComponent(slug)}/handoff/preview`, {
      method: "POST",
      body: JSON.stringify({ destination_name }),
    }),

  createHandoff: (slug: string, destination_name: string, confirmed: boolean, confirmation_phrase: string) =>
    request<{
      verified: boolean;
      project: string;
      tier: string;
      source_fingerprint: string;
      file_count: number;
      destination: string;
    }>(`/api/projects/${encodeURIComponent(slug)}/handoff/create`, {
      method: "POST",
      body: JSON.stringify({ destination_name, confirmed, confirmation_phrase }),
    }),

  verifyHandoff: (slug: string, destination_name: string, check_source = true) =>
    request<{
      verified: boolean;
      source_verified: boolean | null;
      project: string;
      tier: string;
      source_fingerprint: string;
      file_count: number;
      handoff_path: string;
    }>(`/api/projects/${encodeURIComponent(slug)}/handoff/verify`, {
      method: "POST",
      body: JSON.stringify({ destination_name, check_source }),
    }),

  listReferences: (scope: "global" | "project", projectSlug?: string) => {
    const params = new URLSearchParams({ scope });
    if (scope === "project" && projectSlug) {
      params.set("project_slug", projectSlug);
    }
    return request<import("../types/studio").ReferenceListResponse>(
      `/api/references?${params.toString()}`
    );
  },

  uploadReference: (
    scope: "global" | "project",
    file: File,
    options?: { projectSlug?: string; label?: string }
  ) => {
    const params = new URLSearchParams({ scope });
    if (scope === "project" && options?.projectSlug) {
      params.set("project_slug", options.projectSlug);
    }
    const headers: Record<string, string> = {
      "Content-Type": file.type || "application/octet-stream",
      "X-Reference-Filename": encodeURIComponent(file.name),
    };
    if (options?.label?.trim()) {
      headers["X-Reference-Label"] = encodeURIComponent(options.label.trim());
    }
    return request<{ item: import("../types/studio").ReferenceItem }>(
      `/api/references/upload?${params.toString()}`,
      {
        method: "POST",
        headers,
        body: file,
      }
    );
  },

  deleteReference: (scope: "global" | "project", filename: string, projectSlug?: string) => {
    const params = new URLSearchParams();
    if (scope === "project" && projectSlug) {
      params.set("project_slug", projectSlug);
    }
    const suffix = params.toString() ? `?${params.toString()}` : "";
    return request<{ deleted: boolean; filename: string; scope: string }>(
      `/api/references/file/${scope}/${encodeURIComponent(filename)}${suffix}`,
      { method: "DELETE" }
    );
  },

  saveReferenceNote: (
    scope: "global" | "project",
    filename: string,
    payload: { liked: string; avoid: string; notes: string; project_slug?: string }
  ) => {
    const params = new URLSearchParams();
    if (scope === "project" && payload.project_slug) {
      params.set("project_slug", payload.project_slug);
    }
    const suffix = params.toString() ? `?${params.toString()}` : "";
    return request<{
      filename: string;
      scope: string;
      project_slug: string | null;
      note: import("../types/studio").ReferenceNote;
    }>(`/api/references/file/${scope}/${encodeURIComponent(filename)}/note${suffix}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  listGlobalContext: () =>
    request<import("../types/studio").GlobalContextListResponse>("/api/global-context"),

  saveGlobalContextFile: (
    filename: string,
    payload: {
      checkboxes?: Array<{ line: number; checked: boolean; other_value: string }>;
      fields?: Array<{ line: number; value: string }>;
      raw_content?: string;
      mark_configured?: boolean;
    }
  ) =>
    request<{ item: import("../types/studio").GlobalContextFile }>(
      `/api/global-context/${encodeURIComponent(filename)}`,
      {
        method: "PUT",
        body: JSON.stringify(payload),
      }
    ),

  handoffKickoffPrompt: (slug: string, destination_name: string) =>
    request<{
      project: string;
      display_name: string;
      tier: string;
      destination_name: string;
      handoff_exists: boolean;
      has_handoff_doc: boolean;
      prompt: string;
    }>(
      `/api/projects/${encodeURIComponent(slug)}/handoff/kickoff-prompt?destination_name=${encodeURIComponent(destination_name)}`
    ),

  handoffZipUrl: (slug: string, destination_name: string) =>
    `/api/projects/${encodeURIComponent(slug)}/handoff/download?destination_name=${encodeURIComponent(destination_name)}`,
};
