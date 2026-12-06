import React, { useEffect, useState } from "react";
import { ArrowRight, PlusCircle, ShieldCheck } from "lucide-react";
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

      <section className="panel stack-md">
        <div className="row-between">
          <div className="stack-sm" style={{ maxWidth: 680 }}>
            <span className="badge badge-info" style={{ alignSelf: "flex-start" }}>
              Rencanakan Dulu, Coding Nanti • v{version || "0.1.0"}
            </span>
            <h1 className="page-title">Selamat datang di Web Plan Studio</h1>
            <p className="page-subtitle">
              Ceritakan ide website atau aplikasi Anda dengan bahasa sehari-hari. AI akan mewawancarai
              Anda satu pertanyaan per giliran, menyusun seluruh dokumen spesifikasi, dan menyiapkan
              paket siap coding — tanpa Anda perlu menulis kode atau menyunting file teknis.
            </p>
          </div>
          <button type="button" className="btn btn-primary" onClick={onCreateNew}>
            <PlusCircle size={18} />
            Buat Proyek Baru
          </button>
        </div>
        <div className="row-wrap" style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
          <ShieldCheck size={16} color="var(--accent-primary)" />
          <span>Berjalan lokal di komputer Anda • Lokasi proyek: {workspaceRoot || "folder proyek lokal"}</span>
        </div>
      </section>

      <section className="stack-md">
        <div className="row-between">
          <h2 style={{ margin: 0, fontSize: 19 }}>Proyek Anda Sebelumnya</h2>
          <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>{projects.length} proyek ditemukan</span>
        </div>

        {projects.length === 0 ? (
          <EmptyState
            title="Belum ada proyek perencanaan"
            description="Mulai dengan menceritakan ide aplikasi sederhana Anda. AI akan membantu memilihkan skala paket yang paling pas."
            action={
              <button type="button" className="btn btn-primary" onClick={onCreateNew}>
                <PlusCircle size={17} />
                Mulai Proyek Pertama
              </button>
            }
          />
        ) : (
          <div className="split-grid">
            {projects.map((proj) => (
              <article key={proj.slug} className="panel stack-md">
                <div className="row-between">
                  <div className="stack-sm" style={{ gap: 2 }}>
                    <h3 style={{ margin: 0, fontSize: 17 }}>{proj.display_name}</h3>
                    <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>
                      Paket {proj.tier}
                    </span>
                  </div>
                  <StatusBadge status={proj.latest_session?.status || "active"} />
                </div>

                <p style={{ margin: 0, fontSize: 14, color: "var(--ink-secondary)" }}>
                  {proj.idea_summary || "Rencana proyek siap dilanjutkan bersama AI."}
                </p>

                {proj.progress && (
                  <div className="stack-sm">
                    <div className="row-between" style={{ fontSize: 13 }}>
                      <span>Dokumen disetujui</span>
                      <strong>
                        {proj.progress.required_approved} dari {proj.progress.required_total} (
                        {proj.progress.completion_percent}%)
                      </strong>
                    </div>
                    <div className="progress-track">
                      <div
                        className="progress-fill"
                        style={{ width: `${proj.progress.completion_percent}%` }}
                      />
                    </div>
                  </div>
                )}

                <div className="row-between">
                  <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>
                    Mode privasi: {proj.privacy_mode}
                  </span>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => onSelectProject(proj)}
                  >
                    Lanjutkan Proyek
                    <ArrowRight size={15} />
                  </button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <div className="row-between">
          <h2 style={{ margin: 0, fontSize: 18 }}>Ketersediaan AI Agent di Komputer Ini</h2>
          <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>
            Hasil deteksi nyata sistem lokal
          </span>
        </div>
        <div className="split-grid">
          {agents.map((agent) => (
            <div key={agent.agent_id} className="panel-muted stack-sm">
              <div className="row-between">
                <strong>{agent.display_name}</strong>
                <StatusBadge status={agent.status} />
              </div>
              <p style={{ margin: 0, fontSize: 13, color: "var(--ink-secondary)" }}>{agent.notes}</p>
              {agent.version && (
                <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>Versi: {agent.version}</span>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
