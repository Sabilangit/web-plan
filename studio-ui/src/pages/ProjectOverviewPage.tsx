import React, { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Clock } from "lucide-react";
import { studioApi } from "../api/client";
import { DecisionRecord, DocumentItem, PageId, ProjectSummary, ReadinessReport } from "../types/studio";
import { ErrorBanner, LoadingState } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface ProjectOverviewPageProps {
  project: ProjectSummary;
  onNavigate: (page: PageId) => void;
}

export function ProjectOverviewPage({ project, onNavigate }: ProjectOverviewPageProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<{
    summary: { required_total: number; required_approved: number; awaiting_approval: number; completion_percent: number };
    completed_documents: DocumentItem[];
    incomplete_documents: DocumentItem[];
    pending_decisions: DecisionRecord[];
    readiness: ReadinessReport;
  } | null>(null);

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.projectOverview(project.slug);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat ringkasan proyek.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [project.slug]);

  if (loading) return <LoadingState message="Memuat ringkasan proyek..." />;
  if (error) return <ErrorBanner message={error} onRetry={load} />;
  if (!data) return null;

  return (
    <div className="stack-lg">
      <div className="page-header row-between">
        <div>
          <div className="row-wrap">
            <h1 className="page-title">{project.display_name}</h1>
            <span className="badge">Paket {project.tier}</span>
            <StatusBadge status={data.readiness.state} />
          </div>
          <p className="page-subtitle">
            {project.idea_summary || "Ringkasan status perencanaan dan langkah berikutnya."}
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => onNavigate("interview")}>
          Lanjutkan Wawancara
          <ArrowRight size={16} />
        </button>
      </div>

      <div className="split-grid">
        <div className="panel stack-sm">
          <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>Progres Dokumen Wajib</span>
          <strong style={{ fontSize: 26 }}>{data.summary.completion_percent}%</strong>
          <div className="progress-track">
            <div className="progress-fill" style={{ width: `${data.summary.completion_percent}%` }} />
          </div>
          <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
            {data.summary.required_approved} selesai disetujui dari {data.summary.required_total} dokumen wajib
          </span>
        </div>

        <div className="panel stack-sm">
          <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>Menunggu Persetujuan Anda</span>
          <strong style={{ fontSize: 26 }}>
            {data.pending_decisions.length + data.summary.awaiting_approval} item
          </strong>
          <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
            {data.pending_decisions.length} keputusan &amp; {data.summary.awaiting_approval} draf dokumen
          </span>
          <div>
            <button type="button" className="btn btn-sm" onClick={() => onNavigate("review")}>
              Tinjau Sekarang
            </button>
          </div>
        </div>
      </div>

      <div className="split-grid">
        <section className="panel stack-md">
          <h2 style={{ margin: 0, fontSize: 17 }}>
            Dokumen Belum Lengkap ({data.incomplete_documents.length})
          </h2>
          {data.incomplete_documents.length === 0 ? (
            <p style={{ margin: 0, color: "var(--status-success)" }}>
              Seluruh dokumen wajib sudah disetujui!
            </p>
          ) : (
            <ul className="stack-sm" style={{ margin: 0, paddingLeft: 0, listStyle: "none" }}>
              {data.incomplete_documents.map((doc) => (
                <li key={doc.relative_path} className="panel-muted row-between">
                  <div className="row-wrap">
                    <Clock size={15} color="var(--status-warning)" />
                    <span>{doc.title}</span>
                  </div>
                  <StatusBadge status={doc.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="panel stack-md">
          <h2 style={{ margin: 0, fontSize: 17 }}>
            Dokumen Selesai Disetujui ({data.completed_documents.length})
          </h2>
          {data.completed_documents.length === 0 ? (
            <p style={{ margin: 0, color: "var(--ink-muted)" }}>
              Belum ada dokumen yang disetujui.
            </p>
          ) : (
            <ul className="stack-sm" style={{ margin: 0, paddingLeft: 0, listStyle: "none" }}>
              {data.completed_documents.map((doc) => (
                <li key={doc.relative_path} className="panel-muted row-between">
                  <div className="row-wrap">
                    <CheckCircle2 size={15} color="var(--status-success)" />
                    <span>{doc.title}</span>
                  </div>
                  <StatusBadge status={doc.status} />
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
