import React, { useEffect, useState } from "react";
import { Check, CheckCircle2, ShieldAlert, XCircle } from "lucide-react";
import { studioApi } from "../api/client";
import { DecisionRecord, ProjectSummary } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface ReviewApprovalPageProps {
  project: ProjectSummary;
}

export function ReviewApprovalPage({ project }: ReviewApprovalPageProps) {
  const [loading, setLoading] = useState(true);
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
    }
  };

  const handleApproveFingerprint = async () => {
    if (!review) return;
    try {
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
    }
  };

  if (loading) return <LoadingState message="Memeriksa keputusan, asumsi, dan dampak perubahan..." />;
  if (!review) return error ? <ErrorBanner message={error} onRetry={load} /> : null;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <h1 className="page-title">Tinjauan &amp; Persetujuan Pengguna</h1>
        <p className="page-subtitle">
          AI hanya dapat memberi usulan. Keputusan dan dokumen baru resmi berlaku setelah Anda
          menyetujuinya secara eksplisit di sini.
        </p>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="panel stack-md">
        <div className="field-group" style={{ maxWidth: 340 }}>
          <label htmlFor="approver-label" className="field-label">
            Nama / label pemberi persetujuan
          </label>
          <input
            id="approver-label"
            className="input"
            value={approverName}
            onChange={(e) => setApproverName(e.target.value)}
          />
        </div>
      </section>

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 18 }}>
          Usulan Keputusan &amp; Rekomendasi AI ({review.decisions.length})
        </h2>
        {review.decisions.length === 0 ? (
          <p style={{ margin: 0, color: "var(--ink-muted)" }}>
            Belum ada usulan keputusan tercatat.
          </p>
        ) : (
          <div className="stack-md">
            {review.decisions.map((dec) => (
              <div key={dec.id} className="panel-muted stack-sm">
                <div className="row-between">
                  <div className="row-wrap">
                    <span className="badge">{dec.decision_code}</span>
                    <strong>{dec.topic}</strong>
                  </div>
                  <StatusBadge status={dec.lifecycle_state} />
                </div>
                <p style={{ margin: 0 }}>
                  <strong>Usulan:</strong> {dec.proposal}
                </p>
                {dec.rationale && (
                  <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                    Alasan: {dec.rationale}
                  </span>
                )}
                {dec.affected_documents.length > 0 && (
                  <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>
                    Dampak dokumen: {dec.affected_documents.join(", ")}
                  </span>
                )}

                {dec.lifecycle_state !== "APPROVED" && dec.lifecycle_state !== "REJECTED" && (
                  <div className="stack-sm">
                    <input
                      className="input"
                      placeholder="Catatan revisi atau penolakan (opsional)..."
                      value={revisionNote[dec.id] || ""}
                      onChange={(e) =>
                        setRevisionNote((prev) => ({ ...prev, [dec.id]: e.target.value }))
                      }
                    />
                    <div className="row-wrap">
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => handleDecision(dec, "approve")}
                      >
                        <Check size={14} /> Setujui Keputusan
                      </button>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => handleDecision(dec, "revise")}
                      >
                        Minta Revisi
                      </button>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDecision(dec, "reject")}
                      >
                        <XCircle size={14} /> Tolak
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 18 }}>
          Asumsi &amp; Rekomendasi Belum Terkonfirmasi di Dokumen ({review.assumptions.length})
        </h2>
        {review.assumptions.length === 0 ? (
          <p style={{ margin: 0, color: "var(--ink-muted)" }}>
            Tidak ada tag [ASUMSI] atau [REKOMENDASI AI] yang tersisa di dokumen.
          </p>
        ) : (
          <ul className="stack-sm" style={{ margin: 0, paddingLeft: 0, listStyle: "none" }}>
            {review.assumptions.map((a, idx) => (
              <li key={idx} className="panel-muted">
                <div className="row-wrap" style={{ marginBottom: 4 }}>
                  <span className="badge badge-warning">{a.tag}</span>
                  <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>
                    {a.relative_path} (baris {a.line})
                  </span>
                </div>
                <div style={{ fontSize: 14 }}>{a.text}</div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 18 }}>Konsekuensi &amp; Dampak Perubahan</h2>
        <p style={{ margin: 0, fontSize: 14, color: "var(--ink-secondary)" }}>
          Status baseline approval: <strong>{review.approval_details.approval_state}</strong> —{" "}
          {review.approval_details.message}
        </p>
        {review.change_review.impacts.length > 0 && (
          <div className="stack-sm">
            {review.change_review.impacts.map((imp, i) => (
              <div key={i} className="panel-muted">
                <strong>
                  [{imp.kind.toUpperCase()}] {imp.path}
                </strong>{" "}
                — berdampak ke: {imp.affected_documents.join(", ") || "tidak terpetakan"}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md" data-testid="project-fingerprint-approval">
        <div className="row-between">
          <div className="stack-sm" style={{ gap: 4 }}>
            <h2 style={{ margin: 0, fontSize: 18 }}>Kunci Persetujuan Paket Proyek</h2>
            <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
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
            className="input"
            style={{ fontFamily: "var(--font-mono)", fontSize: 12.5 }}
            value={fingerprintInput}
            onChange={(e) => setFingerprintInput(e.target.value)}
          />
        </div>
        <div>
          <button type="button" className="btn btn-primary" onClick={handleApproveFingerprint}>
            <CheckCircle2 size={16} />
            Setujui Kondisi Proyek Saat Ini
          </button>
        </div>
      </section>
    </div>
  );
}
