import React, { useEffect, useState } from "react";
import { ArrowRight, Bot, Check, Copy, Play, Plug, RefreshCw, Square } from "lucide-react";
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
  const [configTab, setConfigTab] = useState<"http" | "stdio" | "cli">("http");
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

  const activeConfigText = connectSetup
    ? configTab === "http"
      ? connectSetup.mcp_http_config_json
      : configTab === "stdio"
        ? connectSetup.mcp_stdio_config_json
        : connectSetup.claude_cli_command
    : "";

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
            Status di bawah mencerminkan pemeriksaan nyata pada komputer Anda. Agent tidak akan
            ditampilkan siap jika belum terpasang atau belum login.
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={load}>
          <RefreshCw size={15} aria-hidden="true" />
          Periksa Ulang Agent
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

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

      <div
        className="split-grid"
        role="tablist"
        aria-label="Pilih mode koneksi AI agent"
        onKeyDown={(e) => {
          if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
            setModeTab((m) => (m === "connect" ? "launch" : "connect"));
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
              Gunakan AI IDE atau CLI yang sudah terbuka di komputer Anda (Antigravity, Cursor,
              Claude Code, Codex, dll.) lewat konektor MCP.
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
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => copyText("cfg", activeConfigText, "Konfigurasi MCP")}
                  >
                    {copiedKey === "cfg" ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
                    {copiedKey === "cfg" ? "Tersalin" : "Salin Konfigurasi"}
                  </button>
                </div>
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
    </div>
  );
}
