import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  FileWarning,
  GitBranch,
  HelpCircle,
  Lock,
  XCircle,
} from "lucide-react";
import { studioApi } from "../api/client";
import { DecisionRecord, DocumentItem, ProjectSummary } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";
import { TraceabilityGraph } from "../components/Common/TraceabilityGraph";

interface ReviewApprovalPageProps {
  project: ProjectSummary;
  onOpenDocument?: (relativePath: string) => void;
  onOpenGlossary?: (initialQuery?: string) => void;
}

export function ReviewApprovalPage({
  project,
  onOpenDocument,
  onOpenGlossary,
}: ReviewApprovalPageProps) {
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [approverName, setApproverName] = useState("Pemilik Proyek");
  const [review, setReview] = useState<Awaited<ReturnType<typeof studioApi.reviewData>> | null>(null);
  const [fingerprintInput, setFingerprintInput] = useState("");
  const [revisionNote, setRevisionNote] = useState<Record<string, string>>({});
  const [showTraceability, setShowTraceability] = useState(false);
  const [traceData, setTraceData] = useState<Awaited<ReturnType<typeof studioApi.traceability>> | null>(
    null
  );
  const [changeRequests, setChangeRequests] = useState<
    Awaited<ReturnType<typeof studioApi.listChangeRequests>>["changes"]
  >([]);
  const [crSummary, setCrSummary] = useState("");
  const [crSourceFile, setCrSourceFile] = useState("01-project-brief.md");
  const [crReason, setCrReason] = useState("");
  const [crTransitionNote, setCrTransitionNote] = useState<Record<string, string>>({});

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await studioApi.reviewData(project.slug);
      setReview(data);
      setFingerprintInput(data.approval_details.fingerprint || "");
      try {
        const crRes = await studioApi.listChangeRequests(project.slug);
        if (Array.isArray(crRes.changes)) setChangeRequests(crRes.changes);
      } catch {
        // Optional when mocked in minimal tests
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat data tinjauan.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [project.slug]);

  const handleToggleTraceability = async () => {
    const next = !showTraceability;
    setShowTraceability(next);
    if (next && !traceData) {
      try {
        const res = await studioApi.traceability(project.slug);
        setTraceData(res);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat peta keterlacakan.");
      }
    }
  };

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

  const handleApproveDocInline = async (doc: DocumentItem) => {
    try {
      setWorking(true);
      setError(null);
      await studioApi.approveDocument(project.slug, doc.relative_path, {
        approved_by: approverName.trim() || "Pengguna",
        expected_sha256: doc.sha256 || undefined,
      });
      setSuccess(`Dokumen '${doc.title}' berhasil disetujui.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyetujui dokumen.");
    } finally {
      setWorking(false);
    }
  };

  const handleApproveConditional = async (decisionId: string) => {
    if (!review) return;
    try {
      setWorking(true);
      setError(null);
      await studioApi.approveConditional(project.slug, {
        decision_id: decisionId,
        expected_fingerprint: fingerprintInput.trim() || review.approval_details.fingerprint,
        approved_by: approverName.trim() || "Pengguna",
      });
      setSuccess(`Keputusan kondisional ${decisionId} berhasil disetujui.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyetujui keputusan kondisional.");
    } finally {
      setWorking(false);
    }
  };

  const handleCreateChangeRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!crSummary.trim() || !crReason.trim()) return;
    try {
      setWorking(true);
      setError(null);
      const res = await studioApi.createChangeRequest(project.slug, {
        summary: crSummary.trim(),
        source_files: [crSourceFile.trim() || "01-project-brief.md"],
        reason: crReason.trim(),
      });
      setCrSummary("");
      setCrReason("");
      setSuccess(`Permintaan perubahan ${res.change_id} dicatat ke 16-change-log.md.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mencatat Change Request.");
    } finally {
      setWorking(false);
    }
  };

  const handleTransitionChangeRequest = async (changeId: string, toState: string) => {
    try {
      setWorking(true);
      setError(null);
      await studioApi.transitionChangeRequest(project.slug, changeId, {
        to_state: toState,
        reason:
          (crTransitionNote[changeId] || "").trim() ||
          `Status diubah ke ${toState} oleh ${approverName.trim() || "Pengguna"}`,
      });
      setSuccess(`Change Request ${changeId} berpindah ke status ${toState}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memperbarui status Change Request.");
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

  const reviewableDocs = (review.documents || []).filter(
    (d) => d.requirement === "Required" || d.requirement === "Conditional"
  );
  const unapprovedDocs = reviewableDocs.filter((d) => d.status !== "DISETUJUI");
  const conditionalDecl = review.conditional?.declaration || null;
  const conditionalDecisionId =
    (conditionalDecl && (conditionalDecl.decision_id || conditionalDecl.id)) || "";
  const needsConditionalApproval =
    review.conditional &&
    review.conditional.state !== "NOT_APPLICABLE" &&
    review.conditional.state !== "APPROVED" &&
    Boolean(conditionalDecisionId);

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Langkah 05 • Tinjauan &amp; Persetujuan</span>
          <h1 className="page-title">Tinjauan &amp; Persetujuan Pengguna</h1>
          <p className="page-subtitle">
            AI hanya dapat memberi usulan. Dokumen, keputusan, dan paket proyek baru resmi berlaku
            setelah Anda meninjau dan menyetujuinya secara eksplisit di halaman ini.
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => void handleToggleTraceability()}>
          <GitBranch size={14} aria-hidden="true" />
          {showTraceability ? "Sembunyikan Keterlacakan" : "Lihat Peta Keterlacakan"}
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="review-stepper" aria-label="Urutan 3 langkah persetujuan">
        <div
          className={`review-step-card ${
            unapprovedDocs.length + pendingDecisionCount === 0 ? "is-done" : "is-active"
          }`}
        >
          <span className="journey-step-badge" aria-hidden="true">1</span>
          <div className="stack-xs">
            <strong className="journey-step-title">Dokumen &amp; Keputusan</strong>
            <span className="journey-step-desc">
              {unapprovedDocs.length + pendingDecisionCount === 0
                ? "Semua sudah disetujui"
                : `${unapprovedDocs.length} dokumen • ${pendingDecisionCount} keputusan menunggu`}
            </span>
          </div>
        </div>
        <div
          className={`review-step-card ${
            review.assumptions.length === 0
              ? "is-done"
              : unapprovedDocs.length + pendingDecisionCount === 0
                ? "is-active"
                : ""
          }`}
        >
          <span className="journey-step-badge" aria-hidden="true">2</span>
          <div className="stack-xs">
            <strong className="journey-step-title">Cek Tag [ASUMSI]</strong>
            <span className="journey-step-desc">
              {review.assumptions.length === 0
                ? "Bersih, tidak ada asumsi tersisa"
                : `${review.assumptions.length} catatan perlu dicek`}
            </span>
          </div>
        </div>
        <div
          className={`review-step-card ${
            review.approval_details.approval_state === "CURRENT"
              ? "is-done"
              : unapprovedDocs.length + pendingDecisionCount === 0 && review.assumptions.length === 0
                ? "is-active"
                : ""
          }`}
        >
          <span className="journey-step-badge" aria-hidden="true">3</span>
          <div className="stack-xs">
            <strong className="journey-step-title">Kunci Persetujuan</strong>
            <span className="journey-step-desc">
              {review.approval_details.approval_state === "CURRENT"
                ? `Terkunci (${review.approval_details.file_count} file)`
                : `${review.approval_details.file_count} file menunggu penguncian`}
            </span>
          </div>
        </div>
      </section>

      {showTraceability && (
        <section className="panel stack-md" data-testid="traceability-panel">
          <div className="row-between">
            <div className="row-wrap">
              <h2 className="section-title">Peta Keterlacakan (Traceability)</h2>
              {traceData && <StatusBadge status={traceData.state} />}
            </div>
            {onOpenGlossary && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onOpenGlossary("Traceability")}
              >
                <HelpCircle size={14} aria-hidden="true" /> Apa itu Traceability?
              </button>
            )}
          </div>
          {!traceData ? (
            <LoadingState message="Membaca grafik keterlacakan..." />
          ) : traceData.nodes.length === 0 ? (
            <p className="text-muted">
              Belum ada ID stabil (seperti GOAL-01, FEAT-01, PAGE-01) yang tercatat di dokumen.
            </p>
          ) : (
            <TraceabilityGraph
              nodes={traceData.nodes}
              edges={traceData.edges}
              onOpenDocument={onOpenDocument}
            />
          )}
        </section>
      )}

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

      {reviewableDocs.length > 0 && (
        <section className="panel stack-md" data-testid="review-document-queue">
          <div className="row-between">
            <h2 className="section-title">
              Antrean Persetujuan Dokumen Wajib ({reviewableDocs.length - unapprovedDocs.length}/
              {reviewableDocs.length} disetujui)
            </h2>
          </div>
          {unapprovedDocs.length === 0 ? (
            <div className="alert alert-success">
              <div className="alert-body">
                <CheckCircle2 size={17} className="alert-icon" aria-hidden="true" />
                <span>Seluruh dokumen wajib pada proyek ini sudah Anda setujui.</span>
              </div>
            </div>
          ) : (
            <ul className="plain-list stack-sm">
              {unapprovedDocs.map((doc) => (
                <li key={doc.relative_path} className="panel-muted row-between">
                  <div className="stack-xs">
                    <div className="row-wrap">
                      <strong className="subsection-title">{doc.title}</strong>
                      <StatusBadge status={doc.status} />
                    </div>
                    <span className="text-xs">
                      <code className="mono-text">{doc.relative_path}</code>
                      {doc.placeholder_count > 0
                        ? ` • Masih ada ${doc.placeholder_count} placeholder belum terisi`
                        : " • Bebas placeholder"}
                    </span>
                  </div>
                  <div className="row-wrap">
                    {onOpenDocument && (
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => onOpenDocument(doc.relative_path)}
                      >
                        Buka Dokumen <ArrowRight size={13} aria-hidden="true" />
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={working}
                      onClick={() => void handleApproveDocInline(doc)}
                    >
                      <Check size={14} aria-hidden="true" /> Setujui Dokumen
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {needsConditionalApproval && (
        <section className="panel stack-md" data-testid="conditional-approval-panel">
          <div className="row-between">
            <div className="stack-xs">
              <h2 className="section-title">Persetujuan Dokumen Kondisional (API)</h2>
              <span className="text-secondary">
                Pada Paket Standard, keputusan apakah proyek memerlukan dokumen API (
                <code className="mono-text">11-api-specification.md</code>) perlu persetujuan
                eksplisit Anda ({conditionalDecisionId}).
              </span>
            </div>
            <StatusBadge status={review.conditional.state} />
          </div>
          <div>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              disabled={working}
              onClick={() => void handleApproveConditional(conditionalDecisionId)}
            >
              <Check size={14} aria-hidden="true" /> Setujui Keputusan Kondisional ({conditionalDecisionId})
            </button>
          </div>
        </section>
      )}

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
              <li key={idx} className="panel-muted row-between">
                <div className="stack-xs">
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
                </div>
                {onOpenDocument && (
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => onOpenDocument(a.relative_path)}
                  >
                    Buka &amp; Perbaiki <ArrowRight size={13} aria-hidden="true" />
                  </button>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      <details className="quiet-disclosure">
        <summary>
          <span>Konsekuensi &amp; Dampak Perubahan ({review.change_review.impacts.length} dampak)</span>
          <span className="text-xs">Status baseline: {review.approval_details.approval_state}</span>
        </summary>
        <div className="quiet-disclosure-body stack-md">
          <p className="text-secondary" style={{ margin: 0 }}>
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
        </div>
      </details>

      <details className="quiet-disclosure" data-testid="change-request-panel">
        <summary>
          <span>Permintaan Perubahan / Change Request ({changeRequests.length})</span>
          <span className="text-xs">Gunakan bila ada revisi lingkup</span>
        </summary>
        <div className="quiet-disclosure-body stack-md">
          <span className="text-secondary">
            Catat perubahan lingkup di tengah jalan ke <code className="mono-text">16-change-log.md</code>{" "}
            dengan alur status terverifikasi (PROPOSED → UNDER_REVIEW → APPROVED → APPLIED → CLOSED).
          </span>

          <form className="panel-muted stack-sm" onSubmit={handleCreateChangeRequest}>
            <strong className="subsection-title">Ajukan Change Request Baru</strong>
            <div className="split-grid">
              <div className="field-group">
                <label htmlFor="cr-summary" className="field-label">Ringkasan perubahan</label>
                <input
                  id="cr-summary"
                  className="input"
                  placeholder="Contoh: Tambah fitur filter kategori produk"
                  value={crSummary}
                  onChange={(e) => setCrSummary(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label htmlFor="cr-source" className="field-label">Dokumen sumber utama</label>
                <input
                  id="cr-source"
                  className="input mono-text"
                  value={crSourceFile}
                  onChange={(e) => setCrSourceFile(e.target.value)}
                />
              </div>
            </div>
            <div className="field-group">
              <label htmlFor="cr-reason" className="field-label">Alasan / bukti perubahan</label>
              <input
                id="cr-reason"
                className="input"
                placeholder="Contoh: Pelanggan membutuhkan filter cepat saat katalog > 20 produk"
                value={crReason}
                onChange={(e) => setCrReason(e.target.value)}
              />
            </div>
            <div>
              <button
                type="submit"
                className="btn btn-primary btn-sm"
                disabled={working || !crSummary.trim() || !crReason.trim()}
              >
                Catat Change Request
              </button>
            </div>
          </form>

          {changeRequests.length > 0 && (
            <div className="stack-sm">
              {changeRequests.map((cr) => (
                <article key={cr.change_id} className="panel-muted stack-sm">
                  <div className="row-between">
                    <div className="row-wrap">
                      <span className="badge badge-accent mono-text">{cr.change_id}</span>
                      <strong className="subsection-title">{cr.summary}</strong>
                    </div>
                    <StatusBadge status={cr.current_state} />
                  </div>
                  {cr.source_files.length > 0 && (
                    <span className="text-xs mono-text">Sumber: {cr.source_files.join(", ")}</span>
                  )}
                  {cr.allowed_transitions.length > 0 && (
                    <div className="stack-xs">
                      <input
                        aria-label={`Catatan transisi untuk ${cr.change_id}`}
                        className="input"
                        placeholder="Catatan bukti / verifikasi transisi (opsional)..."
                        value={crTransitionNote[cr.change_id] || ""}
                        onChange={(e) =>
                          setCrTransitionNote((prev) => ({ ...prev, [cr.change_id]: e.target.value }))
                        }
                      />
                      <div className="row-wrap">
                        {cr.allowed_transitions.map((nextState) => (
                          <button
                            key={nextState}
                            type="button"
                            className={`btn btn-sm ${nextState === "APPROVED" || nextState === "APPLIED" ? "btn-primary" : ""}`}
                            disabled={working}
                            onClick={() => void handleTransitionChangeRequest(cr.change_id, nextState)}
                          >
                            → {nextState}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
      </details>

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
          <div className="row-wrap">
            {onOpenGlossary && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onOpenGlossary("Fingerprint")}
              >
                <HelpCircle size={14} aria-hidden="true" /> Apa itu sidik jari?
              </button>
            )}
            <StatusBadge
              status={review.approval_details.approval_state === "CURRENT" ? "APPROVED" : "UNDER_REVIEW"}
            />
          </div>
        </div>
        <div className="field-group">
          <label htmlFor="fp-confirm" className="field-label">
            Sidik jari (fingerprint) dokumen saat ini (otomatis terisi)
          </label>
          <input
            id="fp-confirm"
            className="input mono-text"
            value={fingerprintInput}
            onChange={(e) => setFingerprintInput(e.target.value)}
          />
          <span className="field-help">
            Anda tidak perlu mengubah kode ini — cukup klik tombol di bawah setelah semua dokumen sesuai.
          </span>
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
