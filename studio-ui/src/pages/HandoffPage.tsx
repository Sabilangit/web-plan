import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Copy,
  Download,
  FolderOutput,
  HelpCircle,
  PackageCheck,
  Printer,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { studioApi } from "../api/client";
import { ProjectSummary, ReadinessReport } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { SeverityBadge, StatusBadge } from "../components/Common/StatusBadge";

interface HandoffPageProps {
  project: ProjectSummary;
  onOpenDocument?: (relativePath: string) => void;
  onGoToReview?: () => void;
  onOpenGlossary?: (initialQuery?: string) => void;
}

export function HandoffPage({
  project,
  onOpenDocument,
  onGoToReview,
  onOpenGlossary,
}: HandoffPageProps) {
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [readiness, setReadiness] = useState<
    (ReadinessReport & { approval_details?: { approval_state: string; fingerprint: string; message: string } }) | null
  >(null);
  const [destName, setDestName] = useState(`${project.slug}-handoff`);
  const [preview, setPreview] = useState<Awaited<ReturnType<typeof studioApi.previewHandoff>> | null>(null);
  const [confirmPhrase, setConfirmPhrase] = useState("");
  const [createdResult, setCreatedResult] = useState<Awaited<ReturnType<typeof studioApi.createHandoff>> | null>(null);
  const [verifyResult, setVerifyResult] = useState<Awaited<ReturnType<typeof studioApi.verifyHandoff>> | null>(null);
  const [kickoffPrompt, setKickoffPrompt] = useState<string | null>(null);
  const [handoffExists, setHandoffExists] = useState(false);
  const [copiedPrompt, setCopiedPrompt] = useState(false);
  const [showPromptText, setShowPromptText] = useState(false);

  const loadPromptInfo = async (targetDest: string) => {
    try {
      const res = await studioApi.handoffKickoffPrompt(project.slug, targetDest);
      setKickoffPrompt(res.prompt);
      setHandoffExists(res.handoff_exists);
    } catch {
      // Non-critical helper; readiness section remains primary
    }
  };

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.readiness(project.slug);
      setReadiness(res);
      await loadPromptInfo(destName);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memeriksa kesiapan proyek.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, [project.slug]);

  const handleAcknowledge = async (findingId: string) => {
    if (!readiness?.fingerprint) return;
    try {
      setWorking(true);
      setError(null);
      await studioApi.acknowledgeFinding(project.slug, readiness.fingerprint, findingId, "Pengguna");
      setSuccess(`Catatan ${findingId} sudah dikonfirmasi.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengakui temuan.");
    } finally {
      setWorking(false);
    }
  };

  const handlePreview = async () => {
    try {
      setWorking(true);
      setError(null);
      const res = await studioApi.previewHandoff(project.slug, destName.trim());
      setPreview(res);
      setConfirmPhrase(res.confirmation_phrase);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat pratinjau paket handoff.");
    } finally {
      setWorking(false);
    }
  };

  const handleCreate = async () => {
    if (!preview) return;
    try {
      setWorking(true);
      setError(null);
      const res = await studioApi.createHandoff(
        project.slug,
        destName.trim(),
        true,
        confirmPhrase.trim()
      );
      setCreatedResult(res);
      setHandoffExists(true);
      setSuccess(`Paket siap coding berhasil dibuat dan terverifikasi di ${res.destination}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat paket handoff.");
    } finally {
      setWorking(false);
    }
  };

  const handleVerify = async () => {
    try {
      setWorking(true);
      setError(null);
      const res = await studioApi.verifyHandoff(project.slug, destName.trim(), true);
      setVerifyResult(res);
      setHandoffExists(true);
      setSuccess("Verifikasi integritas paket handoff dan kecocokan sumber LULUS.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verifikasi paket handoff gagal.");
    } finally {
      setWorking(false);
    }
  };

  const handleCopyPrompt = async () => {
    let promptText = kickoffPrompt;
    if (!promptText) {
      try {
        const res = await studioApi.handoffKickoffPrompt(project.slug, destName.trim());
        promptText = res.prompt;
        setKickoffPrompt(res.prompt);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal menyiapkan prompt coding.");
        return;
      }
    }
    void navigator.clipboard?.writeText(promptText);
    setCopiedPrompt(true);
    setSuccess("Prompt kickoff coding tersalin! Tempelkan ke AI Coding Agent beserta paket spesifikasi.");
    window.setTimeout(() => setCopiedPrompt(false), 2000);
  };

  if (loading) return <LoadingState message="Menjalankan pemeriksaan kesiapan paket handoff..." />;
  if (!readiness) return error ? <ErrorBanner message={error} onRetry={load} /> : null;

  const isReady = readiness.state === "READY";
  const canDownloadZip = Boolean(createdResult || verifyResult?.verified || handoffExists);
  const zipHref = studioApi.handoffZipUrl(project.slug, destName.trim() || `${project.slug}-handoff`);

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Langkah 06 • Serah Terima</span>
          <div className="row-wrap">
            <h1 className="page-title">Paket Siap Coding (Handoff)</h1>
            <StatusBadge status={readiness.state} />
          </div>
          <p className="page-subtitle">
            Paket akhir hanya dapat dibuat jika seluruh pemeriksaan resmi Web Plan Core berstatus
            Siap Diserahkan (READY).
          </p>
        </div>
        <div className="row-wrap">
          {onOpenGlossary && (
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => onOpenGlossary("Handoff")}
            >
              <HelpCircle size={14} aria-hidden="true" /> Apa itu Handoff?
            </button>
          )}
          <button type="button" className="btn btn-sm" onClick={load}>
            <RefreshCw size={14} aria-hidden="true" /> Periksa Ulang
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="panel stack-md">
        <h2 className="section-title">Ringkasan Pemeriksaan Kesiapan</h2>
        <div className="metric-grid">
          <div className="panel-muted stack-xs">
            <span className="text-xs">Status Kesiapan</span>
            <strong className="subsection-title">{readiness.state}</strong>
            <div>
              <StatusBadge status={readiness.state} />
            </div>
          </div>
          <div className="panel-muted stack-xs">
            <span className="text-xs">Persetujuan Fingerprint</span>
            <strong className="subsection-title">{readiness.approval_state}</strong>
            <span className="text-xs">
              {readiness.approval_state === "CURRENT"
                ? "Cocok dengan isi file terbaru"
                : "Perlu dikunci di halaman Tinjauan"}
            </span>
          </div>
          <div className="panel-muted stack-xs">
            <span className="text-xs">Keterlacakan (Traceability)</span>
            <strong className="subsection-title">{readiness.traceability_state}</strong>
            <span className="text-xs">Keterkaitan tujuan, fitur, dan kriteria</span>
          </div>
        </div>

        {readiness.findings.length > 0 ? (
          <div className="stack-sm">
            <strong className="subsection-title">
              Temuan yang Perlu Diselesaikan ({readiness.findings.length})
            </strong>
            <ul className="plain-list stack-sm">
              {readiness.findings.map((f, i) => (
                <li key={i} className="panel-muted row-between">
                  <div className="stack-xs">
                    <div className="row-wrap">
                      <SeverityBadge severity={f.severity} />
                      <strong className="mono-text">{f.rule_id}</strong>
                      {f.path && <span className="text-xs mono-text">{f.path}</span>}
                    </div>
                    <span className="text-secondary">{f.message}</span>
                  </div>
                  <div className="row-wrap">
                    {f.path && f.path.endsWith(".md") && onOpenDocument && (
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() => onOpenDocument(f.path!)}
                      >
                        Buka &amp; Perbaiki <ArrowRight size={13} aria-hidden="true" />
                      </button>
                    )}
                    {!f.path &&
                      (f.rule_id.includes("APPROVAL") ||
                        f.rule_id.includes("DECISION") ||
                        f.rule_id.includes("CONDITIONAL")) &&
                      onGoToReview && (
                        <button type="button" className="btn btn-sm" onClick={onGoToReview}>
                          Buka Tinjau &amp; Setujui <ArrowRight size={13} aria-hidden="true" />
                        </button>
                      )}
                    {f.acknowledgeable && f.severity === "REVIEW" && readiness.approval_state === "CURRENT" && (
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={working}
                        onClick={() => handleAcknowledge(f.finding_id)}
                      >
                        Akui Temuan
                      </button>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="alert alert-success">
            <div className="alert-body">
              <CheckCircle2 size={18} className="alert-icon" aria-hidden="true" />
              <span>Tidak ada temuan penghambat. Proyek Anda lulus seluruh validasi inti.</span>
            </div>
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <div className="stack-xs">
          <h2 className="section-title">Buat, Verifikasi &amp; Unduh Folder Handoff</h2>
          <p className="text-secondary">
            Folder handoff menyalin seluruh spesifikasi yang sudah disetujui bersama manifest hash
            SHA-256 agar AI coding agent menerima spesifikasi yang utuh dan terverifikasi.
          </p>
        </div>

        <div className="field-group form-narrow">
          <label htmlFor="handoff-dest" className="field-label">
            Nama folder tujuan handoff
          </label>
          <input
            id="handoff-dest"
            className="input mono-text"
            value={destName}
            onChange={(e) => {
              setDestName(e.target.value);
              setPreview(null);
            }}
          />
        </div>

        <div className="row-wrap">
          <button type="button" className="btn btn-soft" disabled={working} onClick={handlePreview}>
            <FolderOutput size={15} aria-hidden="true" /> Lihat Pratinjau Isi Paket
          </button>
          <button type="button" className="btn" disabled={working} onClick={handleVerify}>
            <ShieldCheck size={15} aria-hidden="true" /> Verifikasi Paket yang Ada
          </button>
          <a
            href={studioApi.proposalExportUrl(project.slug)}
            target="_blank"
            rel="noopener noreferrer"
            className="btn"
          >
            <Printer size={15} aria-hidden="true" /> Ekspor Proposal (HTML / PDF)
          </a>
          {canDownloadZip && (
            <a
              href={zipHref}
              download={`${destName.trim() || `${project.slug}-handoff`}.zip`}
              className="btn btn-primary"
              data-testid="handoff-download-zip"
            >
              <Download size={15} aria-hidden="true" /> Unduh Paket (.zip)
            </a>
          )}
        </div>

        {preview && (
          <div className="panel-muted stack-md" data-testid="handoff-preview">
            <div className="row-between">
              <strong className="subsection-title">Pratinjau Paket: {preview.destination}</strong>
              <StatusBadge status={preview.readiness} />
            </div>
            <div className="text-secondary">
              Akan disertakan: <strong>{preview.included.length} file</strong> • Dikecualikan:{" "}
              <strong>{preview.excluded.length} item</strong>
            </div>

            {isReady ? (
              <div className="stack-sm">
                <div className="field-group form-narrow">
                  <label htmlFor="handoff-confirm" className="field-label">
                    Ketik konfirmasi persis: <code className="mono-text">{preview.confirmation_phrase}</code>
                  </label>
                  <input
                    id="handoff-confirm"
                    className="input mono-text"
                    value={confirmPhrase}
                    onChange={(e) => setConfirmPhrase(e.target.value)}
                  />
                </div>
                <div>
                  <button
                    type="button"
                    className="btn btn-primary btn-lg"
                    disabled={working || confirmPhrase.trim() !== preview.confirmation_phrase}
                    onClick={handleCreate}
                  >
                    <PackageCheck size={17} aria-hidden="true" /> Buat Paket Handoff Terverifikasi
                  </button>
                </div>
              </div>
            ) : (
              <div className="alert alert-warning" role="status">
                <div className="alert-body">
                  <AlertTriangle size={18} className="alert-icon" aria-hidden="true" />
                  <span>
                    Pembuatan paket handoff dinonaktifkan sampai seluruh dokumen wajib disetujui,
                    approval proyek berstatus CURRENT, dan status kesiapan menjadi READY.
                  </span>
                </div>
              </div>
            )}
          </div>
        )}

        {createdResult && (
          <div className="alert alert-success alert-col" role="status" data-testid="handoff-created">
            <div className="row-between">
              <div className="alert-body">
                <CheckCircle2 size={18} className="alert-icon" aria-hidden="true" />
                <strong>Paket Handoff Siap Digunakan!</strong>
              </div>
              <a
                href={zipHref}
                download={`${destName.trim() || `${project.slug}-handoff`}.zip`}
                className="btn btn-primary btn-sm"
              >
                <Download size={14} aria-hidden="true" /> Unduh ZIP
              </a>
            </div>
            <div className="row-between">
              <span>
                Lokasi folder: <code className="mono-text">{createdResult.destination}</code>
              </span>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() => {
                  void navigator.clipboard?.writeText(createdResult.destination);
                  setSuccess("Path folder handoff tersalin ke clipboard.");
                }}
              >
                <Copy size={13} aria-hidden="true" /> Salin Path
              </button>
            </div>
            <span>Jumlah file terverifikasi: {createdResult.file_count}</span>
          </div>
        )}

        {verifyResult && (
          <div className="alert alert-info alert-col" role="status" data-testid="handoff-verified">
            <div className="alert-body">
              <ShieldCheck size={18} className="alert-icon" aria-hidden="true" />
              <strong>Hasil Verifikasi Paket</strong>
            </div>
            <span>Integritas hash paket: {verifyResult.verified ? "COCOK" : "GAGAL"}</span>
            <span>
              Kecocokan dengan sumber proyek saat ini:{" "}
              {verifyResult.source_verified === true
                ? "COCOK & MASIH READY"
                : verifyResult.source_verified === false
                  ? "BERUBAH"
                  : "Tidak diperiksa"}
            </span>
            <span>
              Lokasi: <code className="mono-text">{verifyResult.handoff_path}</code>
            </span>
          </div>
        )}
      </section>

      <section className="panel-hero stack-md" data-testid="handoff-kickoff-card">
        <div className="row-between">
          <div className="stack-xs">
            <span className="page-eyebrow">
              <Sparkles size={13} aria-hidden="true" /> Mulai Tahap Coding
            </span>
            <h2 className="section-title">Prompt Siap Coding (1-Klik)</h2>
            <p className="text-secondary">
              Salin instruksi awal ini dan tempelkan ke AI Coding Agent (Antigravity, Cursor,
              Claude Code, Codex, atau ChatGPT/Gemini Web bersama file ZIP handoff).
            </p>
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setShowPromptText((v) => !v)}
            >
              {showPromptText ? "Sembunyikan Teks" : "Lihat Isi Prompt"}
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => void handleCopyPrompt()}
            >
              {copiedPrompt ? (
                <>
                  <Check size={16} aria-hidden="true" /> Prompt Tersalin!
                </>
              ) : (
                <>
                  <Copy size={16} aria-hidden="true" /> Salin Prompt Coding
                </>
              )}
            </button>
          </div>
        </div>

        {showPromptText && kickoffPrompt && (
          <pre className="code-block">{kickoffPrompt}</pre>
        )}
      </section>
    </div>
  );
}
