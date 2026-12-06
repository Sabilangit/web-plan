import React, { useState } from "react";
import { Sparkles, CheckCircle2 } from "lucide-react";
import { studioApi } from "../api/client";
import { PrivacyMode, ProjectSummary, SessionInfo, Tier } from "../types/studio";
import { ErrorBanner } from "../components/Common/StateViews";

interface CreateProjectPageProps {
  onCreated: (project: ProjectSummary, session: SessionInfo) => void;
  onCancel: () => void;
}

function slugifyName(input: string): string {
  return input
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 48);
}

export function CreateProjectPage({ onCreated, onCancel }: CreateProjectPageProps) {
  const [displayName, setDisplayName] = useState("");
  const [slug, setSlug] = useState("");
  const [slugEdited, setSlugEdited] = useState(false);
  const [idea, setIdea] = useState("");
  const [tier, setTier] = useState<Tier>("Lite");
  const [privacyMode, setPrivacyMode] = useState<PrivacyMode>("local-only");
  const [recommendation, setRecommendation] = useState<{
    recommended_tier: Tier;
    title: string;
    reason_plain: string;
    document_count: number;
    highlights: string[];
  } | null>(null);
  const [preview, setPreview] = useState<{
    slug: string;
    tier: Tier;
    destination: string;
    file_count: number;
    required: string[];
    confirmation_phrase: string;
  } | null>(null);
  const [confirmationInput, setConfirmationInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleNameChange = (value: string) => {
    setDisplayName(value);
    if (!slugEdited) {
      setSlug(slugifyName(value));
    }
    setPreview(null);
  };

  const handleRecommend = async () => {
    try {
      setError(null);
      const rec = await studioApi.recommendTier(idea);
      setRecommendation(rec);
      setTier(rec.recommended_tier);
      setPreview(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menganalisis ide.");
    }
  };

  const handlePreview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!displayName.trim() || !slug.trim()) {
      setError("Isi nama proyek terlebih dahulu.");
      return;
    }
    try {
      setLoading(true);
      setError(null);
      const data = await studioApi.previewProjectInit({
        slug: slug.trim(),
        display_name: displayName.trim(),
        tier,
        privacy_mode: privacyMode,
        idea_summary: idea.trim(),
      });
      setPreview(data);
      setConfirmationInput(data.confirmation_phrase);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memeriksa rencana pembuatan proyek.");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmCreate = async () => {
    if (!preview) return;
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.createProject({
        slug: preview.slug,
        display_name: displayName.trim(),
        tier,
        privacy_mode: privacyMode,
        idea_summary: idea.trim(),
        confirmed: true,
        confirmation_phrase: confirmationInput.trim(),
      });
      onCreated(res.project, res.session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membuat proyek baru.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="stack-lg">
      <div className="page-header">
        <h1 className="page-title">Buat Proyek Perencanaan Baru</h1>
        <p className="page-subtitle">
          Ceritakan ide Anda terlebih dahulu. Tidak perlu memikirkan istilah teknis — sistem akan
          membantu memilihkan paket dokumen yang paling sederhana dan sesuai.
        </p>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <form className="panel stack-md" onSubmit={handlePreview}>
        <div className="field-group">
          <label htmlFor="project-name" className="field-label">
            1. Apa nama website atau aplikasi yang ingin dibuat?
          </label>
          <input
            id="project-name"
            className="input"
            type="text"
            placeholder="Contoh: Toko Kue Harmoni"
            value={displayName}
            onChange={(e) => handleNameChange(e.target.value)}
            required
          />
        </div>

        <div className="field-group">
          <label htmlFor="project-slug" className="field-label">
            Nama folder proyek (huruf kecil, angka, tanda hubung)
          </label>
          <input
            id="project-slug"
            className="input"
            type="text"
            placeholder="contoh: toko-kue-harmoni"
            value={slug}
            onChange={(e) => {
              setSlugEdited(true);
              setSlug(e.target.value);
              setPreview(null);
            }}
            required
          />
          <span className="field-help">
            Proyek hanya akan dibuat di dalam folder kerja lokal yang diizinkan.
          </span>
        </div>

        <div className="field-group">
          <label htmlFor="project-idea" className="field-label">
            2. Ceritakan ide aplikasi Anda dengan bahasa sehari-hari
          </label>
          <textarea
            id="project-idea"
            className="textarea"
            rows={4}
            placeholder="Contoh: Saya ingin website agar pelanggan bisa melihat katalog kue, tahu jadwal buka toko, dan langsung pesan lewat WhatsApp."
            value={idea}
            onChange={(e) => {
              setIdea(e.target.value);
              setPreview(null);
            }}
          />
          <div>
            <button type="button" className="btn btn-sm" onClick={handleRecommend}>
              <Sparkles size={15} />
              Minta Rekomendasi Skala Paket dari Ide Ini
            </button>
          </div>
        </div>

        {recommendation && (
          <div className="alert alert-info" style={{ flexDirection: "column" }}>
            <div className="row-wrap">
              <strong>Rekomendasi: {recommendation.title}</strong>
              <span className="badge badge-info">{recommendation.document_count} dokumen</span>
            </div>
            <p style={{ margin: 0, fontSize: 14 }}>{recommendation.reason_plain}</p>
            <ul style={{ margin: 0, paddingLeft: 20, fontSize: 13 }}>
              {recommendation.highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="field-group">
          <span className="field-label">3. Pilih skala perencanaan</span>
          <div className="split-grid">
            {(
              [
                {
                  id: "Lite" as Tier,
                  title: "Cepat & Ringkas (Lite)",
                  desc: "Website informasi, profil usaha, portofolio, atau halaman promosi tanpa login.",
                },
                {
                  id: "Standard" as Tier,
                  title: "Aplikasi Kerja & Data (Standard)",
                  desc: "Aplikasi dengan login pengguna, penyimpanan data, dashboard, atau pengelolaan tugas.",
                },
                {
                  id: "Full" as Tier,
                  title: "Skala Lengkap (Full)",
                  desc: "Toko online dengan checkout/pembayaran, SaaS berlangganan, atau banyak peran pengguna.",
                },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                type="button"
                className={`choice-card ${tier === opt.id ? "selected" : ""}`}
                onClick={() => {
                  setTier(opt.id);
                  setPreview(null);
                }}
              >
                <div className="stack-sm" style={{ gap: 4 }}>
                  <strong>{opt.title}</strong>
                  <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>{opt.desc}</span>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="field-group">
          <label htmlFor="privacy-select" className="field-label">
            4. Pengaturan awal privasi folder proyek
          </label>
          <select
            id="privacy-select"
            className="select"
            value={privacyMode}
            onChange={(e) => {
              setPrivacyMode(e.target.value as PrivacyMode);
              setPreview(null);
            }}
          >
            <option value="local-only">Simpan lokal di komputer saja (direkomendasikan)</option>
            <option value="private-git">Repository Git pribadi</option>
            <option value="public-git">Repository Git publik</option>
          </select>
        </div>

        <div className="row-between">
          <button type="button" className="btn btn-ghost" onClick={onCancel}>
            Kembali
          </button>
          <button type="submit" className="btn btn-primary" disabled={loading}>
            Periksa Rencana Folder Proyek
          </button>
        </div>
      </form>

      {preview && (
        <section className="panel stack-md" data-testid="init-preview-panel">
          <h2 style={{ margin: 0, fontSize: 18 }}>Konfirmasi Pembuatan Proyek</h2>
          <p style={{ margin: 0, color: "var(--ink-secondary)" }}>
            Akan dibuat <strong>{preview.file_count} file</strong> template paket{" "}
            <strong>{preview.tier}</strong> ({preview.required.length} dokumen wajib) di folder{" "}
            <code>{preview.destination}</code>. Template utama tetap aman dan belum ada dokumen yang
            disetujui otomatis.
          </p>
          <div className="field-group">
            <label htmlFor="confirm-phrase" className="field-label">
              Kalimat konfirmasi ({preview.confirmation_phrase})
            </label>
            <input
              id="confirm-phrase"
              className="input"
              value={confirmationInput}
              onChange={(e) => setConfirmationInput(e.target.value)}
            />
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-primary"
              disabled={loading || confirmationInput.trim() !== preview.confirmation_phrase}
              onClick={handleConfirmCreate}
            >
              <CheckCircle2 size={16} />
              Buat Proyek Sekarang
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
