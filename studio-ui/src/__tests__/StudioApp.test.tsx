import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App";
import { QuestionCard } from "../components/Interview/QuestionCard";
import { AgentSetupPage } from "../pages/AgentSetupPage";
import { CreateProjectPage } from "../pages/CreateProjectPage";
import { HandoffPage } from "../pages/HandoffPage";
import { InterviewRoomPage } from "../pages/InterviewRoomPage";
import { ReviewApprovalPage } from "../pages/ReviewApprovalPage";
import { DocumentWorkspacePage } from "../pages/DocumentWorkspacePage";
import { ProjectOverviewPage } from "../pages/ProjectOverviewPage";
import { ReferencesPage } from "../pages/ReferencesPage";
import { GlobalContextPage } from "../pages/GlobalContextPage";
import { ExamplesPage } from "../pages/ExamplesPage";
import { GlossaryModal } from "../components/Common/GlossaryModal";
import { DesignSystemPreview } from "../components/Common/DesignSystemPreview";
import { StructuredDocEditor } from "../components/Common/StructuredDocEditor";
import { TraceabilityGraph } from "../components/Common/TraceabilityGraph";
import { InterviewQuestion, ProjectSummary, SessionInfo } from "../types/studio";

function mockJsonResponse(data: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(data), {
      status,
      headers: { "Content-Type": "application/json" },
    })
  );
}

const sampleProject: ProjectSummary = {
  id: "proj_1",
  slug: "kopi-baru",
  display_name: "Kopi Baru",
  tier: "Lite",
  privacy_mode: "local-only",
  root_path: "C:/workspace/projects/kopi-baru",
  idea_summary: "Website katalog menu dan WhatsApp",
  status: "active",
  created_at: "2026-12-06T00:00:00Z",
  updated_at: "2026-12-06T00:00:00Z",
};

