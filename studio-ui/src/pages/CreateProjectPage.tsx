import React, { useState } from "react";
import { Check, CheckCircle2, FolderPlus, Sparkles } from "lucide-react";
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

const STARTER_PRESETS: Array<{
  id: string;
  label: string;
  tier: Tier;
  sampleName: string;
  sampleIdea: string;
}> = [
  {
    id: "umkm",
    label: "UMKM / Kuliner",
    tier: "Lite",
    sampleName: "Kedai Rasa Nusantara",
    sampleIdea: "Website profil kedai makanan dengan katalog menu, jam buka, lokasi peta, dan tombol pesan langsung lewat WhatsApp.",
  },
  {
    id: "portfolio",
    label: "Portofolio Kreatif",
    tier: "Lite",
    sampleName: "Studio Karya Visual",
    sampleIdea: "Website portofolio desainer & fotografer untuk menampilkan galeri karya, layanan, testimoni klien, dan formulir kontak.",
  },
  {
    id: "booking",
    label: "Jasa & Booking",
    tier: "Standard",
    sampleName: "Klinik Sehat Mandiri",
    sampleIdea: "Aplikasi reservasi jadwal layanan dengan login pelanggan, halaman admin kelola jadwal, dan pengingat WhatsApp.",
  },
  {
    id: "internal",
    label: "Dashboard Tim / Stok",
    tier: "Standard",
    sampleName: "Catatan Stok Gudang",
    sampleIdea: "Aplikasi internal tim dengan login staf & admin, dashboard ringkasan, pencatatan barang masuk-keluar, dan laporan bulanan.",
  },
  {
    id: "commerce",
    label: "Toko Online / SaaS",
    tier: "Full",
    sampleName: "Pasar Lokal Online",
    sampleIdea: "Toko online multi-role (pembeli, penjual, admin) dengan keranjang belanja, checkout pembayaran otomatis, dan pelacakan pesanan.",
  },
];

