import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  FileText,
  PackageCheck,
} from "lucide-react";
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

  const pendingTotal = data.pending_decisions.length + data.summary.awaiting_approval;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Langkah 03 • Ringkasan Proyek</span>
          <div className="row-wrap">
            <h1 className="page-title">{project.display_name}</h1>
            <span className="badge badge-accent">Paket {project.tier}</span>
            <StatusBadge status={data.readiness.state} />
          </div>
          <p className="page-subtitle">
            {project.idea_summary || "Ringkasan progres perencanaan, dokumen wajib, dan langkah berikutnya."}
          </p>
        </div>
        <div className="row-wrap">
          <button type="button" className="btn" onClick={() => onNavigate("documents")}>
            <FileText size={15} aria-hidden="true" />
            Buka Dokumen
          </button>
          <button type="button" className="btn btn-primary" onClick={() => onNavigate("interview")}>
            Lanjutkan Wawancara
            <ArrowRight size={16} aria-hidden="true" />
          </button>
        </div>
      </div>

      <section className="metric-grid" aria-label="Ringkasan progres proyek">
        <div className="panel stack-sm">
          <span className="text-muted">Progres Dokumen Wajib</span>
          <strong className="metric-value">{data.summary.completion_percent}%</strong>
          <div
            className="progress-track"
            role="progressbar"
            aria-label="Progres dokumen wajib"
            aria-valuenow={data.summary.completion_percent}
            aria-valuemin={0}
            aria-valuemax={100}
          >
            <div className="progress-fill" style={{ width: `${data.summary.completion_percent}%` }} />
          </div>
          <span className="text-secondary">
            {data.summary.required_approved} disetujui dari {data.summary.required_total} dokumen wajib
          </span>
        </div>

        <div className="panel stack-sm">
          <span className="text-muted">Menunggu Persetujuan Anda</span>
          <strong className="metric-value">{pendingTotal} item</strong>
          <span className="text-secondary">
            {data.pending_decisions.length} keputusan &amp; {data.summary.awaiting_approval} draf dokumen
          </span>
          <div>
            <button type="button" className="btn btn-soft btn-sm" onClick={() => onNavigate("review")}>
              <ClipboardCheck size={14} aria-hidden="true" />
              Tinjau Sekarang
            </button>
          </div>
        </div>

        <div className="panel stack-sm">
          <span className="text-muted">Kesiapan Paket Coding</span>
          <div className="row-wrap">
            <StatusBadge status={data.readiness.state} />
          </div>
          <span className="text-secondary">
            {data.readiness.state === "READY"
              ? "Seluruh syarat inti sudah terpenuhi dan siap diserahkan."
              : "Lengkapi dokumen wajib dan setujui kondisi proyek untuk membuka handoff."}
          </span>
          <div>
            <button type="button" className="btn btn-sm" onClick={() => onNavigate("handoff")}>
              <PackageCheck size={14} aria-hidden="true" />
              Lihat Kesiapan Handoff
            </button>
          </div>
        </div>
      </section>

      <div className="split-grid">
        <section className="panel stack-md">
          <div className="row-between">
            <h2 className="section-title">
              Dokumen Belum Lengkap ({data.incomplete_documents.length})
            </h2>
            {data.incomplete_documents.length > 0 && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onNavigate("documents")}
              >
                Lengkapi
              </button>
            )}
          </div>
          {data.incomplete_documents.length === 0 ? (
            <div className="alert alert-success">
              <div className="alert-body">
                <CheckCircle2 size={18} className="alert-icon" aria-hidden="true" />
                <span>Seluruh dokumen wajib pada paket ini sudah disetujui!</span>
              </div>
            </div>
          ) : (
            <ul className="plain-list stack-sm">
              {data.incomplete_documents.map((doc) => (
                <li key={doc.relative_path} className="panel-muted row-between">
                  <div className="row-wrap">
                    <Clock size={15} className="text-muted" aria-hidden="true" />
                    <span className="subsection-title">{doc.title}</span>
                  </div>
                  <StatusBadge status={doc.status} />
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="panel stack-md">
          <h2 className="section-title">
            Dokumen Selesai Disetujui ({data.completed_documents.length})
          </h2>
          {data.completed_documents.length === 0 ? (
            <div className="panel-muted">
              <p className="text-muted">
                Belum ada dokumen yang disetujui. Mulai sesi wawancara atau buka dokumen untuk
                meninjau draf awal.
              </p>
            </div>
          ) : (
            <ul className="plain-list stack-sm">
              {data.completed_documents.map((doc) => (
                <li key={doc.relative_path} className="panel-muted row-between">
                  <div className="row-wrap">
                    <CheckCircle2 size={15} className="text-success" aria-hidden="true" />
                    <span className="subsection-title">{doc.title}</span>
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
