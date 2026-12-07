import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowRight,
  Bot,
  Check,
  CheckCircle2,
  ClipboardList,
  Copy,
  FileCode2,
  Play,
  Plug,
  Plus,
  RefreshCw,
  Square,
  Upload,
  Wifi,
} from "lucide-react";
import { studioApi } from "../api/client";
import {
  AgentConnection,
  AgentDetection,
  IdeGuide,
  ProjectSummary,
  SessionInfo,
} from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface AgentSetupPageProps {
  project: ProjectSummary;
  session: SessionInfo | null;
  onSessionUpdated: (session: SessionInfo) => void;
  onOpenInterview: () => void;
}

const MODE_ORDER: Array<"connect" | "launch" | "manual"> = ["connect", "launch", "manual"];

export function AgentSetupPage({
  project,
  session,
  onSessionUpdated,
  onOpenInterview,
}: AgentSetupPageProps) {
  const [agents, setAgents] = useState<AgentDetection[]>([]);
  const [sessionsList, setSessionsList] = useState<SessionInfo[]>([]);
  const [modeTab, setModeTab] = useState<"connect" | "launch" | "manual">("connect");
  const [configTab, setConfigTab] = useState<"http" | "stdio" | "cli">("http");
  const [selectedIdeId, setSelectedIdeId] = useState<string>("antigravity");
  const [selectedAgentId, setSelectedAgentId] = useState<string>("mcp_generic");
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [connection, setConnection] = useState<AgentConnection | null>(null);
  const [connectSetup, setConnectSetup] = useState<{
    http_endpoint: string;
    mcp_http_config_json: string;
    mcp_stdio_config_json: string;
    claude_cli_command: string;
    ide_guides?: IdeGuide[];
    kickoff_prompt: string;
    steps: string[];
  } | null>(null);
  const [launchConfirm, setLaunchConfirm] = useState(false);
  const [mcpTarget, setMcpTarget] = useState<"mcp_json" | "cursor_mcp">("mcp_json");
  const [mcpWritePreview, setMcpWritePreview] = useState<{
    target: string;
    existed?: boolean;
    preview_json?: string;
  } | null>(null);
  const [bridgeDiag, setBridgeDiag] = useState<{
    ok: boolean;
    endpoint: string;
    message: string;
    tool_count: number;
    connection_status: string;
  } | null>(null);
  const [mcpLogs, setMcpLogs] = useState<
    Array<{
      id: number;
      tool: string;
      ok: boolean;
      duration_ms: number;
      transport: string;
      error?: string | null;
      created_at: string;
    }>
  >([]);
  const [webBridgePromptText, setWebBridgePromptText] = useState<string>("");
  const [webBridgeReply, setWebBridgeReply] = useState<string>("");
  const [webBridgeResult, setWebBridgeResult] = useState<Awaited<
    ReturnType<typeof studioApi.webBridgeImport>
  > | null>(null);

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.listAgents();
      setAgents(res.agents);
      try {
        const sessRes = await studioApi.listProjectSessions(project.slug);
        if (Array.isArray(sessRes.sessions)) {
          setSessionsList(sessRes.sessions);
        }
      } catch {
        // Optional helper
      }
      if (session) {
        const snap = await studioApi.getSessionState(session.id);
        setConnection(snap.connection);
        try {
          const logsRes = await studioApi.getMcpLogs(session.id);
          if (Array.isArray(logsRes.calls)) setMcpLogs(logsRes.calls);
        } catch {
          // Non-critical diagnostic
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memeriksa AI agent yang terpasang.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [session?.id, project.slug]);

  // Live SSE listener so connection status updates automatically the moment an agent handshakes
  useEffect(() => {
    if (!session?.id || typeof EventSource === "undefined") return;
    let closed = false;
    const source = new EventSource(`/api/sessions/${encodeURIComponent(session.id)}/events`, {
      withCredentials: true,
    });
    const onUpdate = () => {
      void studioApi
        .getSessionState(session.id)
        .then((snap) => {
          if (closed) return;
          setConnection(snap.connection);
          onSessionUpdated(snap.session);
        })
        .catch(() => {});
    };
    source.addEventListener("agent.status", onUpdate);
    source.addEventListener("session.updated", onUpdate);
    source.addEventListener("question.asked", onUpdate);
    source.addEventListener("mcp.tool_call", () => {
      void studioApi
        .getMcpLogs(session.id)
        .then((res) => {
          if (!closed && Array.isArray(res.calls)) setMcpLogs(res.calls);
        })
        .catch(() => {});
    });
    return () => {
      closed = true;
      source.close();
    };
  }, [session?.id]);

  const ensureSession = async (
    mode: "connect" | "launch" | "manual",
    agentId: string
  ): Promise<SessionInfo> => {
    if (session && session.status !== "stopped") return session;
    const created = await studioApi.createSession(project.slug, mode, agentId);
    onSessionUpdated(created.session);
    return created.session;
  };

  const handleStartNewSession = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const created = await studioApi.createSession(project.slug, "connect", "mcp_generic");
      onSessionUpdated(created.session);
      setConnectSetup(null);
      setConnection(null);
      setSuccess("Sesi wawancara baru dibuat. Siapkan koneksi agent atau mulai Mode Mandiri.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat sesi baru.");
    } finally {
      setActionLoading(false);
    }
  };

  const handlePrepareConnect = async (agentId: string) => {
    try {
      setActionLoading(true);
      setError(null);
      setSuccess(null);
      const activeSession = await ensureSession("connect", agentId);
      const res = await studioApi.prepareConnect(activeSession.id, agentId);
      setConnectSetup(res.setup);
      setConnection(res.connection);
      if (res.setup.ide_guides && res.setup.ide_guides.length > 0) {
        if (agentId === "claude_code") setSelectedIdeId("claude_code");
        else if (agentId === "codex_cli" || agentId === "gemini_cli") setSelectedIdeId("codex_gemini");
        else setSelectedIdeId(res.setup.ide_guides[0].id);
      }
      const snap = await studioApi.getSessionState(activeSession.id);
      onSessionUpdated(snap.session);
      setSuccess("Konfigurasi koneksi siap. Ikuti langkah di bawah lalu lanjut ke Ruang Wawancara.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyiapkan Connect Mode.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleLaunch = async (agentId: string) => {
    if (!launchConfirm) {
      setError("Centang konfirmasi terlebih dahulu sebelum menjalankan agent CLI.");
      return;
    }
    try {
      setActionLoading(true);
      setError(null);
      setSuccess(null);
      const activeSession = await ensureSession("launch", agentId);
      const res = await studioApi.launchAgent(activeSession.id, agentId, true);
      setConnection(res.connection);
      const snap = await studioApi.getSessionState(activeSession.id);
      onSessionUpdated(snap.session);
      setSuccess(`Agent dijalankan (PID ${res.launch.pid}). Masuk ke Ruang Wawancara untuk mulai berbicara.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menjalankan agent.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleStartManual = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("manual", "manual_wizard");
      const res = await studioApi.startManualMode(activeSession.id);
      onSessionUpdated(res.session);
      onOpenInterview();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memulai Mode Mandiri.");
    } finally {
      setActionLoading(false);
    }
  };

  const handlePreviewWriteMcp = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("connect", selectedAgentId);
      const res = await studioApi.writeMcpConfig({
        session_id: activeSession.id,
        target: mcpTarget,
        transport: "http",
        confirmed: false,
      });
      setMcpWritePreview(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat pratinjau file MCP.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleConfirmWriteMcp = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("connect", selectedAgentId);
      const res = await studioApi.writeMcpConfig({
        session_id: activeSession.id,
        target: mcpTarget,
        transport: "http",
        confirmed: true,
      });
      setMcpWritePreview(null);
      setSuccess(`Konfigurasi MCP berhasil ditulis aman ke ${res.target}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menulis file MCP.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleTestBridge = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("connect", selectedAgentId);
      const res = await studioApi.testBridge(activeSession.id);
      setBridgeDiag(res);
      const logs = await studioApi.getMcpLogs(activeSession.id);
      if (Array.isArray(logs.calls)) setMcpLogs(logs.calls);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menjalankan diagnostik bridge.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleLoadWebBridgePrompt = async () => {
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("manual", "web_bridge");
      const res = await studioApi.webBridgePrompt(activeSession.id);
      setWebBridgePromptText(res.prompt);
      setSuccess("Prompt Web Bridge siap disalin ke ChatGPT / Claude / Gemini Web.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat prompt Web Bridge.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleWebBridgeImport = async (apply: boolean) => {
    if (!webBridgeReply.trim()) return;
    try {
      setActionLoading(true);
      setError(null);
      const activeSession = await ensureSession("manual", "web_bridge");
      const res = await studioApi.webBridgeImport(activeSession.id, webBridgeReply, apply);
      setWebBridgeResult(res);
      if (apply) {
        setSuccess(`${res.saved_count} dokumen berhasil diimpor sebagai draf MENUNGGU PERSETUJUAN.`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memproses balasan AI Web.");
    } finally {
      setActionLoading(false);
    }
  };

  const handleStopAgent = async () => {
    if (!session || !connection) return;
    try {
      await studioApi.interruptAgent(connection.agent_id, session.id);
      await load();
      setSuccess("Permintaan hentikan proses agent sudah dikirim.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menghentikan agent.");
    }
  };

  const copyText = async (key: string, text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setSuccess(`${label} berhasil disalin.`);
      window.setTimeout(() => setCopiedKey((cur) => (cur === key ? null : cur)), 2000);
    } catch {
      setError("Browser tidak mengizinkan salin otomatis; blok dan salin teks secara manual.");
    }
  };

  if (loading) {
    return <LoadingState message="Memeriksa AI agent yang tersedia di komputer Anda..." />;
  }

  const connectAgents = agents.filter((a) => a.capabilities.supports_connect);
  const launchAgents = agents.filter((a) => a.capabilities.supports_launch);
  const ideGuides = connectSetup?.ide_guides || [];
  const activeIdeGuide = ideGuides.find((g) => g.id === selectedIdeId) || ideGuides[0] || null;

  const activeConfigText = connectSetup
    ? activeIdeGuide
      ? activeIdeGuide.snippet
      : configTab === "http"
        ? connectSetup.mcp_http_config_json
        : configTab === "stdio"
          ? connectSetup.mcp_stdio_config_json
          : connectSetup.claude_cli_command
    : "";

  const isLiveConnected = connection?.status === "connected" || connection?.status === "running";

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">
            <Bot size={14} aria-hidden="true" />
            Langkah 01 • Koneksi AI Partner
          </span>
          <h1 className="page-title">Pilih Cara Menghubungkan AI Agent</h1>
          <p className="page-subtitle">
            Status di bawah mencerminkan pemeriksaan nyata pada komputer Anda. Tidak punya MCP?
            Gunakan tab <strong>Mode Mandiri</strong> untuk langsung mengisi wawancara terpandu di browser.
          </p>
        </div>
        <div className="row-wrap">
          <button type="button" className="btn btn-sm" onClick={() => void handleStartNewSession()} disabled={actionLoading}>
            <Plus size={14} aria-hidden="true" />
            Sesi Baru
          </button>
          <button type="button" className="btn btn-sm" onClick={load}>
            <RefreshCw size={15} aria-hidden="true" />
            Periksa Ulang Agent
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      {!isLiveConnected && (
        <div className="panel-muted row-between" style={{ borderColor: "var(--accent-border)" }}>
          <div className="stack-xs">
            <strong className="subsection-title">Ingin langsung mulai tanpa atur MCP?</strong>
            <span className="text-secondary">
              Pakai Mode Mandiri untuk menjawab wawancara terpandu langsung di browser — bisa dilanjutkan dengan AI kapan saja.
            </span>
          </div>
          <button
            type="button"
            className="btn btn-primary btn-sm"
            disabled={actionLoading}
            onClick={() => void handleStartManual()}
          >
            <ClipboardList size={14} aria-hidden="true" />
            Langsung Mode Mandiri
            <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>
      )}

      {isLiveConnected && (
        <div className="alert alert-success" role="status" data-testid="live-agent-connected">
          <div className="alert-body">
            <CheckCircle2 size={18} className="alert-icon" aria-hidden="true" />
            <span>
              <strong>AI Agent sudah terhubung secara langsung!</strong> Anda bisa langsung masuk ke
              Ruang Wawancara sekarang.
            </span>
          </div>
          <button type="button" className="btn btn-primary btn-sm" onClick={onOpenInterview}>
            Mulai Wawancara <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>
      )}

      {connection && (
        <div className="panel row-between">
          <div className="stack-xs">
            <strong className="subsection-title">Status Koneksi Sesi Saat Ini</strong>
            <span className="text-muted">
              Agent: {connection.agent_id} • Mode: {connection.mode} • Jalur: {connection.transport}
            </span>
            {connection.last_error && <span className="text-danger">Catatan error: {connection.last_error}</span>}
          </div>
          <div className="row-wrap">
            <StatusBadge status={connection.status} />
            <button type="button" className="btn btn-primary btn-sm" onClick={onOpenInterview}>
              Buka Ruang Wawancara
              <ArrowRight size={14} aria-hidden="true" />
            </button>
          </div>
        </div>
      )}

      {sessionsList.length > 1 && (
        <div className="panel-muted row-between">
          <span className="text-xs">
            Riwayat sesi proyek ini ({sessionsList.length} sesi)
          </span>
          <select
            aria-label="Pilih sesi wawancara"
            className="select"
            style={{ maxWidth: 300 }}
            value={session?.id || ""}
            onChange={(e) => {
              const found = sessionsList.find((s) => s.id === e.target.value);
              if (found) onSessionUpdated(found);
            }}
          >
            {sessionsList.map((s) => (
              <option key={s.id} value={s.id}>
                {s.id} ({s.mode} • {s.status} • {s.questions_answered_count} jawaban)
              </option>
            ))}
          </select>
        </div>
      )}

      <div
        className="split-grid"
        role="tablist"
        aria-label="Pilih mode koneksi AI agent"
        onKeyDown={(e) => {
          const curIdx = MODE_ORDER.indexOf(modeTab);
          if (e.key === "ArrowRight") {
            setModeTab(MODE_ORDER[(curIdx + 1) % MODE_ORDER.length]);
          } else if (e.key === "ArrowLeft") {
            setModeTab(MODE_ORDER[(curIdx - 1 + MODE_ORDER.length) % MODE_ORDER.length]);
          }
        }}
      >
        <button
          id="tab-connect"
          type="button"
          role="tab"
          aria-selected={modeTab === "connect"}
          aria-controls="panel-connect"
          className={`choice-card ${modeTab === "connect" ? "selected" : ""}`}
          onClick={() => setModeTab("connect")}
        >
          <Plug size={20} color="var(--accent-primary)" aria-hidden="true" />
          <div className="stack-xs">
            <strong>1. Connect Existing Agent (Sudah Berjalan)</strong>
            <span className="text-muted">
              Hubungkan Antigravity, Cursor, Claude Code, Codex, atau Gemini CLI lewat konektor MCP.
            </span>
          </div>
        </button>

        <button
          id="tab-launch"
          type="button"
          role="tab"
          aria-selected={modeTab === "launch"}
          aria-controls="panel-launch"
          className={`choice-card ${modeTab === "launch" ? "selected" : ""}`}
          onClick={() => setModeTab("launch")}
        >
          <Play size={20} color="var(--accent-primary)" aria-hidden="true" />
          <div className="stack-xs">
            <strong>2. Launch Agent (Jalankan Otomatis)</strong>
            <span className="text-muted">
              Web Plan Studio menjalankan agent CLI yang terpasang secara aman di latar belakang.
            </span>
          </div>
        </button>

        <button
          id="tab-manual"
          type="button"
          role="tab"
          aria-selected={modeTab === "manual"}
          aria-controls="panel-manual"
          className={`choice-card ${modeTab === "manual" ? "selected" : ""}`}
          onClick={() => setModeTab("manual")}
        >
          <ClipboardList size={20} color="var(--accent-primary)" aria-hidden="true" />
          <div className="stack-xs">
            <strong>3. Mode Mandiri (Tanpa MCP)</strong>
            <span className="text-muted">
              Langsung jawab pertanyaan terpandu di browser tanpa perlu mengatur konfigurasi MCP apa pun.
            </span>
          </div>
        </button>
      </div>

      {modeTab === "connect" && (
        <section
          id="panel-connect"
          role="tabpanel"
          aria-labelledby="tab-connect"
          className="panel stack-md"
        >
          <h2 className="section-title">Connect Existing Agent (Jalur MCP)</h2>
          <div className="split-grid">
            {connectAgents.map((agent) => (
              <div
                key={agent.agent_id}
                className={`panel-muted stack-sm ${selectedAgentId === agent.agent_id ? "panel-interactive" : ""}`}
              >
                <div className="row-between">
                  <strong className="subsection-title">{agent.display_name}</strong>
                  <StatusBadge status={agent.status} />
                </div>
                <p className="text-secondary">{agent.notes}</p>
                <div>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={actionLoading}
                    onClick={() => {
                      setSelectedAgentId(agent.agent_id);
                      void handlePrepareConnect(agent.agent_id);
                    }}
                  >
                    Buat Konfigurasi Koneksi
                  </button>
                </div>
              </div>
            ))}
          </div>

          {connectSetup && (
            <div className="stack-md" data-testid="connect-setup-result">
              <div className="panel-muted stack-sm">
                <strong className="subsection-title">Langkah Sederhana Menghubungkan Agent</strong>
                <ol className="compact-list">
                  {connectSetup.steps.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ol>
              </div>

              <div className="stack-sm">
                <div className="row-between">
                  {ideGuides.length > 0 ? (
                    <div className="tablist-bar" role="tablist" aria-label="Panduan per aplikasi AI IDE">
                      {ideGuides.map((guide) => (
                        <button
                          key={guide.id}
                          type="button"
                          role="tab"
                          aria-selected={activeIdeGuide?.id === guide.id}
                          className="tab-btn"
                          onClick={() => setSelectedIdeId(guide.id)}
                        >
                          {guide.name}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <div className="tablist-bar" role="tablist" aria-label="Format konfigurasi MCP">
                      <button
                        type="button"
                        role="tab"
                        aria-selected={configTab === "http"}
                        className="tab-btn"
                        onClick={() => setConfigTab("http")}
                      >
                        MCP HTTP (Direkomendasikan)
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={configTab === "stdio"}
                        className="tab-btn"
                        onClick={() => setConfigTab("stdio")}
                      >
                        MCP Stdio Bridge
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={configTab === "cli"}
                        className="tab-btn"
                        onClick={() => setConfigTab("cli")}
                      >
                        Perintah Claude CLI
                      </button>
                    </div>
                  )}
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText("cfg", activeConfigText, "Konfigurasi MCP")}
                  >
                    {copiedKey === "cfg" ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
                    {copiedKey === "cfg" ? "Tersalin" : "Salin Konfigurasi"}
                  </button>
                </div>

                {activeIdeGuide && (
                  <div className="panel-muted stack-xs">
                    <span className="text-xs">
                      <strong>Lokasi pengaturan:</strong>{" "}
                      <code className="mono-text">{activeIdeGuide.config_path}</code>
                    </span>
                    <span className="text-secondary">{activeIdeGuide.tip}</span>
                  </div>
                )}

                <pre className="code-block">{activeConfigText}</pre>
              </div>

              <div className="field-group">
                <div className="row-between">
                  <span className="field-label">Pesan Pembuka untuk Dikirim ke Agent Anda</span>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText("prompt", connectSetup.kickoff_prompt, "Pesan pembuka")}
                  >
                    {copiedKey === "prompt" ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
                    {copiedKey === "prompt" ? "Tersalin" : "Salin Pesan Pembuka"}
                  </button>
                </div>
                <pre className="code-block">{connectSetup.kickoff_prompt}</pre>
              </div>

              <div className="row-wrap">
                <button type="button" className="btn btn-primary" onClick={onOpenInterview}>
                  Masuk ke Ruang Wawancara
                  <ArrowRight size={15} aria-hidden="true" />
                </button>
              </div>
            </div>
          )}

          <details className="quiet-disclosure" data-testid="mcp-auto-write-panel">
            <summary>
              <span className="row-wrap">
                <FileCode2 size={15} color="var(--accent-primary)" aria-hidden="true" />
                <span>Pengaturan Lanjutan: Pasang File MCP, Diagnostik &amp; Log ({mcpLogs.length})</span>
              </span>
              <span className="text-xs">Developer</span>
            </summary>
            <div className="quiet-disclosure-body stack-sm">
              <div className="row-between">
                <span className="text-secondary">
                  Gabungkan konfigurasi <code className="mono-text">web-plan-studio</code> secara otomatis atau uji koneksi bridge.
                </span>
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={actionLoading}
                  onClick={() => void handleTestBridge()}
                >
                  <Wifi size={14} aria-hidden="true" /> Tes Koneksi Bridge
                </button>
              </div>
              <div className="row-wrap">
                <select
                  aria-label="Target file konfigurasi MCP"
                  className="select"
                  style={{ maxWidth: 260 }}
                  value={mcpTarget}
                  onChange={(e) => {
                    setMcpTarget(e.target.value as "mcp_json" | "cursor_mcp");
                    setMcpWritePreview(null);
                  }}
                >
                  <option value="mcp_json">.mcp.json (Claude Code / Umum)</option>
                  <option value="cursor_mcp">.cursor/mcp.json (Cursor IDE)</option>
                </select>
                <button
                  type="button"
                  className="btn btn-soft btn-sm"
                  disabled={actionLoading}
                  onClick={() => void handlePreviewWriteMcp()}
                >
                  Pratinjau Tulis File MCP
                </button>
              </div>

              {mcpWritePreview && (
                <div className="stack-xs">
                  <span className="text-xs">
                    Akan menggabungkan <code>web-plan-studio</code> ke{" "}
                    <code className="mono-text">{mcpWritePreview.target}</code> tanpa menghapus server
                    MCP lain milik Anda:
                  </span>
                  <pre className="code-block">{mcpWritePreview.preview_json}</pre>
                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={actionLoading}
                      onClick={() => void handleConfirmWriteMcp()}
                    >
                      Konfirmasi &amp; Tulis ke {mcpWritePreview.target}
                    </button>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      onClick={() => setMcpWritePreview(null)}
                    >
                      Batal
                    </button>
                  </div>
                </div>
              )}

              {bridgeDiag && (
                <div className={`alert ${bridgeDiag.ok ? "alert-success" : "alert-warning"}`}>
                  <div className="stack-xs">
                    <strong>{bridgeDiag.message}</strong>
                    <span className="text-xs mono-text">
                      Endpoint: {bridgeDiag.endpoint} • Tools: {bridgeDiag.tool_count} • Status:{" "}
                      {bridgeDiag.connection_status}
                    </span>
                  </div>
                </div>
              )}

              {mcpLogs.length > 0 && (
                <div className="stack-xs" data-testid="mcp-live-logs">
                  <div className="row-wrap">
                    <Activity size={14} color="var(--accent-primary)" aria-hidden="true" />
                    <strong className="text-xs">Log Panggilan Tool MCP Live ({mcpLogs.length})</strong>
                  </div>
                  <div className="stack-xs">
                    {mcpLogs.slice(0, 8).map((log) => (
                      <div key={log.id} className="row-between text-xs mono-text">
                        <span>
                          {log.ok ? "OK" : "ERR"} {log.tool} ({log.transport})
                        </span>
                        <span>
                          {log.duration_ms}ms • {log.created_at}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </details>
        </section>
      )}

      {modeTab === "launch" && (
        <section
          id="panel-launch"
          role="tabpanel"
          aria-labelledby="tab-launch"
          className="panel stack-md"
        >
          <h2 className="section-title">Launch Agent via CLI</h2>
          <p className="text-secondary">
            Agent dijalankan dengan direktori kerja terbatas pada folder proyek ini dan tanpa
            izin eksekusi shell bebas.
          </p>

          <div className="stack-md">
            {launchAgents.map((agent) => {
              const readyToLaunch = agent.status === "available" || agent.status === "test_only";
              return (
                <div key={agent.agent_id} className="panel-muted stack-sm">
                  <div className="row-between">
                    <strong className="subsection-title">{agent.display_name}</strong>
                    <StatusBadge status={agent.status} />
                  </div>
                  <p className="text-secondary">{agent.notes}</p>
                  {agent.executable_path && (
                    <span className="text-xs mono-text">
                      Lokasi program: {agent.executable_path}{" "}
                      {agent.version ? `(${agent.version})` : ""}
                    </span>
                  )}
                  {agent.limitations.length > 0 && (
                    <ul className="compact-list text-danger">
                      {agent.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  )}

                  <label className="checkbox-label">
                    <input
                      type="checkbox"
                      checked={launchConfirm}
                      onChange={(e) => setLaunchConfirm(e.target.checked)}
                    />
                    <span>
                      Saya menyetujui Web Plan Studio menjalankan {agent.display_name} di folder
                      proyek <strong>{project.slug}</strong>.
                    </span>
                  </label>

                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={!readyToLaunch || !launchConfirm || actionLoading}
                      onClick={() => handleLaunch(agent.agent_id)}
                    >
                      <Play size={14} aria-hidden="true" /> Jalankan Agent
                    </button>
                    {connection?.status === "running" && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={handleStopAgent}>
                        <Square size={14} aria-hidden="true" /> Hentikan Proses
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {modeTab === "manual" && (
        <section
          id="panel-manual"
          role="tabpanel"
          aria-labelledby="tab-manual"
          className="stack-lg"
        >
          <div className="panel stack-md">
            <h2 className="section-title">Mode Mandiri (Wawancara Terpandu Tanpa MCP)</h2>
            <p className="text-secondary">
              Cocok jika Anda belum memasang AI IDE/CLI ber-MCP atau ingin mengisi inti perencanaan
              terlebih dahulu secara langsung di browser. Setiap jawaban Anda otomatis tersimpan ke
              draf dokumen proyek (dan tetap bisa dilanjutkan dengan AI kapan saja).
            </p>
            <div className="row-wrap">
              <button
                type="button"
                className="btn btn-primary"
                disabled={actionLoading}
                onClick={() => void handleStartManual()}
              >
                <ClipboardList size={16} aria-hidden="true" />
                Mulai Wawancara Mandiri Sekarang
                <ArrowRight size={15} aria-hidden="true" />
              </button>
            </div>
          </div>

          <details className="quiet-disclosure" data-testid="web-bridge-panel">
            <summary>
              <span>Alternatif: Bridge Copy-Paste untuk ChatGPT / Claude / Gemini Web</span>
              <span className="text-xs">Opsional</span>
            </summary>
            <div className="quiet-disclosure-body stack-md">
              <div className="row-between">
                <p className="text-secondary" style={{ margin: 0 }}>
                  Punya AI versi Web saja? Salin prompt ke chat AI web, lalu tempel balasannya di sini
                  agar otomatis tersimpan ke dokumen proyek.
                </p>
                <button
                  type="button"
                  className="btn btn-soft btn-sm"
                  disabled={actionLoading}
                  onClick={() => void handleLoadWebBridgePrompt()}
                >
                  Buat Prompt Konteks Web AI
                </button>
              </div>

              {webBridgePromptText && (
                <div className="stack-xs">
                  <div className="row-between">
                    <span className="field-label">1. Salin &amp; kirim prompt ini ke AI Web Anda</span>
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => copyText("web-bridge", webBridgePromptText, "Prompt Web Bridge")}
                    >
                      {copiedKey === "web-bridge" ? <Check size={14} /> : <Copy size={14} />}
                      {copiedKey === "web-bridge" ? "Tersalin" : "Salin Prompt"}
                    </button>
                  </div>
                  <pre className="code-block">{webBridgePromptText}</pre>
                </div>
              )}

              <div className="field-group">
                <label htmlFor="web-bridge-reply" className="field-label">
                  2. Tempel balasan AI Web di sini (berisi blok <code>&lt;&lt;&lt;DOC:nama-file.md&gt;&gt;&gt;</code>)
                </label>
                <textarea
                  id="web-bridge-reply"
                  className="textarea textarea-code"
                  style={{ minHeight: 160 }}
                  placeholder="Tempel seluruh balasan dari ChatGPT / Claude / Gemini Web..."
                  value={webBridgeReply}
                  onChange={(e) => setWebBridgeReply(e.target.value)}
                />
              </div>

              <div className="row-wrap">
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={actionLoading || !webBridgeReply.trim()}
                  onClick={() => void handleWebBridgeImport(false)}
                >
                  Periksa Blok Dokumen
                </button>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={actionLoading || !webBridgeReply.trim()}
                  onClick={() => void handleWebBridgeImport(true)}
                >
                  <Upload size={14} aria-hidden="true" /> Impor ke Draf Proyek
                </button>
              </div>

              {webBridgeResult && (
                <div className="panel-muted stack-xs">
                  <strong>
                    Terdeteksi {webBridgeResult.detected_count} blok dokumen (
                    {webBridgeResult.applied ? `${webBridgeResult.saved_count} tersimpan` : "pratinjau"})
                  </strong>
                  {webBridgeResult.items.map((it, idx) => (
                    <div key={idx} className="row-between text-xs mono-text">
                      <span>{it.relative_path} ({it.char_count} karakter)</span>
                      <span>{it.error ? `Error: ${it.error}` : it.status}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </details>
        </section>
      )}
    </div>
  );
}