const TIER_OPTIONS: Array<{
  id: Tier;
  tag: string;
  title: string;
  desc: string;
  docs: string;
}> = [
  {
    id: "Lite",
    tag: "Paling Ringkas",
    title: "Cepat & Ringkas (Lite)",
    desc: "Website informasi, profil usaha, portofolio, atau halaman promosi tanpa login.",
    docs: "8 dokumen inti",
  },
  {
    id: "Standard",
    tag: "Paling Populer",
    title: "Aplikasi Kerja & Data (Standard)",
    desc: "Aplikasi dengan login pengguna, penyimpanan data, dashboard, atau pengelolaan tugas.",
    docs: "16 dokumen",
  },
  {
    id: "Full",
    tag: "Skala Penuh",
    title: "Skala Lengkap (Full)",
    desc: "Toko online dengan checkout/pembayaran, SaaS berlangganan, atau banyak peran pengguna.",
    docs: "17 dokumen lengkap",
  },
];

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
    <div className="focus-column stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">
            <FolderPlus size={14} aria-hidden="true" />
            Langkah Awal Proyek
          </span>
          <h1 className="page-title">Buat Proyek Perencanaan Baru</h1>
          <p className="page-subtitle">
            Cukup isi nama &amp; cerita ide dengan bahasa sehari-hari. Pengaturan teknis folder dan
            privasi sudah disiapkan otomatis secara aman.
          </p>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      <form className="panel stack-lg" onSubmit={handlePreview}>
        <div className="stack-xs" data-testid="starter-presets-panel">
          <span className="text-xs" style={{ fontWeight: 600 }}>
            Inspirasi cepat (opsional — klik untuk mengisi contoh):
          </span>
          <div className="preset-chip-row">
            {STARTER_PRESETS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                className="preset-chip"
                onClick={() => {
                  setDisplayName(preset.sampleName);
                  setSlug(slugifyName(preset.sampleName));
                  setSlugEdited(false);
                  setIdea(preset.sampleIdea);
                  setTier(preset.tier);
                  setPreview(null);
                }}
              >
                <span>{preset.label}</span>
                <span className="text-xs" style={{ color: "var(--accent-primary)" }}>
                  {preset.tier}
                </span>
              </button>
            ))}
          </div>
        </div>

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
          {slug && (
            <span className="field-help">
              Folder otomatis: <code className="mono-text">projects/{slug}</code> • Privasi:{" "}
              <strong>{privacyMode === "local-only" ? "Lokal saja" : privacyMode}</strong>
            </span>
          )}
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
          <div className="row-wrap">
            <button type="button" className="btn btn-soft btn-sm" onClick={handleRecommend}>
              <Sparkles size={15} aria-hidden="true" />
              Minta Rekomendasi Skala Paket dari Ide Ini
            </button>
          </div>
        </div>

        {recommendation && (
          <div className="alert alert-info alert-col" role="status">
            <div className="row-wrap">
              <Sparkles size={16} aria-hidden="true" />
              <strong>Rekomendasi: {recommendation.title}</strong>
              <span className="badge badge-info">{recommendation.document_count} dokumen</span>
            </div>
            <p className="text-secondary">{recommendation.reason_plain}</p>
            <ul className="compact-list">
              {recommendation.highlights.map((h, i) => (
                <li key={i}>{h}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="field-group">
          <span className="field-label">3. Pilih skala perencanaan</span>
          <div className="three-col-grid" role="radiogroup" aria-label="Pilih skala perencanaan">
            {TIER_OPTIONS.map((opt) => {
              const selected = tier === opt.id;
              return (
                <button
                  key={opt.id}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  className={`choice-card ${selected ? "selected" : ""}`}
                  onClick={() => {
                    setTier(opt.id);
                    setPreview(null);
                  }}
                >
                  <div className="stack-xs">
                    <div className="row-between">
                      <span className={selected ? "badge badge-accent" : "badge"}>{opt.tag}</span>
                      {selected && <Check size={15} color="var(--accent-primary)" aria-hidden="true" />}
                    </div>
                    <strong>{opt.title}</strong>
                    <span className="text-muted">{opt.desc}</span>
                    <span className="text-xs">{opt.docs}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        <details className="quiet-disclosure">
          <summary>
            <span>Pengaturan lanjutan: nama folder &amp; privasi</span>
            <span className="text-xs">Default aman: lokal saja</span>
          </summary>
          <div className="quiet-disclosure-body split-grid">
            <div className="field-group">
              <label htmlFor="project-slug" className="field-label">
                Nama folder proyek (huruf kecil, angka, tanda hubung)
              </label>
              <input
                id="project-slug"
                className="input mono-text"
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
                Proyek hanya dibuat di dalam folder kerja lokal yang diizinkan.
              </span>
            </div>

            <div className="field-group">
              <label htmlFor="privacy-select" className="field-label">
                Pengaturan awal privasi folder proyek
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
          </div>
        </details>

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
        <section className="panel panel-hero stack-md" data-testid="init-preview-panel">
          <div className="row-between">
            <h2 className="section-title">Konfirmasi Pembuatan Proyek</h2>
            <span className="badge badge-accent">Paket {preview.tier}</span>
          </div>
          <p className="text-secondary">
            Akan dibuat <strong>{preview.file_count} file</strong> template ({preview.required.length}{" "}
            dokumen wajib) di folder <code className="mono-text">{preview.destination}</code>. Template
            utama tetap aman dan belum ada dokumen yang disetujui otomatis.
          </p>
          <div className="field-group form-narrow">
            <label htmlFor="confirm-phrase" className="field-label">
              Kalimat konfirmasi ({preview.confirmation_phrase})
            </label>
            <input
              id="confirm-phrase"
              className="input mono-text"
              value={confirmationInput}
              onChange={(e) => setConfirmationInput(e.target.value)}
            />
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-primary btn-lg"
              disabled={loading || confirmationInput.trim() !== preview.confirmation_phrase}
              onClick={handleConfirmCreate}
            >
              <CheckCircle2 size={17} aria-hidden="true" />
              Buat Proyek Sekarang
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