describe("Web Plan Studio Frontend", () => {
  it("renders dashboard empty state, project list, and agent status", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/api/auth/session")) {
        return mockJsonResponse({ authenticated: true, csrf_token: "csrf-test" });
      }
      if (url.includes("/api/system/info")) {
        return mockJsonResponse({
          version: "0.1.0",
          repo_root: "C:/repo",
          workspace_root: "C:/repo/projects",
          handoff_root: "C:/repo/handoffs",
          agents: [
            {
              agent_id: "claude_code",
              display_name: "Claude Code CLI",
              status: "installed_unauthenticated",
              executable_path: "C:/bin/claude.exe",
              version: "2.1.328",
              auth_status: "unauthenticated",
              capabilities: {
                supports_connect: true,
                supports_launch: true,
                supports_tool_calling: true,
                supports_streaming: true,
                supports_interrupt: true,
                supports_resume: true,
                requires_special_config: true,
                config_notes: "",
              },
              notes: "Perlu login terlebih dahulu",
              limitations: ["Jalankan claude auth login"],
            },
          ],
        });
      }
      if (url.includes("/api/projects")) {
        return mockJsonResponse({ projects: [], workspace_root: "C:/repo/projects" });
      }
      return mockJsonResponse({});
    });

    render(<App />);
    expect(await screen.findByText(/Selamat datang di Web Plan Studio/i)).toBeInTheDocument();
    expect(screen.getByText(/Belum ada proyek perencanaan/i)).toBeInTheDocument();
    expect(screen.getByText(/Claude Code CLI/i)).toBeInTheDocument();
    expect(screen.getByText(/Terpasang \(Perlu Login\)/i)).toBeInTheDocument();
  });

  it("renders all question types and beginner shortcuts (Belum tahu, Minta rekomendasi AI, Lainnya)", async () => {
    const user = userEvent.setup();
    const onSubmit = vi.fn().mockResolvedValue(undefined);

    const singleQ: InterviewQuestion = {
      id: "q_1",
      session_id: "s_1",
      sequence_no: 1,
      topic: "target_pengguna",
      question_type: "single_choice",
      prompt: "Siapa pengguna utama?",
      helper_text: "Pilih satu",
      options: [{ id: "a", label: "Pelanggan Umum" }, { id: "b", label: "Tim Internal" }],
      allow_free_text: true,
      allow_dont_know: true,
      allow_recommendation: true,
      allow_other: true,
      metadata: {},
      status: "pending",
      created_at: "2026-12-06T00:00:00Z",
      answered_at: null,
    };

    const { rerender } = render(
      <QuestionCard question={singleQ} submitting={false} onSubmit={onSubmit} />
    );

    await user.click(screen.getByText("Belum tahu"));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ question_id: "q_1", answer_kind: "dont_know" })
    );

    await user.click(screen.getByText("Minta rekomendasi AI"));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ question_id: "q_1", answer_kind: "request_recommendation" })
    );

    // Multi choice
    rerender(
      <QuestionCard
        question={{ ...singleQ, id: "q_2", question_type: "multiple_choice" }}
        submitting={false}
        onSubmit={onSubmit}
      />
    );
    await user.click(screen.getByText("Pelanggan Umum"));
    await user.click(screen.getByText("Tim Internal"));
    await user.click(screen.getByText("Kirim Jawaban"));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({
        question_id: "q_2",
        answer_kind: "multiple",
        selected_options: ["Pelanggan Umum", "Tim Internal"],
      })
    );

    // Confirmation type
    rerender(
      <QuestionCard
        question={{
          ...singleQ,
          id: "q_3",
          question_type: "confirmation",
          metadata: { items: ["Ringkasan poin 1"] },
        }}
        submitting={false}
        onSubmit={onSubmit}
      />
    );
    expect(screen.getByText("Ringkasan poin 1")).toBeInTheDocument();
    await user.click(screen.getByText(/Setuju & Lanjutkan/i));
    expect(onSubmit).toHaveBeenCalledWith(
      expect.objectContaining({ question_id: "q_3", answer_kind: "confirm" })
    );
  });

  it("shows honest Connect setup & blocks unauthenticated Launch in AgentSetupPage", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/api/agents")) {
        return mockJsonResponse({
          agents: [
            {
              agent_id: "mcp_generic",
              display_name: "AI Agent Eksternal via MCP",
              status: "available",
              executable_path: "python.exe",
              version: "MCP JSON-RPC 2.0",
              auth_status: "not_applicable",
              capabilities: {
                supports_connect: true,
                supports_launch: false,
                supports_tool_calling: true,
                supports_streaming: true,
                supports_interrupt: false,
                supports_resume: true,
                requires_special_config: true,
                config_notes: "",
              },
              notes: "Siap dihubungkan",
              limitations: [],
            },
            {
              agent_id: "claude_code",
              display_name: "Claude Code CLI",
              status: "installed_unauthenticated",
              executable_path: "C:/bin/claude.exe",
              version: "2.1.328",
              auth_status: "unauthenticated",
              capabilities: {
                supports_connect: true,
                supports_launch: true,
                supports_tool_calling: true,
                supports_streaming: true,
                supports_interrupt: true,
                supports_resume: true,
                requires_special_config: true,
                config_notes: "",
              },
              notes: "Belum login",
              limitations: ["Jalankan claude auth login"],
            },
          ],
        });
      }
      if (url.includes("/api/sessions") && init?.method === "POST") {
        return mockJsonResponse({
          session: {
            id: "sess_new",
            project_id: "proj_1",
            status: "waiting_agent",
            mode: "connect",
            agent_id: "mcp_generic",
            current_topic: "ide_dan_tujuan",
            current_stage: "Discovery",
            questions_asked_count: 0,
            questions_answered_count: 0,
            summary_checkpoint: "",
            created_at: "2026-12-06T00:00:00Z",
            updated_at: "2026-12-06T00:00:00Z",
          },
        });
      }
      if (url.includes("/api/agents/connect")) {
        return mockJsonResponse({
          session_id: "sess_new",
          connection: {
            id: "c1",
            session_id: "sess_new",
            agent_id: "mcp_generic",
            mode: "connect",
            status: "pending",
            transport: "mcp-http-and-stdio",
            last_heartbeat_at: null,
            last_error: null,
            updated_at: "2026-12-06T00:00:00Z",
          },
          setup: {
            agent_id: "mcp_generic",
            http_endpoint: "http://127.0.0.1:8765/api/bridge/mcp",
            mcp_http_config_json: '{"mcpServers":{"web-plan-studio":{}}}',
            mcp_stdio_config_json: '{"mcpServers":{}}',
            claude_cli_command: "claude mcp add ...",
            kickoff_prompt: "Mulai sesi perencanaan...",
            steps: ["Salin konfigurasi MCP"],
          },
        });
      }
      if (url.includes("/api/sessions/sess_new")) {
        return mockJsonResponse({
          session: {
            id: "sess_new",
            project_id: "proj_1",
            status: "waiting_agent",
            mode: "connect",
            agent_id: "mcp_generic",
            current_topic: "ide_dan_tujuan",
            current_stage: "Discovery",
            questions_asked_count: 0,
            questions_answered_count: 0,
            summary_checkpoint: "",
            created_at: "2026-12-06T00:00:00Z",
            updated_at: "2026-12-06T00:00:00Z",
          },
          connection: null,
        });
      }
      return mockJsonResponse({});
    });

    const onSessionUpdated = vi.fn();
    render(
      <AgentSetupPage
        project={sampleProject}
        session={null}
        onSessionUpdated={onSessionUpdated}
        onOpenInterview={vi.fn()}
      />
    );

    const buttons = await screen.findAllByRole("button", { name: /Buat Konfigurasi Koneksi/i });
    await user.click(buttons[0]);
    expect(await screen.findByTestId("connect-setup-result")).toBeInTheDocument();

    await user.click(screen.getByText(/2\. Launch Agent/i));
    const launchBtn = screen.getByRole("button", { name: /^Jalankan Agent$/i });
    expect(launchBtn).toBeDisabled();
  });

  it("displays document conflict banner when PUT returns 409", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/documents")) {
        return mockJsonResponse({
          project_slug: "kopi-baru",
          tier: "Lite",
          groups: [
            {
              group_id: "ide_pengguna",
              title: "1. Ide & Target Pengguna",
              description: "Desc",
              documents: [
                {
                  number: 1,
                  relative_path: "01-project-brief.md",
                  title: "Ringkasan Ide & Tujuan Proyek",
                  plain_desc: "Brief",
                  group_id: "ide_pengguna",
                  group_title: "1. Ide & Target Pengguna",
                  requirement: "Required",
                  exists: true,
                  status: "MENUNGGU PERSETUJUAN",
                  placeholder_count: 0,
                  sha256: "abc",
                  unconfirmed_assumptions_count: 0,
                },
              ],
            },
          ],
          documents: [],
          summary: { required_total: 8, required_approved: 0, awaiting_approval: 1, completion_percent: 0 },
        });
      }
      if (url.includes("/documents/01-project-brief.md") && init?.method === "PUT") {
        return mockJsonResponse(
          {
            detail: {
              message: "File berubah di disk",
              actual_sha256: "def",
              disk_content: "# Versi Disk Baru",
            },
          },
          409
        );
      }
      if (url.includes("/documents/01-project-brief.md")) {
        return mockJsonResponse({
          relative_path: "01-project-brief.md",
          title: "Ringkasan Ide & Tujuan Proyek",
          plain_desc: "Brief",
          status: "MENUNGGU PERSETUJUAN",
          sha256: "abc",
          content: "# Draf Awal",
          placeholder_count: 0,
          placeholder_lines: [],
          classifications: {},
          history: [],
        });
      }
      return mockJsonResponse({});
    });

    render(<DocumentWorkspacePage project={sampleProject} session={null} />);
    await screen.findByText("Draf Awal");
    await user.click(screen.getByRole("button", { name: /Edit Manual/i }));
    await user.click(screen.getByRole("button", { name: /Simpan Perubahan/i }));
    expect(await screen.findByTestId("doc-conflict-banner")).toBeInTheDocument();
  });

  it("blocks handoff creation in UI when readiness is not READY", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/readiness")) {
        return mockJsonResponse({
          project: "kopi-baru",
          state: "BLOCKED",
          tier: "Lite",
          fingerprint: "sha256:" + "a".repeat(64),
          approval_state: "MISSING",
          conditional_state: "NOT_APPLICABLE",
          traceability_state: "NOT_APPLICABLE",
          privacy: {
            declared_mode: "local-only",
            git_available: true,
            repository_found: true,
            tracked_file_count: 0,
            remote_visibility: "UNKNOWN",
          },
          findings: [
            {
              finding_id: "DOC-PLACEHOLDER",
              rule_id: "DOC-PLACEHOLDER",
              severity: "BLOCKER",
              message: "Masih ada placeholder",
              path: "01-project-brief.md",
              acknowledgeable: false,
            },
          ],
        });
      }
      if (url.includes("/handoff/preview")) {
        return mockJsonResponse({
          project: "kopi-baru",
          destination: "handoffs/kopi-baru-handoff",
          full_destination: "C:/repo/handoffs/kopi-baru-handoff",
          readiness: "BLOCKED",
          approval_state: "MISSING",
          fingerprint: null,
          included: [],
          excluded: ["No files selected"],
          confirmation_phrase: "CREATE HANDOFF kopi-baru-handoff",
          findings: [],
        });
      }
      return mockJsonResponse({});
    });

    render(<HandoffPage project={sampleProject} />);
    await screen.findByText(/Paket Siap Coding/i);
    await user.click(screen.getByRole("button", { name: /Lihat Pratinjau Isi Paket/i }));
    await waitFor(() => {
      expect(screen.getByTestId("handoff-preview")).toBeInTheDocument();
    });
    expect(
      screen.getByText(/Pembuatan paket handoff dinonaktifkan/i)
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Buat Paket Handoff Terverifikasi/i })
    ).not.toBeInTheDocument();
  });

  it("supports CreateProjectPage tier recommendation, preview, and project creation", async () => {
    const user = userEvent.setup();
    const onCreated = vi.fn();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/recommend-tier")) {
        return mockJsonResponse({
          recommended_tier: "Lite",
          title: "Cepat & Ringkas (Lite)",
          reason_plain: "Cocok untuk website profil usaha tanpa login.",
          document_count: 8,
          highlights: ["Hanya 8 dokumen inti"],
        });
      }
      if (url.includes("/init-preview")) {
        return mockJsonResponse({
          slug: "kue-manis",
          tier: "Lite",
          destination: "projects/kue-manis",
          file_count: 20,
          required: ["01-project-brief.md"],
          optional: [],
          conditional: [],
          not_applicable: [],
          confirmation_phrase: "CREATE kue-manis",
        });
      }
      if (url.endsWith("/api/projects")) {
        return mockJsonResponse({
          project: { ...sampleProject, slug: "kue-manis", display_name: "Kue Manis" },
          session: {
            id: "sess_kue",
            project_id: "proj_1",
            status: "waiting_agent",
            mode: "connect",
            agent_id: null,
            current_topic: "ide_dan_tujuan",
            current_stage: "Discovery",
            questions_asked_count: 0,
            questions_answered_count: 0,
            summary_checkpoint: "",
            created_at: "2026-12-06T00:00:00Z",
            updated_at: "2026-12-06T00:00:00Z",
          },
        });
      }
      return mockJsonResponse({});
    });

    render(<CreateProjectPage onCreated={onCreated} onCancel={vi.fn()} />);
    await user.type(screen.getByLabelText(/Apa nama website/i), "Kue Manis");
    await user.type(screen.getByLabelText(/Ceritakan ide aplikasi/i), "Website katalog kue dengan WhatsApp");
    await user.click(screen.getByRole("button", { name: /Minta Rekomendasi Skala Paket/i }));
    expect(await screen.findByText(/Rekomendasi: Cepat & Ringkas/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Periksa Rencana Folder Proyek/i }));
    expect(await screen.findByTestId("init-preview-panel")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Buat Proyek Sekarang/i }));
    await waitFor(() => expect(onCreated).toHaveBeenCalled());
  });

  it("handles InterviewRoomPage pause, resume, stop controls and thinking indicator", async () => {
    const user = userEvent.setup();
    let currentStatus: SessionInfo["status"] = "active";
    const baseSession: SessionInfo = {
      id: "sess_ctrl",
      project_id: "proj_1",
      status: "active",
      mode: "connect",
      agent_id: "mcp_generic",
      current_topic: "ide_dan_tujuan",
      current_stage: "Discovery",
      questions_asked_count: 0,
      questions_answered_count: 0,
      summary_checkpoint: "",
      created_at: "2026-12-06T00:00:00Z",
      updated_at: "2026-12-06T00:00:00Z",
    };

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/pause")) currentStatus = "paused";
      if (url.endsWith("/resume")) currentStatus = "active";
      if (url.endsWith("/stop")) currentStatus = "stopped";
      if (url.includes("/api/sessions/sess_ctrl")) {
        return mockJsonResponse({
          session: { ...baseSession, status: currentStatus },
          project: sampleProject,
          active_question: null,
          qa_history: [],
          events: [],
          connection: {
            id: "c1",
            session_id: "sess_ctrl",
            agent_id: "mcp_generic",
            mode: "connect",
            status: "connected",
            transport: "mcp-http",
            last_heartbeat_at: null,
            last_error: null,
            updated_at: "2026-12-06T00:00:00Z",
          },
          executions: [],
          progress: {
            topics: [],
            current_topic_index: 0,
            total_topics: 8,
            questions_asked: 0,
            questions_answered: 0,
            needs_summary_checkpoint: false,
            percent: 12,
          },
        });
      }
      return mockJsonResponse({});
    });

    render(
      <InterviewRoomPage
        project={sampleProject}
        session={baseSession}
        onGoToAgentSetup={vi.fn()}
        onGoToDocuments={vi.fn()}
      />
    );

    expect(await screen.findByText(/AI agent sedang berpikir/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /^Jeda$/i }));
    expect(await screen.findByText(/Sesi wawancara sedang/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^Lanjutkan$/i }));
    expect(await screen.findByText(/AI agent sedang berpikir/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /^Hentikan$/i }));
    expect(await screen.findByText(/Sesi wawancara telah dihentikan/i)).toBeInTheDocument();
  });

  it("allows human decision review and project fingerprint approval on ReviewApprovalPage", async () => {
    const user = userEvent.setup();
    let approvedDec = false;
    let approvedFp = false;

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/decisions/dec_1/review")) {
        approvedDec = true;
        return mockJsonResponse({ decision: { id: "dec_1", lifecycle_state: "APPROVED" } });
      }
      if (url.endsWith("/approve")) {
        approvedFp = true;
        return mockJsonResponse({ approved: true, fingerprint: "sha256:" + "a".repeat(64), file_count: 10 });
      }
      if (url.includes("/review")) {
        return mockJsonResponse({
          change_review: {
            approval_state: approvedFp ? "CURRENT" : "MISSING",
            baseline_available: false,
            modified: [],
            added: [],
            deleted: [],
            impacts: [],
            findings: [],
          },
          decisions: [
            {
              id: "dec_1",
              project_id: "proj_1",
              session_id: "sess_1",
              decision_code: "DEC-001",
              topic: "Tema Warna",
              proposal: "Hangat Alabaster",
              rationale: "Kontras tinggi",
              impact: "08-design-system.md",
              affected_documents: ["08-design-system.md"],
              info_status: approvedDec ? "confirmed" : "proposed",
              lifecycle_state: approvedDec ? "APPROVED" : "PROPOSED",
              approved_by: approvedDec ? "Pemilik Proyek" : null,
              approval_note: null,
              created_at: "2026-12-06T00:00:00Z",
              updated_at: "2026-12-06T00:00:00Z",
            },
          ],
          assumptions: [
            {
              relative_path: "01-project-brief.md",
              line: 12,
              tag: "ASUMSI",
              text: "[ASUMSI] Mayoritas pengunjung lewat HP.",
            },
          ],
          conditional: { state: "NOT_APPLICABLE", api_required: null, declaration: null },
          approval_details: {
            approval_state: approvedFp ? "CURRENT" : "MISSING",
            message: "Approval",
            fingerprint: "sha256:" + "a".repeat(64),
            file_count: 10,
          },
        });
      }
      return mockJsonResponse({});
    });

    render(<ReviewApprovalPage project={sampleProject} />);
    expect(await screen.findByText(/Tema Warna/i)).toBeInTheDocument();
    expect(screen.getByText(/Mayoritas pengunjung lewat HP/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Setujui Keputusan/i }));
    await waitFor(() => expect(approvedDec).toBe(true));

    await user.click(screen.getByRole("button", { name: /Setujui Kondisi Proyek Saat Ini/i }));
    await waitFor(() => expect(approvedFp).toBe(true));
  });

  it("renders ProjectOverviewPage KPI progressbar, incomplete/approved lists, and quick actions", async () => {
    const user = userEvent.setup();
    const onNavigate = vi.fn();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/overview")) {
        return mockJsonResponse({
          summary: {
            required_total: 8,
            required_approved: 3,
            awaiting_approval: 2,
            completion_percent: 38,
          },
          completed_documents: [
            {
              number: 1,
              relative_path: "01-project-brief.md",
              title: "Ringkasan Ide & Tujuan Proyek",
              plain_desc: "Brief",
              group_id: "ide",
              group_title: "Ide",
              requirement: "Required",
              exists: true,
              status: "DISETUJUI",
              placeholder_count: 0,
              sha256: "abc",
              unconfirmed_assumptions_count: 0,
            },
          ],
          incomplete_documents: [
            {
              number: 2,
              relative_path: "02-prd.md",
              title: "Daftar Fitur & Kebutuhan",
              plain_desc: "PRD",
              group_id: "fitur",
              group_title: "Fitur",
              requirement: "Required",
              exists: true,
              status: "MENUNGGU PERSETUJUAN",
              placeholder_count: 2,
              sha256: "def",
              unconfirmed_assumptions_count: 1,
            },
          ],
          pending_decisions: [],
          readiness: {
            project: "kopi-baru",
            state: "NOT_READY",
            tier: "Lite",
            fingerprint: "sha256:" + "a".repeat(64),
            approval_state: "MISSING",
            conditional_state: "NOT_APPLICABLE",
            traceability_state: "NOT_APPLICABLE",
            privacy: {
              declared_mode: "local-only",
              git_available: true,
              repository_found: true,
              tracked_file_count: 0,
              remote_visibility: "UNKNOWN",
            },
            findings: [],
          },
        });
      }
      return mockJsonResponse({});
    });

    render(<ProjectOverviewPage project={sampleProject} onNavigate={onNavigate} />);
    expect(await screen.findByText("38%")).toBeInTheDocument();
    const pb = screen.getByRole("progressbar", { name: /Progres dokumen wajib/i });
    expect(pb).toHaveAttribute("aria-valuenow", "38");
    expect(screen.getByText("Daftar Fitur & Kebutuhan")).toBeInTheDocument();
    expect(screen.getByText("Ringkasan Ide & Tujuan Proyek")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Tinjau Sekarang/i }));
    expect(onNavigate).toHaveBeenCalledWith("review");
  });

  it("supports WAI-ARIA keyboard tab switching on AgentSetupPage", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      if (String(input).endsWith("/api/agents")) {
        return mockJsonResponse({ agents: [] });
      }
      return mockJsonResponse({});
    });

    render(
      <AgentSetupPage
        project={sampleProject}
        session={null}
        onSessionUpdated={vi.fn()}
        onOpenInterview={vi.fn()}
      />
    );

    const connectTab = await screen.findByRole("tab", { name: /1\. Connect Existing Agent/i });
    const launchTab = screen.getByRole("tab", { name: /2\. Launch Agent/i });
    expect(connectTab).toHaveAttribute("aria-selected", "true");
    expect(launchTab).toHaveAttribute("aria-selected", "false");

    connectTab.focus();
    await user.keyboard("{ArrowRight}");
    expect(launchTab).toHaveAttribute("aria-selected", "true");
    expect(connectTab).toHaveAttribute("aria-selected", "false");
  });

  it("uploads, displays, switches scope, and deletes files in ReferencesPage", async () => {
    const user = userEvent.setup();
    let items = [
      {
        filename: "inspirasi-awal.png",
        scope: "global" as const,
        project_slug: null,
        relative_path: "references/inspirasi-awal.png",
        size_bytes: 20480,
        mime_type: "image/png",
        is_image: true,
        modified_at: "2026-12-07T00:00:00Z",
        preview_url: "/api/references/file/global/inspirasi-awal.png",
      },
    ];

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/api/references/upload") && init?.method === "POST") {
        const added = {
          filename: "contoh-baru.png",
          scope: "global" as const,
          project_slug: null,
          relative_path: "references/contoh-baru.png",
          size_bytes: 1200,
          mime_type: "image/png",
          is_image: true,
          modified_at: "2026-12-07T00:05:00Z",
          preview_url: "/api/references/file/global/contoh-baru.png",
        };
        items = [added, ...items];
        return mockJsonResponse({ item: added });
      }
      if (url.includes("/api/references/file/global/") && init?.method === "DELETE") {
        items = items.filter((i) => i.filename !== "inspirasi-awal.png");
        return mockJsonResponse({ deleted: true, filename: "inspirasi-awal.png", scope: "global" });
      }
      if (url.includes("/api/references?")) {
        const isProject = url.includes("scope=project");
        return mockJsonResponse({
          scope: isProject ? "project" : "global",
          project_slug: isProject ? "kopi-baru" : null,
          folder_relative: isProject ? "projects/kopi-baru/references/" : "references/",
          folder_path: isProject ? "C:/repo/projects/kopi-baru/references" : "C:/repo/references",
          items: isProject ? [] : items,
          allowed_extensions: [".gif", ".jpeg", ".jpg", ".pdf", ".png", ".webp"],
          max_upload_bytes: 10 * 1024 * 1024,
        });
      }
      return mockJsonResponse({});
    });

    render(<ReferencesPage project={sampleProject} session={null} />);

    expect(await screen.findByText("inspirasi-awal.png")).toBeInTheDocument();
    expect(screen.getByTestId("references-folder-badge")).toHaveTextContent("references/");

    // Upload a PNG file
    const fileInput = screen.getByLabelText(/Pilih file referensi gambar atau PDF/i);
    const mockFile = new File([new Uint8Array([137, 80, 78, 71])], "contoh-baru.png", {
      type: "image/png",
    });
    await user.upload(fileInput, mockFile);
    expect(await screen.findByText("contoh-baru.png")).toBeInTheDocument();

    // Two-step delete confirmation
    await user.click(screen.getByRole("button", { name: /Hapus inspirasi-awal\.png/i }));
    await user.click(screen.getByRole("button", { name: /Yakin Hapus\?/i }));
    await waitFor(() => {
      expect(screen.queryByText("inspirasi-awal.png")).not.toBeInTheDocument();
    });

    // Switch scope tab to project references folder
    await user.click(screen.getByRole("tab", { name: /Khusus Proyek: Kopi Baru/i }));
    expect(await screen.findByTestId("references-folder-badge")).toHaveTextContent(
      "projects/kopi-baru/references/"
    );
  });

  it("edits and saves per-image notes in ReferencesPage", async () => {
    const user = userEvent.setup();
    let savedNote = { liked: "", avoid: "", notes: "", updated_at: "" };

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/note") && init?.method === "PUT") {
        const parsed = JSON.parse(String(init.body));
        savedNote = {
          liked: parsed.liked,
          avoid: parsed.avoid,
          notes: parsed.notes,
          updated_at: "2026-12-07T01:00:00Z",
        };
        return mockJsonResponse({ filename: "hero.png", scope: "global", project_slug: null, note: savedNote });
      }
      if (url.includes("/api/references?")) {
        return mockJsonResponse({
          scope: "global",
          project_slug: null,
          folder_relative: "references/",
          folder_path: "C:/repo/references",
          items: [
            {
              filename: "hero.png",
              scope: "global",
              project_slug: null,
              relative_path: "references/hero.png",
              size_bytes: 10240,
              mime_type: "image/png",
              is_image: true,
              modified_at: "2026-12-07T00:00:00Z",
              preview_url: "/api/references/file/global/hero.png",
              note: savedNote,
            },
          ],
          allowed_extensions: [".png"],
          max_upload_bytes: 10 * 1024 * 1024,
        });
      }
      return mockJsonResponse({});
    });

    render(<ReferencesPage project={sampleProject} session={null} />);
    await screen.findByText("hero.png");

    await user.click(screen.getByRole("button", { name: /Tambah Catatan/i }));
    await user.type(screen.getByLabelText(/Bagian yang disukai/i), "Warna hangat");
    await user.type(screen.getByLabelText(/Yang tidak perlu ditiru/i), "Animasi ramai");
    await user.click(screen.getByRole("button", { name: /Simpan Catatan/i }));

    expect(await screen.findByTestId("ref-note-summary-hero.png")).toHaveTextContent("Warna hangat");
    expect(screen.getByTestId("ref-note-summary-hero.png")).toHaveTextContent("Animasi ramai");
  });

  it("renders GlobalContextPage tabs, toggles preferences, and saves to Markdown", async () => {
    const user = userEvent.setup();
    let isConfigured = false;
    let checkedState = false;

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.includes("/api/global-context/01-working-preferences.md") && init?.method === "PUT") {
        isConfigured = true;
        checkedState = true;
        return mockJsonResponse({
          item: {
            filename: "01-working-preferences.md",
            title: "Preferensi Cara Kerja",
            short_label: "Cara Kerja",
            description: "Gaya kerja AI",
            editable: true,
            relative_path: "00-global-context/01-working-preferences.md",
            sha256: "abc",
            content: "**Status:** `DISETUJUI`",
            status: "DISETUJUI",
            configured: true,
            checked_count: 1,
            filled_fields_count: 0,
            sections: [
              {
                id: "sec-1",
                title: "1. Pengalaman menggunakan AI coding",
                helper: "Pilih satu:",
                checkboxes: [
                  { line: 8, label: "Baru pertama kali", checked: true, is_other: false, other_value: "" },
                ],
                fields: [],
              },
            ],
          },
        });
      }
      if (url.endsWith("/api/global-context")) {
        return mockJsonResponse({
          folder_relative: "00-global-context/",
          folder_path: "C:/repo/00-global-context",
          configured_count: isConfigured ? 1 : 0,
          editable_total: 3,
          items: [
            {
              filename: "01-working-preferences.md",
              title: "Preferensi Cara Kerja",
              short_label: "Cara Kerja",
              description: "Gaya kerja AI",
              editable: true,
              relative_path: "00-global-context/01-working-preferences.md",
              sha256: "abc",
              content: "**Status:** `BELUM DIISI`",
              status: isConfigured ? "DISETUJUI" : "BELUM DIISI",
              configured: isConfigured,
              checked_count: checkedState ? 1 : 0,
              filled_fields_count: 0,
              sections: [
                {
                  id: "sec-1",
                  title: "1. Pengalaman menggunakan AI coding",
                  helper: "Pilih satu:",
                  checkboxes: [
                    { line: 8, label: "Baru pertama kali", checked: checkedState, is_other: false, other_value: "" },
                  ],
                  fields: [],
                },
              ],
            },
          ],
        });
      }
      return mockJsonResponse({});
    });

    render(<GlobalContextPage />);
    expect(await screen.findByTestId("global-context-progress")).toHaveTextContent("0/3 Terisi");

    await user.click(screen.getByLabelText(/Baru pertama kali/i));
    const saveButtons = screen.getAllByRole("button", { name: /Simpan Preferensi/i });
    await user.click(saveButtons[0]);

    expect(await screen.findByTestId("global-context-progress")).toHaveTextContent("1/3 Terisi");
  });

  it("shows ZIP download button and 1-click kickoff prompt on HandoffPage when handoff exists", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/readiness")) {
        return mockJsonResponse({
          project: "kopi-baru",
          state: "READY",
          tier: "Lite",
          fingerprint: "sha256:" + "a".repeat(64),
          approval_state: "CURRENT",
          conditional_state: "NOT_APPLICABLE",
          traceability_state: "PASS",
          privacy: {
            declared_mode: "local-only",
            git_available: true,
            repository_found: true,
            tracked_file_count: 0,
            remote_visibility: "UNKNOWN",
          },
          findings: [],
        });
      }
      if (url.includes("/handoff/kickoff-prompt")) {
        return mockJsonResponse({
          project: "kopi-baru",
          display_name: "Kopi Baru",
          tier: "Lite",
          destination_name: "kopi-baru-handoff",
          handoff_exists: true,
          has_handoff_doc: true,
          prompt: "Halo! Silakan baca 17-coding-handoff.md untuk proyek Kopi Baru.",
        });
      }
      return mockJsonResponse({});
    });

    render(<HandoffPage project={sampleProject} />);
    expect(await screen.findByTestId("handoff-download-zip")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Lihat Isi Prompt/i }));
    expect(screen.getByText(/Silakan baca 17-coding-handoff\.md/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Salin Prompt Coding/i }));
    expect(await screen.findByText(/Prompt kickoff coding tersalin/i)).toBeInTheDocument();
  });

  it("renders ExamplesPage and GlossaryModal search cleanly", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/api/examples")) {
        return mockJsonResponse({
          examples: [
            {
              slug: "kopi-senja",
              display_name: "Kopi Senja",
              tier: "Lite",
              summary: "Website kedai kopi lokal",
              documents: ["01-project-brief.md"],
            },
          ],
        });
      }
      if (url.includes("/api/examples/kopi-senja/01-project-brief.md")) {
        return mockJsonResponse({
          example_slug: "kopi-senja",
          doc_name: "01-project-brief.md",
          content: "# Project Brief Kopi Senja\nKedai kopi hangat.",
        });
      }
      if (url.endsWith("/api/glossary")) {
        return mockJsonResponse({
          items: [
            { term: "MVP", definition: "Versi paling ringkas dengan fitur inti." },
            { term: "Handoff", definition: "Paket spesifikasi siap coding." },
          ],
        });
      }
      return mockJsonResponse({});
    });

    render(<ExamplesPage />);
    expect(await screen.findByText(/Project Brief Kopi Senja/i)).toBeInTheDocument();

    const onClose = vi.fn();
    render(<GlossaryModal open={true} onClose={onClose} />);
    expect(await screen.findByText(/Versi paling ringkas/i)).toBeInTheDocument();
    await user.type(screen.getByPlaceholderText(/Contoh: Tier, MVP/i), "Handoff");
    expect(screen.getByText(/Paket spesifikasi siap coding/i)).toBeInTheDocument();
  });

  it("protects unsaved edits and supports snapshot diff/restore in DocumentWorkspacePage", async () => {
    const user = userEvent.setup();
    let restored = false;
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/documents")) {
        return mockJsonResponse({
          project_slug: "kopi-baru",
          tier: "Lite",
          groups: [
            {
              group_id: "ide_pengguna",
              title: "1. Ide & Target Pengguna",
              description: "Desc",
              documents: [
                {
                  number: 1,
                  relative_path: "01-project-brief.md",
                  title: "Ringkasan Ide",
                  plain_desc: "Brief",
                  group_id: "ide_pengguna",
                  group_title: "1. Ide & Target Pengguna",
                  requirement: "Required",
                  exists: true,
                  status: "MENUNGGU PERSETUJUAN",
                  placeholder_count: 0,
                  sha256: "abc",
                  unconfirmed_assumptions_count: 0,
                },
                {
                  number: 3,
                  relative_path: "03-user-personas.md",
                  title: "Profil Pengguna",
                  plain_desc: "Persona",
                  group_id: "ide_pengguna",
                  group_title: "1. Ide & Target Pengguna",
                  requirement: "Required",
                  exists: true,
                  status: "BELUM DIISI",
                  placeholder_count: 1,
                  sha256: "xyz",
                  unconfirmed_assumptions_count: 0,
                },
              ],
            },
          ],
          documents: [],
          summary: { required_total: 8, required_approved: 0, awaiting_approval: 1, completion_percent: 0 },
        });
      }
      if (url.includes("/snapshots/snap_1/restore") && init?.method === "POST") {
        restored = true;
        return mockJsonResponse({ restored: true, snapshot_id: "snap_1" });
      }
      if (url.includes("/snapshots/snap_1")) {
        return mockJsonResponse({
          snapshot: {
            id: "snap_1",
            relative_path: "01-project-brief.md",
            sha256: "old",
            status: "SEDANG DIBAHAS",
            summary: "Versi Lama",
            actor: "user",
            content: "# Versi Lama",
            created_at: "2026-12-06T00:00:00Z",
          },
          diff: "-# Versi Baru\n+# Versi Lama",
          has_diff: true,
        });
      }
      if (url.includes("/documents/01-project-brief.md")) {
        return mockJsonResponse({
          relative_path: "01-project-brief.md",
          title: "Ringkasan Ide",
          plain_desc: "Brief",
          status: "MENUNGGU PERSETUJUAN",
          sha256: "abc",
          content: restored ? "# Versi Lama" : "# Versi Baru",
          placeholder_count: 0,
          placeholder_lines: [],
          classifications: {},
          history: [
            {
              id: "snap_1",
              sha256: "old",
              status: "SEDANG DIBAHAS",
              summary: "Versi Lama",
              actor: "user",
              created_at: "2026-12-06T00:00:00Z",
            },
          ],
        });
      }
      return mockJsonResponse({});
    });

    render(<DocumentWorkspacePage project={sampleProject} session={null} />);
    await screen.findByText("Versi Baru");

    // History diff & restore
    await user.click(screen.getByRole("button", { name: /Riwayat \(1\)/i }));
    await user.click(screen.getByRole("button", { name: /Lihat Diff/i }));
    expect(await screen.findByText(/\+# Versi Lama/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Pulihkan/i }));
    await waitFor(() => expect(restored).toBe(true));

    // Unsaved changes guard when switching document
    await user.click(screen.getByRole("button", { name: /Edit Manual/i }));
    await user.type(screen.getByLabelText(/Editor isi dokumen/i), " tambahan");
    await user.click(screen.getByRole("button", { name: /Profil Pengguna/i }));
    expect(await screen.findByTestId("unsaved-guard-banner")).toBeInTheDocument();
  });

  it("shows document approval queue, conditional approval, and traceability in ReviewApprovalPage", async () => {
    const user = userEvent.setup();
    const onOpenDoc = vi.fn();
    let conditionalApproved = false;

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.includes("/approve-conditional")) {
        conditionalApproved = true;
        return mockJsonResponse({ approved: true });
      }
      if (url.includes("/traceability")) {
        return mockJsonResponse({
          state: "PASS",
          nodes: [{ node_id: "GOAL-01", kind: "goal", path: "01-project-brief.md" }],
          edges: [],
          findings: [],
        });
      }
      if (url.includes("/review")) {
        return mockJsonResponse({
          change_review: {
            approval_state: "MISSING",
            baseline_available: false,
            modified: [],
            added: [],
            deleted: [],
            impacts: [],
            findings: [],
          },
          decisions: [],
          assumptions: [
            { relative_path: "01-project-brief.md", line: 9, tag: "ASUMSI", text: "[ASUMSI] Fokus mobile" },
          ],
          documents: [
            {
              number: 1,
              relative_path: "01-project-brief.md",
              title: "Ringkasan Ide",
              plain_desc: "Brief",
              group_id: "ide",
              group_title: "Ide",
              requirement: "Required",
              exists: true,
              status: "MENUNGGU PERSETUJUAN",
              placeholder_count: 0,
              sha256: "abc",
              unconfirmed_assumptions_count: 0,
            },
          ],
          conditional: {
            state: conditionalApproved ? "APPROVED" : "PENDING",
            api_required: false,
            declaration: { decision_id: "DEC-002" },
          },
          approval_details: {
            approval_state: "MISSING",
            message: "Belum disetujui",
            fingerprint: "sha256:" + "b".repeat(64),
            file_count: 10,
          },
        });
      }
      return mockJsonResponse({});
    });

    render(<ReviewApprovalPage project={sampleProject} onOpenDocument={onOpenDoc} />);
    expect(await screen.findByTestId("review-document-queue")).toBeInTheDocument();
    expect(screen.getByTestId("conditional-approval-panel")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Setujui Keputusan Kondisional/i }));
    await waitFor(() => expect(conditionalApproved).toBe(true));

    await user.click(screen.getByRole("button", { name: /Buka & Perbaiki/i }));
    expect(onOpenDoc).toHaveBeenCalledWith("01-project-brief.md");

    await user.click(screen.getByRole("button", { name: /Lihat Peta Keterlacakan/i }));
    expect(await screen.findByText("GOAL-01")).toBeInTheDocument();
  });

  it("renders DesignSystemPreview swatches, StructuredDocEditor checkboxes, and TraceabilityGraph orphans", async () => {
    const user = userEvent.setup();

    render(
      <DesignSystemPreview content={"- Primary: `#0F6B63`\n- Surface: `#F7F5F0`\n- Font: Plus Jakarta Sans"} />
    );
    expect(screen.getByTestId("design-system-preview")).toBeInTheDocument();
    expect(screen.getByText("#0F6B63")).toBeInTheDocument();
    expect(screen.getByText(/Plus Jakarta Sans/i)).toBeInTheDocument();

    let updatedMd = "";
    render(
      <StructuredDocEditor
        content={"## Tujuan\n- [ ] Profil usaha\n- [x] Kontak WhatsApp\nJawaban: ..."}
        onChange={(v) => {
          updatedMd = v;
        }}
      />
    );
    expect(screen.getByTestId("structured-doc-editor")).toBeInTheDocument();
    await user.click(screen.getByLabelText(/Profil usaha/i));
    expect(updatedMd).toContain("- [x] Profil usaha");

    const onOpen = vi.fn();
    render(
      <TraceabilityGraph
        nodes={[
          { node_id: "GOAL-01", kind: "goal", path: "01-project-brief.md" },
          { node_id: "FEAT-01", kind: "feature", path: "02-product-requirements.md" },
          { node_id: "PAGE-99", kind: "page", path: "07-page-specification.md" },
        ]}
        edges={[{ from: "GOAL-01", to: "FEAT-01" }]}
        onOpenDocument={onOpen}
      />
    );
    expect(screen.getByTestId("traceability-visual-graph")).toBeInTheDocument();
    expect(screen.getByText(/1 elemen belum terhubung/i)).toBeInTheDocument();
    await user.click(screen.getByText("PAGE-99"));
    expect(onOpen).toHaveBeenCalledWith("07-page-specification.md");
  });
});
