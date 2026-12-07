import React, { useEffect, useState } from "react";
import { AlertTriangle, Check, CheckCircle2, FileWarning, Lock, XCircle } from "lucide-react";
import { studioApi } from "../api/client";
import { DecisionRecord, ProjectSummary } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface ReviewApprovalPageProps {
  project: ProjectSummary;
}

export function ReviewApprovalPage({ project }: ReviewApprovalPageProps) {
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [approverName, setApproverName] = useState("Pemilik Proyek");
  const [review, setReview] = useState<Awaited<ReturnType<typeof studioApi.reviewData>> | null>(null);
  const [fingerprintInput, setFingerprintInput] = useState("");
  const [revisionNote, setRevisionNote] = useState<Record<string, string>>({});

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await studioApi.reviewData(project.slug);
      setReview(data);
      setFingerprintInput(data.approval_details.fingerprint || "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data tinjauan.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [project.slug]);

  const handleDecision = async (dec: DecisionRecord, action: "approve" | "reject" | "revise") => {
    try {
      setWorking(true);
      setError(null);
      await studioApi.reviewDecision(project.slug, dec.id, {
        action,
        approved_by: approverName.trim() || "Pengguna",
        note: revisionNote[dec.id] || "",
      });
      setSuccess(`Keputusan ${dec.decision_code} berhasil diperbarui (${action}).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memproses keputusan.");
    } finally {
      setWorking(false);
    }
  };

  const handleApproveFingerprint = async () => {
    if (!review) return;
    try {
      setWorking(true);
      setError(null);
      await studioApi.approveProject(
        project.slug,
        fingerprintInput.trim(),
        approverName.trim() || "Pengguna"
      );
      setSuccess("Persetujuan proyek resmi tercatat pada sidik jari versi dokumen saat ini.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mencatat persetujuan proyek.");
    } finally {
      setWorking(false);
    }
  };

  if (loading) return <LoadingState message="Memeriksa keputusan, asumsi, dan dampak perubahan..." />;
  if (!review) return error ? <ErrorBanner message={error} onRetry={load} /> : null;

  const pendingDecisionCount = review.decisions.filter(
    (d) => d.lifecycle_state !== "APPROVED" && d.lifecycle_state !== "REJECTED"
  ).length;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Langkah 05 • Tinjauan &amp; Persetujuan</span>
          <h1 className="page-title">Tinjauan &amp; Persetujuan Pengguna</h1>
          <p className="page-subtitle">
            AI hanya dapat memberi usulan. Keputusan dan paket dokumen baru resmi berlaku setelah
            Anda meninjau dan menyetujuinya secara eksplisit di halaman ini.
          </p>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="metric-grid" aria-label="Ringkasan status tinjauan">
        <div className="panel stack-xs">
          <span className="text-muted">Keputusan Menunggu</span>
          <strong className="metric-value">{pendingDecisionCount}</strong>
          <span className="text-secondary">dari total {review.decisions.length} keputusan tercatat</span>
        </div>
        <div className="panel stack-xs">
          <span className="text-muted">Tag [ASUMSI] Tersisa</span>
          <strong className="metric-value">{review.assumptions.length}</strong>
          <span className="text-secondary">bagian yang perlu dicek di dokumen</span>
        </div>
        <div className="panel stack-xs">
          <span className="text-muted">Baseline Sidik Jari</span>
          <div>
            <StatusBadge
              status={review.approval_details.approval_state === "CURRENT" ? "APPROVED" : "UNDER_REVIEW"}
            />
          </div>
          <span className="text-secondary">
            {review.approval_details.file_count} file dalam cakupan proyek
          </span>
        </div>
      </section>

      <section className="panel stack-md">
        <div className="field-group form-narrow">
          <label htmlFor="approver-label" className="field-label">
            Nama / label pemberi persetujuan
          </label>
          <input
            id="approver-label"
            className="input"
            value={approverName}
            onChange={(e) => setApproverName(e.target.value)}
          />
          <span className="field-help">
            Dicatat sebagai audit trail pada log keputusan dan persetujuan proyek.
          </span>
        </div>
      </section>

      <section className="panel stack-md">
        <h2 className="section-title">
          Usulan Keputusan &amp; Rekomendasi AI ({review.decisions.length})
        </h2>
        {review.decisions.length === 0 ? (
          <div className="panel-muted">
            <p className="text-muted">
              Belum ada usulan keputusan tercatat. Saat wawancara berjalan, rekomendasi penting AI
              akan muncul di sini untuk Anda tinjau.
            </p>
          </div>
        ) : (
          <div className="stack-md">
            {review.decisions.map((dec) => (
              <article key={dec.id} className="panel-muted stack-sm">
                <div className="row-between">
                  <div className="row-wrap">
                    <span className="badge badge-accent mono-text">{dec.decision_code}</span>
                    <strong className="subsection-title">{dec.topic}</strong>
                  </div>
                  <StatusBadge status={dec.lifecycle_state} />
                </div>
                <p>
                  <strong>Usulan:</strong> {dec.proposal}
                </p>
                {dec.rationale && (
                  <span className="text-secondary">
                    <strong>Alasan:</strong> {dec.rationale}
                  </span>
                )}
                {dec.affected_documents.length > 0 && (
                  <span className="text-xs">
                    Dampak dokumen: {dec.affected_documents.join(", ")}
                  </span>
                )}

                {dec.lifecycle_state !== "APPROVED" && dec.lifecycle_state !== "REJECTED" && (
                  <div className="stack-sm">
                    <input
                      aria-label={`Catatan revisi untuk ${dec.decision_code}`}
                      className="input"
                      placeholder="Catatan revisi atau alasan penolakan (opsional)..."
                      value={revisionNote[dec.id] || ""}
                      onChange={(e) =>
                        setRevisionNote((prev) => ({ ...prev, [dec.id]: e.target.value }))
                      }
                    />
                    <div className="row-wrap">
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={working}
                        onClick={() => handleDecision(dec, "approve")}
                      >
                        <Check size={14} aria-hidden="true" /> Setujui Keputusan
                      </button>
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={working}
                        onClick={() => handleDecision(dec, "revise")}
                      >
                        Minta Revisi
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        disabled={working}
                        onClick={() => handleDecision(dec, "reject")}
                      >
                        <XCircle size={14} aria-hidden="true" /> Tolak
                      </button>
                    </div>
                  </div>
                )}
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <h2 className="section-title">
          Asumsi &amp; Rekomendasi Belum Terkonfirmasi di Dokumen ({review.assumptions.length})
        </h2>
        {review.assumptions.length === 0 ? (
          <div className="alert alert-success">
            <div className="alert-body">
              <CheckCircle2 size={17} className="alert-icon" aria-hidden="true" />
              <span>Tidak ada tag [ASUMSI] atau [REKOMENDASI AI] yang tersisa di dokumen.</span>
            </div>
          </div>
        ) : (
          <ul className="plain-list stack-sm">
            {review.assumptions.map((a, idx) => (
              <li key={idx} className="panel-muted stack-xs">
                <div className="row-wrap">
                  <span className="badge badge-warning">
                    <AlertTriangle size={12} aria-hidden="true" />
                    {a.tag}
                  </span>
                  <span className="text-xs mono-text">
                    {a.relative_path} (baris {a.line})
                  </span>
                </div>
                <div className="text-secondary">{a.text}</div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="panel stack-md">
        <h2 className="section-title">Konsekuensi &amp; Dampak Perubahan</h2>
        <p className="text-secondary">
          Status baseline approval: <strong>{review.approval_details.approval_state}</strong> —{" "}
          {review.approval_details.message}
        </p>
        {review.change_review.impacts.length > 0 && (
          <ul className="plain-list stack-sm">
            {review.change_review.impacts.map((imp, i) => (
              <li key={i} className="panel-muted row-wrap">
                <FileWarning size={16} className="text-muted" aria-hidden="true" />
                <span>
                  <strong>
                    [{imp.kind.toUpperCase()}] {imp.path}
                  </strong>{" "}
                  — berdampak ke: {imp.affected_documents.join(", ") || "tidak terpetakan"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="panel-hero stack-md" data-testid="project-fingerprint-approval">
        <div className="row-between">
          <div className="stack-xs">
            <span className="page-eyebrow">
              <Lock size={13} aria-hidden="true" /> Penguncian Integritas
            </span>
            <h2 className="section-title">Kunci Persetujuan Paket Proyek</h2>
            <span className="text-secondary">
              Mengikat persetujuan resmi ke seluruh isi file proyek saat ini ({review.approval_details.file_count} file).
            </span>
          </div>
          <StatusBadge
            status={review.approval_details.approval_state === "CURRENT" ? "APPROVED" : "UNDER_REVIEW"}
          />
        </div>
        <div className="field-group">
          <label htmlFor="fp-confirm" className="field-label">
            Sidik jari (fingerprint) dokumen saat ini
          </label>
          <input
            id="fp-confirm"
            className="input mono-text"
            value={fingerprintInput}
            onChange={(e) => setFingerprintInput(e.target.value)}
          />
        </div>
        <div>
          <button
            type="button"
            className="btn btn-primary btn-lg"
            disabled={working || !fingerprintInput.trim()}
            onClick={handleApproveFingerprint}
          >
            <CheckCircle2 size={17} aria-hidden="true" />
            Setujui Kondisi Proyek Saat Ini
          </button>
        </div>
      </section>
    </div>
  );
}
