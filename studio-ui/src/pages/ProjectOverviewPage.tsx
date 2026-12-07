import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpDown,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  FileText,
  PackageCheck,
  Printer,
} from "lucide-react";
import { studioApi } from "../api/client";
import { DecisionRecord, DocumentItem, PageId, ProjectSummary, ReadinessReport, Tier } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface ProjectOverviewPageProps {
  project: ProjectSummary;
  onNavigate: (page: PageId) => void;
  onOpenDocument?: (relativePath: string) => void;
  onProjectUpdated?: (project: ProjectSummary) => void;
}

export function ProjectOverviewPage({
  project,
  onNavigate,
  onOpenDocument,
  onProjectUpdated,
}: ProjectOverviewPageProps) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [showTierPanel, setShowTierPanel] = useState(false);
  const [targetTier, setTargetTier] = useState<Tier>(project.tier);
  const [tierPreview, setTierPreview] = useState<Awaited<
    ReturnType<typeof studioApi.previewTierChange>
  > | null>(null);
  const [tierConfirmInput, setTierConfirmInput] = useState("");
  const [tierWorking, setTierWorking] = useState(false);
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
    setTargetTier(project.tier);
    void load();
  }, [project.slug, project.tier]);

  const handlePreviewTier = async (nextTier: Tier) => {
    setTargetTier(nextTier);
    if (nextTier === project.tier) {
      setTierPreview(null);
      return;
    }
    try {
      setTierWorking(true);
      setError(null);
      const prev = await studioApi.previewTierChange(project.slug, nextTier);
      setTierPreview(prev);
      setTierConfirmInput(prev.confirmation_phrase);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat pratinjau perubahan skala paket.");
    } finally {
      setTierWorking(false);
    }
  };

  const handleApplyTier = async () => {
    if (!tierPreview) return;
    try {
      setTierWorking(true);
      setError(null);
      const res = await studioApi.applyTierChange(
        project.slug,
        tierPreview.new_tier,
        tierConfirmInput.trim()
      );
      onProjectUpdated?.({ ...project, ...res.project, tier: tierPreview.new_tier });
      setTierPreview(null);
      setShowTierPanel(false);
      setSuccess(
        `Skala proyek berhasil diubah ke Paket ${tierPreview.new_tier}. Seluruh dokumen yang sudah Anda tulis tetap aman.`
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengubah skala paket proyek.");
    } finally {
      setTierWorking(false);
    }
  };

  if (loading) return <LoadingState message="Memuat ringkasan proyek..." />;
  if (error && !data) return <ErrorBanner message={error} onRetry={load} />;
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
          <details className="action-dropdown">
            <summary className="btn btn-ghost btn-sm">Aksi Lain</summary>
            <div className="action-dropdown-menu">
              <a
                href={studioApi.proposalExportUrl(project.slug)}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-sm"
                data-testid="export-proposal-link"
              >
                <Printer size={14} aria-hidden="true" />
                Ekspor Proposal (HTML / PDF)
              </a>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => setShowTierPanel((v) => !v)}
              >
                <ArrowUpDown size={14} aria-hidden="true" />
                Ubah Skala Paket
              </button>
            </div>
          </details>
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

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      {showTierPanel && (
        <section className="panel stack-md" data-testid="tier-change-panel">
          <div className="stack-xs">
            <h2 className="section-title">Ubah Skala Paket Proyek (Lite ↔ Standard ↔ Full)</h2>
            <p className="text-secondary">
              Jika ide Anda berkembang (misalnya butuh login/database atau pembayaran), Anda bisa
              menaikkan skala paket tanpa kehilangan isi dokumen yang sudah ditulis.
            </p>
          </div>
          <div className="row-wrap">
            {(["Lite", "Standard", "Full"] as Tier[]).map((t) => (
              <button
                key={t}
                type="button"
                className={`btn btn-sm ${targetTier === t ? "btn-primary" : ""}`}
                disabled={tierWorking}
                onClick={() => void handlePreviewTier(t)}
              >
                Paket {t} {t === project.tier ? "(Saat ini)" : ""}
              </button>
            ))}
          </div>

          {tierPreview && (
            <div className="panel-muted stack-sm">
              <strong>
                Pratinjau Perubahan: {tierPreview.old_tier} → {tierPreview.new_tier}
              </strong>
              {tierPreview.activated_documents.length > 0 && (
                <span className="text-secondary">
                  Dokumen baru diaktifkan ({tierPreview.activated_documents.length}):{" "}
                  <code className="mono-text">{tierPreview.activated_documents.join(", ")}</code>
                </span>
              )}
              {tierPreview.deactivated_documents.length > 0 && (
                <span className="text-secondary">
                  Dokumen di luar paket baru ({tierPreview.deactivated_documents.length}):{" "}
                  <code className="mono-text">{tierPreview.deactivated_documents.join(", ")}</code>
                </span>
              )}
              <div className="field-group form-narrow">
                <label htmlFor="tier-confirm-phrase" className="field-label">
                  Konfirmasi: <code className="mono-text">{tierPreview.confirmation_phrase}</code>
                </label>
                <input
                  id="tier-confirm-phrase"
                  className="input mono-text"
                  value={tierConfirmInput}
                  onChange={(e) => setTierConfirmInput(e.target.value)}
                />
              </div>
              <div>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={tierWorking || tierConfirmInput.trim() !== tierPreview.confirmation_phrase}
                  onClick={() => void handleApplyTier()}
                >
                  Terapkan Perubahan Paket
                </button>
              </div>
            </div>
          )}
        </section>
      )}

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
                <li key={doc.relative_path}>
                  <button
                    type="button"
                    className="panel-muted panel-interactive row-between"
                    style={{ width: "100%", textAlign: "left", cursor: "pointer" }}
                    onClick={() =>
                      onOpenDocument ? onOpenDocument(doc.relative_path) : onNavigate("documents")
                    }
                  >
                    <div className="row-wrap">
                      <Clock size={15} className="text-muted" aria-hidden="true" />
                      <span className="subsection-title">{doc.title}</span>
                    </div>
                    <div className="row-wrap">
                      <StatusBadge status={doc.status} />
                      <ArrowRight size={14} className="text-muted" aria-hidden="true" />
                    </div>
                  </button>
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
                <li key={doc.relative_path}>
                  <button
                    type="button"
                    className="panel-muted panel-interactive row-between"
                    style={{ width: "100%", textAlign: "left", cursor: "pointer" }}
                    onClick={() =>
                      onOpenDocument ? onOpenDocument(doc.relative_path) : onNavigate("documents")
                    }
                  >
                    <div className="row-wrap">
                      <CheckCircle2 size={15} className="text-success" aria-hidden="true" />
                      <span className="subsection-title">{doc.title}</span>
                    </div>
                    <div className="row-wrap">
                      <StatusBadge status={doc.status} />
                      <ArrowRight size={14} className="text-muted" aria-hidden="true" />
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
