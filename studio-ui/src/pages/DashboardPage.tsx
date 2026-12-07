import React, { useEffect, useState } from "react";
import { ArrowRight, PlusCircle, ShieldCheck, Sparkles } from "lucide-react";
import { studioApi } from "../api/client";
import { AgentDetection, ProjectSummary } from "../types/studio";
import { EmptyState, ErrorBanner, LoadingState } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface DashboardPageProps {
  onCreateNew: () => void;
  onSelectProject: (project: ProjectSummary) => void;
}

export function DashboardPage({ onCreateNew, onSelectProject }: DashboardPageProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [agents, setAgents] = useState<AgentDetection[]>([]);
  const [workspaceRoot, setWorkspaceRoot] = useState("");
  const [version, setVersion] = useState("");

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const [sys, projRes] = await Promise.all([
        studioApi.systemInfo(),
        studioApi.listProjects(),
      ]);
      setAgents(sys.agents);
      setVersion(sys.version);
      setProjects(projRes.projects);
      setWorkspaceRoot(projRes.workspace_root);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data awal.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  if (loading) {
    return <LoadingState message="Menyiapkan ruang kerja Web Plan Studio..." />;
  }

  return (
    <div className="stack-lg">
      {error && <ErrorBanner message={error} onRetry={load} />}

      <section className="panel-hero stack-md">
        <div className="row-between">
          <div className="page-header-copy">
            <span className="page-eyebrow">
              <Sparkles size={14} aria-hidden="true" />
              Rencanakan Dulu, Coding Nanti • v{version || "0.1.0"}
            </span>
            <h1 className="page-title">Selamat datang di Web Plan Studio</h1>
            <p className="page-subtitle">
              Ceritakan ide website atau aplikasi Anda dengan bahasa sehari-hari. AI akan mewawancarai
              Anda satu pertanyaan per giliran, menyusun seluruh dokumen spesifikasi, dan menyiapkan
              paket siap coding — tanpa Anda perlu menulis kode atau menyunting file teknis.
            </p>
          </div>
          <button type="button" className="btn btn-primary btn-lg" onClick={onCreateNew}>
            <PlusCircle size={18} aria-hidden="true" />
            Buat Proyek Baru
          </button>
        </div>

        <div className="journey-strip" aria-label="Ringkasan 3 langkah kerja">
          <div className="journey-step">
            <span className="journey-step-badge" aria-hidden="true">1</span>
            <div className="stack-xs">
              <span className="journey-step-title">Ceritakan ide Anda</span>
              <span className="journey-step-desc">Sistem merekomendasikan skala dokumen paling ringkas.</span>
            </div>
          </div>
          <div className="journey-step">
            <span className="journey-step-badge" aria-hidden="true">2</span>
            <div className="stack-xs">
              <span className="journey-step-title">Jawab AI satu per satu</span>
              <span className="journey-step-desc">Pilih opsi jelas, tekan Belum tahu, atau minta saran AI.</span>
            </div>
          </div>
          <div className="journey-step">
            <span className="journey-step-badge" aria-hidden="true">3</span>
            <div className="stack-xs">
              <span className="journey-step-title">Setujui &amp; Siap Coding</span>
              <span className="journey-step-desc">Validasi konsistensi otomatis dan kunci paket handoff.</span>
            </div>
          </div>
        </div>

        <div className="row-wrap text-muted">
          <ShieldCheck size={16} color="var(--accent-primary)" aria-hidden="true" />
          <span>Berjalan aman di komputer lokal Anda • Workspace: {workspaceRoot || "folder proyek lokal"}</span>
        </div>
      </section>

      <section className="stack-md">
        <div className="row-between">
          <h2 className="section-title">Proyek Anda Sebelumnya</h2>
          <span className="text-muted">{projects.length} proyek ditemukan</span>
        </div>

        {projects.length === 0 ? (
          <EmptyState
            title="Belum ada proyek perencanaan"
            description="Mulai dengan menceritakan ide aplikasi sederhana Anda. AI akan membantu memilihkan skala paket yang paling pas."
            action={
              <button type="button" className="btn btn-primary" onClick={onCreateNew}>
                <PlusCircle size={17} aria-hidden="true" />
                Mulai Proyek Pertama
              </button>
            }
          />
        ) : (
          <div className="split-grid">
            {projects.map((proj) => (
              <article key={proj.slug} className="panel panel-interactive stack-md">
                <div className="row-between">
                  <div className="stack-xs">
                    <h3 className="subsection-title">{proj.display_name}</h3>
                    <span className="text-xs">Paket {proj.tier}</span>
                  </div>
                  <StatusBadge status={proj.latest_session?.status || "active"} />
                </div>

                <p className="text-secondary">
                  {proj.idea_summary || "Rencana proyek siap dilanjutkan bersama AI."}
                </p>

                {proj.progress && (
                  <div className="stack-xs">
                    <div className="row-between text-muted">
                      <span>Dokumen disetujui</span>
                      <strong>
                        {proj.progress.required_approved} dari {proj.progress.required_total} (
                        {proj.progress.completion_percent}%)
                      </strong>
                    </div>
                    <div className="progress-track" role="progressbar" aria-valuenow={proj.progress.completion_percent} aria-valuemin={0} aria-valuemax={100}>
                      <div
                        className="progress-fill"
                        style={{ width: `${proj.progress.completion_percent}%` }}
                      />
                    </div>
                  </div>
                )}

                <div className="row-between">
                  <span className="text-xs">Mode privasi: {proj.privacy_mode}</span>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onSelectProject(proj)}
                  >
                    Lanjutkan Proyek
                    <ArrowRight size={15} aria-hidden="true" />
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <div className="row-between">
          <div className="stack-xs">
            <h2 className="section-title">Ketersediaan AI Agent di Komputer Ini</h2>
            <span className="text-muted">Hasil pemeriksaan nyata terhadap sistem lokal Anda</span>
          </div>
        </div>
        <div className="split-grid">
          {agents.map((agent) => (
            <div key={agent.agent_id} className="panel-muted stack-xs">
              <div className="row-between">
                <strong className="subsection-title">{agent.display_name}</strong>
                <StatusBadge status={agent.status} />
              </div>
              <p className="text-secondary">{agent.notes}</p>
              {agent.version && <span className="text-xs mono-text">Versi: {agent.version}</span>}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
