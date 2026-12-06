import React, { useEffect, useState } from "react";
import { CheckCircle2, PackageCheck, RefreshCw, ShieldCheck } from "lucide-react";
import { studioApi } from "../api/client";
import { ProjectSummary, ReadinessReport } from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface HandoffPageProps {
  project: ProjectSummary;
}

export function HandoffPage({ project }: HandoffPageProps) {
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

  const load = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.readiness(project.slug);
      setReadiness(res);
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
      setSuccess("Verifikasi integritas paket handoff dan kecocokan sumber LULUS.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verifikasi paket handoff gagal.");
    } finally {
      setWorking(false);
    }
  };

  if (loading) return <LoadingState message="Menjalankan pemeriksaan kesiapan paket handoff..." />;
  if (!readiness) return error ? <ErrorBanner message={error} onRetry={load} /> : null;

  const isReady = readiness.state === "READY";

  return (
    <div className="stack-lg">
      <div className="page-header row-between">
        <div>
          <div className="row-wrap">
            <h1 className="page-title">Paket Siap Coding (Handoff)</h1>
            <StatusBadge status={readiness.state} />
          </div>
          <p className="page-subtitle">
            Paket akhir hanya dapat dibuat jika seluruh pemeriksaan resmi Web Plan Core berstatus
            Siap Diserahkan (READY).
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={load}>
          <RefreshCw size={14} /> Periksa Ulang
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 18 }}>Ringkasan Pemeriksaan Kesiapan</h2>
        <div className="split-grid">
          <div className="panel-muted stack-sm">
            <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>Status Kesiapan</span>
            <strong>{readiness.state}</strong>
          </div>
          <div className="panel-muted stack-sm">
            <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>Persetujuan Fingerprint</span>
            <strong>{readiness.approval_state}</strong>
          </div>
          <div className="panel-muted stack-sm">
            <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>Keterlacakan (Traceability)</span>
            <strong>{readiness.traceability_state}</strong>
          </div>
        </div>

        {readiness.findings.length > 0 && (
          <div className="stack-sm">
            <strong>Temuan yang Perlu Diselesaikan ({readiness.findings.length})</strong>
            {readiness.findings.map((f, i) => (
              <div key={i} className="panel-muted row-between">
                <div className="stack-sm" style={{ gap: 2 }}>
                  <div className="row-wrap">
                    <span
                      className={
                        f.severity === "BLOCKER"
                          ? "badge badge-danger"
                          : f.severity === "REVIEW"
                            ? "badge badge-warning"
                            : "badge badge-success"
                      }
                    >
                      {f.severity}
                    </span>
                    <strong>{f.rule_id}</strong>
                    {f.path && <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>{f.path}</span>}
                  </div>
                  <span style={{ fontSize: 13 }}>{f.message}</span>
                </div>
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
            ))}
          </div>
        )}
      </section>

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 18 }}>Buat &amp; Verifikasi Folder Handoff</h2>
        <div className="field-group" style={{ maxWidth: 420 }}>
          <label htmlFor="handoff-dest" className="field-label">
            Nama folder tujuan handoff
          </label>
          <input
            id="handoff-dest"
            className="input"
            value={destName}
            onChange={(e) => {
              setDestName(e.target.value);
              setPreview(null);
            }}
          />
        </div>

        <div className="row-wrap">
          <button type="button" className="btn" disabled={working} onClick={handlePreview}>
            Lihat Pratinjau Isi Paket
          </button>
          <button type="button" className="btn" disabled={working} onClick={handleVerify}>
            <ShieldCheck size={15} /> Verifikasi Paket yang Ada
          </button>
        </div>

        {preview && (
          <div className="panel-muted stack-md" data-testid="handoff-preview">
            <div className="row-between">
              <strong>Pratinjau Paket: {preview.destination}</strong>
              <StatusBadge status={preview.readiness} />
            </div>
            <div style={{ fontSize: 13 }}>
              Akan disertakan: <strong>{preview.included.length} file</strong> • Dikecualikan:{" "}
              <strong>{preview.excluded.length} item</strong>
            </div>

            {isReady ? (
              <div className="stack-sm">
                <label htmlFor="handoff-confirm" className="field-label">
                  Ketik konfirmasi persis: <code>{preview.confirmation_phrase}</code>
                </label>
                <input
                  id="handoff-confirm"
                  className="input"
                  value={confirmPhrase}
                  onChange={(e) => setConfirmPhrase(e.target.value)}
                />
                <div>
                  <button
                    type="button"
                    className="btn btn-primary"
                    disabled={working || confirmPhrase.trim() !== preview.confirmation_phrase}
                    onClick={handleCreate}
                  >
                    <PackageCheck size={16} /> Buat Paket Handoff Terverifikasi
                  </button>
                </div>
              </div>
            ) : (
              <div className="alert alert-warning">
                <span>
                  Pembuatan paket handoff dinonaktifkan sampai seluruh dokumen wajib disetujui,
                  approval proyek berstatus CURRENT, dan status kesiapan menjadi READY.
                </span>
              </div>
            )}
          </div>
        )}

        {createdResult && (
          <div className="alert alert-success" style={{ flexDirection: "column" }} data-testid="handoff-created">
            <div className="row-wrap">
              <CheckCircle2 size={18} />
              <strong>Paket Handoff Siap Digunakan!</strong>
            </div>
            <span>Lokasi folder: <code>{createdResult.destination}</code></span>
            <span>Jumlah file terverifikasi: {createdResult.file_count}</span>
          </div>
        )}

        {verifyResult && (
          <div className="alert alert-info" style={{ flexDirection: "column" }} data-testid="handoff-verified">
            <strong>Hasil Verifikasi Paket</strong>
            <span>Integritas hash paket: {verifyResult.verified ? "COCOK" : "GAGAL"}</span>
            <span>
              Kecocokan dengan sumber proyek saat ini:{" "}
              {verifyResult.source_verified === true
                ? "COCOK & MASIH READY"
                : verifyResult.source_verified === false
                  ? "BERUBAH"
                  : "Tidak diperiksa"}
            </span>
            <span>Lokasi: <code>{verifyResult.handoff_path}</code></span>
          </div>
        )}
      </section>
    </div>
  );
}
