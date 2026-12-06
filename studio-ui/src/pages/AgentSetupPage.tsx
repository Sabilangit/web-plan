import React, { useEffect, useState } from "react";
import { Copy, Play, Plug, RefreshCw, Square } from "lucide-react";
import { studioApi } from "../api/client";
import { AgentConnection, AgentDetection, ProjectSummary, SessionInfo } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface AgentSetupPageProps {
  project: ProjectSummary;
  session: SessionInfo | null;
  onSessionUpdated: (session: SessionInfo) => void;
  onOpenInterview: () => void;
}

export function AgentSetupPage({
  project,
  session,
  onSessionUpdated,
  onOpenInterview,
}: AgentSetupPageProps) {
  const [agents, setAgents] = useState<AgentDetection[]>([]);
  const [modeTab, setModeTab] = useState<"connect" | "launch">("connect");
  const [selectedAgentId, setSelectedAgentId] = useState<string>("mcp_generic");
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
    kickoff_prompt: string;
    steps: string[];
  } | null>(null);
  const [launchConfirm, setLaunchConfirm] = useState(false);

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.listAgents();
      setAgents(res.agents);
      if (session) {
        const snap = await studioApi.getSessionState(session.id);
        setConnection(snap.connection);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memeriksa AI agent yang terpasang.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [session?.id]);

  const ensureSession = async (mode: "connect" | "launch", agentId: string): Promise<SessionInfo> => {
    if (session) return session;
    const created = await studioApi.createSession(project.slug, mode, agentId);
    onSessionUpdated(created.session);
    return created.session;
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

  const copyText = async (text: string, label: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setSuccess(`${label} berhasil disalin.`);
    } catch {
      setError("Browser tidak mengizinkan salin otomatis; blok dan salin teks secara manual.");
    }
  };

  if (loading) {
    return <LoadingState message="Memeriksa AI agent yang tersedia di komputer Anda..." />;
  }

  const connectAgents = agents.filter((a) => a.capabilities.supports_connect);
  const launchAgents = agents.filter((a) => a.capabilities.supports_launch);

  return (
    <div className="stack-lg">
      <div className="page-header row-between">
        <div>
          <h1 className="page-title">Pilih Cara Menghubungkan AI Agent</h1>
          <p className="page-subtitle">
            Status di bawah mencerminkan pemeriksaan nyata pada komputer Anda. Agent tidak akan
            ditampilkan siap jika belum terpasang atau belum login.
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={load}>
          <RefreshCw size={15} />
          Periksa Ulang Agent
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      {connection && (
        <div className="panel row-between">
          <div className="stack-sm" style={{ gap: 4 }}>
            <strong>Status Koneksi Sesi Saat Ini</strong>
            <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
              Agent: {connection.agent_id} • Mode: {connection.mode} • Jalur: {connection.transport}
            </span>
            {connection.last_error && (
              <span style={{ fontSize: 13, color: "var(--status-danger)" }}>
                Catatan error: {connection.last_error}
              </span>
            )}
          </div>
          <div className="row-wrap">
            <StatusBadge status={connection.status} />
            <button type="button" className="btn btn-primary btn-sm" onClick={onOpenInterview}>
              Buka Ruang Wawancara
            </button>
          </div>
        </div>
      )}

      <div className="split-grid">
        <button
          type="button"
          className={`choice-card ${modeTab === "connect" ? "selected" : ""}`}
          onClick={() => setModeTab("connect")}
        >
          <Plug size={20} color="var(--accent-primary)" />
          <div className="stack-sm" style={{ gap: 4 }}>
            <strong>1. Connect Existing Agent (Sudah Berjalan)</strong>
            <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
              Gunakan AI IDE atau CLI yang sudah terbuka di komputer Anda (Antigravity, Cursor,
              Claude Code, Codex, dll.) lewat konektor MCP.
            </span>
          </div>
        </button>

        <button
          type="button"
          className={`choice-card ${modeTab === "launch" ? "selected" : ""}`}
          onClick={() => setModeTab("launch")}
        >
          <Play size={20} color="var(--accent-primary)" />
          <div className="stack-sm" style={{ gap: 4 }}>
            <strong>2. Launch Agent (Jalankan Otomatis)</strong>
            <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
              Web Plan Studio menjalankan agent CLI yang terpasang secara aman di latar belakang.
            </span>
          </div>
        </button>
      </div>

      {modeTab === "connect" && (
        <section className="panel stack-md">
          <h2 style={{ margin: 0, fontSize: 18 }}>Connect Existing Agent (Jalur MCP)</h2>
          <div className="split-grid">
            {connectAgents.map((agent) => (
              <div
                key={agent.agent_id}
                className={`panel-muted stack-sm`}
                style={{
                  borderColor:
                    selectedAgentId === agent.agent_id ? "var(--accent-primary)" : undefined,
                }}
              >
                <div className="row-between">
                  <strong>{agent.display_name}</strong>
                  <StatusBadge status={agent.status} />
                </div>
                <p style={{ margin: 0, fontSize: 13, color: "var(--ink-secondary)" }}>{agent.notes}</p>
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
            ))}
          </div>

          {connectSetup && (
            <div className="stack-md" data-testid="connect-setup-result">
              <div className="panel-muted stack-sm">
                <strong>Langkah Sederhana Menghubungkan Agent</strong>
                <ol style={{ margin: 0, paddingLeft: 20, fontSize: 14 }}>
                  {connectSetup.steps.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ol>
              </div>

              <div className="field-group">
                <div className="row-between">
                  <span className="field-label">Konfigurasi MCP (HTTP Streamable)</span>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText(connectSetup.mcp_http_config_json, "Konfigurasi MCP HTTP")}
                  >
                    <Copy size={14} /> Salin Konfigurasi
                  </button>
                </div>
                <pre className="code-block">{connectSetup.mcp_http_config_json}</pre>
              </div>

              <div className="field-group">
                <div className="row-between">
                  <span className="field-label">Alternatif MCP Stdio Bridge</span>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText(connectSetup.mcp_stdio_config_json, "Konfigurasi MCP Stdio")}
                  >
                    <Copy size={14} /> Salin Stdio Config
                  </button>
                </div>
                <pre className="code-block">{connectSetup.mcp_stdio_config_json}</pre>
              </div>

              <div className="field-group">
                <div className="row-between">
                  <span className="field-label">Pesan Pembuka untuk Dikirim ke Agent Anda</span>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText(connectSetup.kickoff_prompt, "Pesan pembuka")}
                  >
                    <Copy size={14} /> Salin Pesan Pembuka
                  </button>
                </div>
                <pre className="code-block">{connectSetup.kickoff_prompt}</pre>
              </div>

              <div className="row-wrap">
                <button type="button" className="btn btn-primary" onClick={onOpenInterview}>
                  Masuk ke Ruang Wawancara
                </button>
              </div>
            </div>
          )}
        </section>
      )}

      {modeTab === "launch" && (
        <section className="panel stack-md">
          <h2 style={{ margin: 0, fontSize: 18 }}>Launch Agent via CLI</h2>
          <p style={{ margin: 0, fontSize: 14, color: "var(--ink-secondary)" }}>
            Agent dijalankan dengan direktori kerja terbatas pada folder proyek ini dan tanpa
            izin eksekusi shell bebas.
          </p>

          <div className="stack-md">
            {launchAgents.map((agent) => {
              const readyToLaunch =
                agent.status === "available" || agent.status === "test_only";
              return (
                <div key={agent.agent_id} className="panel-muted stack-sm">
                  <div className="row-between">
                    <strong>{agent.display_name}</strong>
                    <StatusBadge status={agent.status} />
                  </div>
                  <p style={{ margin: 0, fontSize: 13, color: "var(--ink-secondary)" }}>
                    {agent.notes}
                  </p>
                  {agent.executable_path && (
                    <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>
                      Lokasi program: {agent.executable_path}{" "}
                      {agent.version ? `(${agent.version})` : ""}
                    </span>
                  )}
                  {agent.limitations.length > 0 && (
                    <ul style={{ margin: 0, paddingLeft: 20, fontSize: 13, color: "var(--status-warning)" }}>
                      {agent.limitations.map((lim, i) => (
                        <li key={i}>{lim}</li>
                      ))}
                    </ul>
                  )}

                  <label className="row-wrap" style={{ fontSize: 13, cursor: "pointer" }}>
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
                      <Play size={14} /> Jalankan Agent
                    </button>
                    {connection?.status === "running" && (
                      <button type="button" className="btn btn-danger btn-sm" onClick={handleStopAgent}>
                        <Square size={14} /> Hentikan Proses
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
