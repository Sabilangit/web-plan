import React, { useEffect, useState } from "react";
import {
  Archive,
  ArchiveRestore,
  ArrowRight,
  BookOpen,
  Check,
  Edit3,
  PlusCircle,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { studioApi } from "../api/client";
import { AgentDetection, ProjectSummary } from "../types/studio";
import { EmptyState, ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface DashboardPageProps {
  onCreateNew: () => void;
  onSelectProject: (project: ProjectSummary) => void;
  onOpenExamples?: () => void;
}

export function DashboardPage({
  onCreateNew,
  onSelectProject,
  onOpenExamples,
}: DashboardPageProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [agents, setAgents] = useState<AgentDetection[]>([]);
  const [workspaceRoot, setWorkspaceRoot] = useState("");
  const [version, setVersion] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [renamingSlug, setRenamingSlug] = useState<string | null>(null);
  const [renameValue, setRenameValue] = useState("");
  const [busySlug, setBusySlug] = useState<string | null>(null);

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

  const handleRenameSave = async (slug: string) => {
    const trimmed = renameValue.trim();
    if (!trimmed) return;
    try {
      setBusySlug(slug);
      setError(null);
      const res = await studioApi.updateProjectMeta(slug, { display_name: trimmed });
      setProjects((prev) => prev.map((p) => (p.slug === slug ? { ...p, ...res.project } : p)));
      setRenamingSlug(null);
      setSuccess(`Nama proyek diperbarui menjadi "${trimmed}".`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengubah nama proyek.");
    } finally {
      setBusySlug(null);
    }
  };

  const handleToggleArchive = async (proj: ProjectSummary) => {
    const nextStatus = proj.status === "archived" ? "active" : "archived";
    try {
      setBusySlug(proj.slug);
      setError(null);
      const res = await studioApi.updateProjectMeta(proj.slug, { status: nextStatus });
      setProjects((prev) =>
        prev.map((p) => (p.slug === proj.slug ? { ...p, ...res.project } : p))
      );
      setSuccess(
        nextStatus === "archived"
          ? `Proyek "${proj.display_name}" diarsipkan (file di disk tetap aman).`
          : `Proyek "${proj.display_name}" dipulihkan ke daftar aktif.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengubah status arsip proyek.");
    } finally {
      setBusySlug(null);
    }
  };

  if (loading) {
    return <LoadingState message="Menyiapkan ruang kerja Web Plan Studio..." />;
  }

  const archivedCount = projects.filter((p) => p.status === "archived").length;
  const visibleProjects = showArchived
    ? projects
    : projects.filter((p) => p.status !== "archived");

  return (
    <div className="stack-lg">
      {error && <ErrorBanner message={error} onRetry={load} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="panel-hero stack-md">
        <div className="studio-hero-split">
          <div className="stack-md">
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
            <div className="row-wrap">
              <button type="button" className="btn btn-primary btn-lg" onClick={onCreateNew}>
                <PlusCircle size={18} aria-hidden="true" />
                Buat Proyek Baru
              </button>
              {onOpenExamples && (
                <button type="button" className="btn btn-soft" onClick={onOpenExamples}>
                  <BookOpen size={16} aria-hidden="true" />
                  Lihat Contoh Proyek
                </button>
              )}
            </div>
          </div>

          <div className="studio-artifact-card" aria-label="Ringkasan status workspace lokal">
            <div className="studio-artifact-head">
              <span>studio-workspace</span>
              <span className="badge badge-success">Lokal &amp; Privat</span>
            </div>
            <div className="studio-artifact-stats">
              <div className="studio-artifact-stat">
                <span className="studio-artifact-stat-label">Proyek Aktif</span>
                <span className="studio-artifact-stat-value">
                  {projects.filter((p) => p.status !== "archived").length}
                </span>
              </div>
              <div className="studio-artifact-stat">
                <span className="studio-artifact-stat-label">Agent Siap</span>
                <span className="studio-artifact-stat-value">
                  {agents.filter((a) => a.status === "available").length}/{agents.length || 0}
                </span>
              </div>
            </div>
            <div className="row-wrap text-xs">
              <ShieldCheck size={14} color="var(--accent-primary)" aria-hidden="true" />
              <span>Workspace: {workspaceRoot || "folder proyek lokal"}</span>
            </div>
          </div>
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
      </section>

      <section className="stack-md">
        <div className="row-between">
          <h2 className="section-title">Proyek Anda Sebelumnya</h2>
          <div className="row-wrap">
            {archivedCount > 0 && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setShowArchived((v) => !v)}
              >
                <Archive size={14} aria-hidden="true" />
                {showArchived ? "Sembunyikan Arsip" : `Tampilkan Arsip (${archivedCount})`}
              </button>
            )}
            <span className="text-muted">{visibleProjects.length} proyek ditemukan</span>
          </div>
        </div>

        {visibleProjects.length === 0 ? (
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
            {visibleProjects.map((proj) => {
              const isRenaming = renamingSlug === proj.slug;
              const isArchived = proj.status === "archived";
              return (
                <article key={proj.slug} className="panel panel-interactive stack-md">
                  <div className="row-between">
                    <div className="stack-xs" style={{ flex: 1 }}>
                      {isRenaming ? (
                        <div className="row-wrap">
                          <input
                            aria-label={`Ubah nama proyek ${proj.slug}`}
                            className="input input-grow"
                            value={renameValue}
                            onChange={(e) => setRenameValue(e.target.value)}
                          />
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            disabled={busySlug === proj.slug || !renameValue.trim()}
                            onClick={() => void handleRenameSave(proj.slug)}
                          >
                            <Check size={14} aria-hidden="true" /> Simpan
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => setRenamingSlug(null)}
                          >
                            <X size={14} aria-hidden="true" />
                          </button>
                        </div>
                      ) : (
                        <h3 className="subsection-title">{proj.display_name}</h3>
                      )}
                      <span className="text-xs">
                        Paket {proj.tier} {isArchived ? "• Diarsipkan" : ""}
                      </span>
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
                      <div
                        className="progress-track"
                        role="progressbar"
                        aria-valuenow={proj.progress.completion_percent}
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
                        <div
                          className="progress-fill"
                          style={{ width: `${proj.progress.completion_percent}%` }}
                        />
                      </div>
                    </div>
                  )}

                  <div className="row-between">
                    <div className="row-wrap">
                      <span className="text-xs">Privasi: {proj.privacy_mode}</span>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        aria-label={`Ubah nama proyek ${proj.display_name}`}
                        title="Ubah nama tampilan proyek"
                        onClick={() => {
                          setRenamingSlug(proj.slug);
                          setRenameValue(proj.display_name);
                        }}
                      >
                        <Edit3 size={13} aria-hidden="true" />
                      </button>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        disabled={busySlug === proj.slug}
                        aria-label={
                          isArchived
                            ? `Pulihkan proyek ${proj.display_name} dari arsip`
                            : `Arsipkan proyek ${proj.display_name}`
                        }
                        title={isArchived ? "Pulihkan dari arsip" : "Arsipkan proyek"}
                        onClick={() => void handleToggleArchive(proj)}
                      >
                        {isArchived ? (
                          <ArchiveRestore size={13} aria-hidden="true" />
                        ) : (
                          <Archive size={13} aria-hidden="true" />
                        )}
                      </button>
                    </div>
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
              );
            })}
          </div>
        )}
      </section>

      {agents.length > 0 && (
        <details className="quiet-disclosure">
          <summary>
            <span>Detail Teknis AI Agent di Komputer Ini ({agents.length} terdeteksi)</span>
            <span className="text-xs">Opsional</span>
          </summary>
          <div className="quiet-disclosure-body split-grid">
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
        </details>
      )}
    </div>
  );
}
