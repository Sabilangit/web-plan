import React, { useEffect, useRef, useState } from "react";
import {
  Check,
  Copy,
  FileText,
  FolderOpen,
  Image as ImageIcon,
  Maximize2,
  MessageSquarePlus,
  RefreshCw,
  Save,
  Sparkles,
  Trash2,
  UploadCloud,
  X,
} from "lucide-react";
import { studioApi } from "../api/client";
import {
  ProjectSummary,
  ReferenceItem,
  ReferenceListResponse,
  ReferenceScope,
  SessionInfo,
} from "../types/studio";
import {
  EmptyState,
  ErrorBanner,
  LoadingState,
  SuccessBanner,
} from "../components/Common/StateViews";

interface ReferencesPageProps {
  project: ProjectSummary | null;
  session: SessionInfo | null;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ReferencesPage({ project, session }: ReferencesPageProps) {
  const [scope, setScope] = useState<ReferenceScope>("global");
  const [data, setData] = useState<ReferenceListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [customLabel, setCustomLabel] = useState("");
  const [copiedPath, setCopiedPath] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const [previewItem, setPreviewItem] = useState<ReferenceItem | null>(null);
  const [editingNoteFor, setEditingNoteFor] = useState<string | null>(null);
  const [noteDraft, setNoteDraft] = useState<{ liked: string; avoid: string; notes: string }>({
    liked: "",
    avoid: "",
    notes: "",
  });
  const [savingNote, setSavingNote] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (scope === "project" && !project) {
      setScope("global");
    }
  }, [project, scope]);

  const load = async (targetScope: ReferenceScope = scope) => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.listReferences(
        targetScope,
        targetScope === "project" ? project?.slug : undefined
      );
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membaca isi folder referensi.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load(scope);
  }, [scope, project?.slug]);

  useEffect(() => {
    if (!previewItem) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setPreviewItem(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [previewItem]);

  const handleUploadFiles = async (fileList: FileList | File[]) => {
    const files = Array.from(fileList);
    if (files.length === 0) return;

    try {
      setUploading(true);
      setError(null);
      setSuccess(null);

      const uploadedNames: string[] = [];
      for (let i = 0; i < files.length; i += 1) {
        const file = files[i];
        const label = files.length === 1 && customLabel.trim() ? customLabel.trim() : undefined;
        const res = await studioApi.uploadReference(scope, file, {
          projectSlug: scope === "project" ? project?.slug : undefined,
          label,
        });
        uploadedNames.push(res.item.relative_path);
      }

      setCustomLabel("");
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await load(scope);
      setSuccess(
        uploadedNames.length === 1
          ? `Referensi tersimpan langsung di ${uploadedNames[0]}.`
          : `${uploadedNames.length} file referensi berhasil tersimpan ke folder.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengunggah file referensi.");
    } finally {
      setUploading(false);
    }
  };

  const openNoteEditor = (item: ReferenceItem) => {
    if (editingNoteFor === item.filename) {
      setEditingNoteFor(null);
      return;
    }
    setEditingNoteFor(item.filename);
    setNoteDraft({
      liked: item.note?.liked || "",
      avoid: item.note?.avoid || "",
      notes: item.note?.notes || "",
    });
  };

  const handleSaveNote = async (item: ReferenceItem) => {
    try {
      setSavingNote(true);
      setError(null);
      await studioApi.saveReferenceNote(item.scope, item.filename, {
        liked: noteDraft.liked,
        avoid: noteDraft.avoid,
        notes: noteDraft.notes,
        project_slug: item.project_slug || undefined,
      });
      setEditingNoteFor(null);
      await load(scope);
      setSuccess(`Catatan untuk '${item.filename}' berhasil disimpan dan otomatis terbaca AI.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan catatan referensi.");
    } finally {
      setSavingNote(false);
    }
  };

  const handleDelete = async (item: ReferenceItem) => {
    try {
      setError(null);
      await studioApi.deleteReference(
        item.scope,
        item.filename,
        item.project_slug || undefined
      );
      setConfirmDelete(null);
      if (editingNoteFor === item.filename) setEditingNoteFor(null);
      if (previewItem?.filename === item.filename && previewItem.scope === item.scope) {
        setPreviewItem(null);
      }
      await load(scope);
      setSuccess(`File '${item.filename}' telah dihapus dari folder ${data?.folder_relative || "references/"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menghapus file referensi.");
    }
  };

  const handleCopyPath = (relativePath: string) => {
    void navigator.clipboard?.writeText(relativePath);
    setCopiedPath(relativePath);
    window.setTimeout(() => {
      setCopiedPath((prev) => (prev === relativePath ? null : prev));
    }, 1800);
  };

  const handleNotifyAi = async (item: ReferenceItem) => {
    if (!session) {
      setError("Hubungkan sesi AI agent terlebih dahulu untuk mengirim referensi ke percakapan.");
      return;
    }
    const noteParts: string[] = [];
    if (item.note?.liked) noteParts.push(`Bagian disukai: ${item.note.liked}`);
    if (item.note?.avoid) noteParts.push(`Yang dihindari: ${item.note.avoid}`);
    if (item.note?.notes) noteParts.push(`Catatan: ${item.note.notes}`);
    const extra = noteParts.length > 0 ? ` (${noteParts.join(" | ")})` : "";
    try {
      setError(null);
      await studioApi.sendUserNote(
        session.id,
        `Saya mengunggah referensi visual di \`${item.relative_path}\`${extra}. Tolong jadikan acuan saat membahas tampilan dan arah desain.`
      );
      setSuccess(`Catatan referensi '${item.filename}' berhasil dikirim ke sesi AI agent.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengirim catatan referensi ke AI.");
    }
  };

  const handleScopeKeyDown = (event: React.KeyboardEvent) => {
    if (!project) return;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      setScope((prev) => (prev === "global" ? "project" : "global"));
    }
  };

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault();
    setDragActive(false);
    if (uploading) return;
    if (event.dataTransfer.files && event.dataTransfer.files.length > 0) {
      void handleUploadFiles(event.dataTransfer.files);
    }
  };

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Pustaka Visual • Folder references/</span>
          <h1 className="page-title">Referensi Desain &amp; Inspirasi</h1>
          <p className="page-subtitle">
            Unggah screenshot website yang Anda sukai, palet warna, mockup, atau contoh gaya visual,
            lalu tambahkan catatan singkat bagian yang disukai dan dihindari. File langsung tersimpan
            di folder <code className="mono-text">{data?.folder_relative || "references/"}</code> dan
            otomatis terbaca AI.
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => void load(scope)}>
          <RefreshCw size={14} aria-hidden="true" /> Segarkan Folder
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <section className="panel stack-md">
        <div className="row-between">
          <div
            className="tablist-bar"
            role="tablist"
            aria-label="Pilih folder tujuan referensi"
            onKeyDown={handleScopeKeyDown}
          >
            <button
              type="button"
              role="tab"
              aria-selected={scope === "global"}
              className="tab-btn"
              onClick={() => setScope("global")}
            >
              Folder Global (references/)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={scope === "project"}
              className="tab-btn"
              disabled={!project}
              title={
                project
                  ? `Simpan khusus di projects/${project.slug}/references/`
                  : "Pilih atau buat proyek dulu untuk mengunggah referensi khusus proyek"
              }
              onClick={() => setScope("project")}
            >
              {project ? `Khusus Proyek: ${project.display_name}` : "Khusus Proyek (Pilih Proyek Dulu)"}
            </button>
          </div>

          {data && (
            <span className="badge badge-accent mono-text" data-testid="references-folder-badge">
              <FolderOpen size={13} aria-hidden="true" />
              {data.folder_relative}
            </span>
          )}
        </div>

        <div className="field-group form-narrow">
          <label htmlFor="ref-custom-label" className="field-label">
            Nama file rapi (opsional — untuk unggah 1 file)
          </label>
          <input
            id="ref-custom-label"
            className="input"
            placeholder="Contoh: inspirasi-homepage atau contoh-warna-disuka"
            value={customLabel}
            onChange={(e) => setCustomLabel(e.target.value)}
            disabled={uploading}
          />
          <span className="field-help">
            Jika dikosongkan, Studio otomatis memakai nama asli file Anda dengan format yang aman.
          </span>
        </div>

        <div
          className={`upload-dropzone ${dragActive ? "is-dragging" : ""} ${uploading ? "is-busy" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(e) => {
            e.preventDefault();
            setDragActive(false);
          }}
          onDrop={handleDrop}
        >
          <div className="upload-dropzone-icon" aria-hidden="true">
            <UploadCloud size={26} />
          </div>
          <div className="stack-xs">
            <strong className="subsection-title">
              {uploading
                ? "Mengunggah referensi ke folder..."
                : "Tarik & lepas gambar atau PDF di sini"}
            </strong>
            <span className="text-secondary">
              Mendukung format <strong>PNG, JPG, WEBP, GIF, dan PDF</strong> (maks.{" "}
              {Math.round((data?.max_upload_bytes || 10 * 1024 * 1024) / (1024 * 1024))} MB per file).
              Bisa memilih beberapa file sekaligus.
            </span>
          </div>

          <input
            ref={fileInputRef}
            id="reference-file-input"
            type="file"
            accept=".png,.jpg,.jpeg,.webp,.gif,.pdf,image/png,image/jpeg,image/webp,image/gif,application/pdf"
            multiple
            className="sr-only-input"
            aria-label="Pilih file referensi gambar atau PDF"
            disabled={uploading}
            onChange={(e) => {
              if (e.target.files) {
                void handleUploadFiles(e.target.files);
              }
            }}
          />

          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-primary"
              disabled={uploading}
              onClick={() => fileInputRef.current?.click()}
            >
              <UploadCloud size={16} aria-hidden="true" />
              {uploading ? "Menyimpan..." : "Pilih File dari Komputer"}
            </button>
          </div>
        </div>
      </section>

      <section className="stack-md">
        <div className="row-between">
          <h2 className="section-title">
            Koleksi di {data?.folder_relative || "references/"} ({data?.items.length ?? 0} file)
          </h2>
          {data?.folder_path && (
            <span className="text-xs mono-text">Lokasi disk: {data.folder_path}</span>
          )}
        </div>

        {loading ? (
          <LoadingState message="Memuat koleksi referensi desain..." />
        ) : !data || data.items.length === 0 ? (
          <EmptyState
            icon={<ImageIcon size={28} aria-hidden="true" />}
            title="Belum ada gambar atau PDF referensi di folder ini"
            description="Tidak perlu bingung menjelaskan warna atau tata letak dengan istilah desain. Unggah screenshot website yang Anda sukai di atas agar AI langsung memahaminya."
            action={
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => fileInputRef.current?.click()}
              >
                <UploadCloud size={16} aria-hidden="true" />
                Unggah Referensi Pertama
              </button>
            }
          />
        ) : (
          <div className="ref-gallery-grid" data-testid="references-gallery">
            {data.items.map((item) => {
              const isConfirming = confirmDelete === item.filename;
              const isEditingNote = editingNoteFor === item.filename;
              const hasNote = Boolean(
                item.note?.liked || item.note?.avoid || item.note?.notes
              );
              return (
                <article key={item.relative_path} className="panel ref-card stack-sm">
                  <div className="stack-sm">
                    {item.is_image ? (
                      <button
                        type="button"
                        className="ref-thumb-btn"
                        aria-label={`Perbesar pratinjau ${item.filename}`}
                        onClick={() => setPreviewItem(item)}
                      >
                        <img
                          src={item.preview_url}
                          alt={item.filename}
                          className="ref-thumb-img"
                          loading="lazy"
                        />
                        <span className="ref-thumb-zoom" aria-hidden="true">
                          <Maximize2 size={14} />
                        </span>
                      </button>
                    ) : (
                      <a
                        href={item.preview_url}
                        target="_blank"
                        rel="noreferrer"
                        className="ref-pdf-preview"
                      >
                        <FileText size={32} aria-hidden="true" />
                        <span className="badge badge-info">Dokumen PDF</span>
                        <span className="text-xs">Klik untuk mengunduh / membuka</span>
                      </a>
                    )}

                    <div className="stack-xs">
                      <strong className="subsection-title ref-filename" title={item.filename}>
                        {item.filename}
                      </strong>
                      <div className="row-between text-xs">
                        <span className="mono-text">{item.relative_path}</span>
                        <span>{formatBytes(item.size_bytes)}</span>
                      </div>
                    </div>

                    {hasNote && !isEditingNote && (
                      <div className="ref-note-box stack-xs" data-testid={`ref-note-summary-${item.filename}`}>
                        {item.note?.liked && (
                          <div className="text-xs">
                            <strong>Disukai:</strong> {item.note.liked}
                          </div>
                        )}
                        {item.note?.avoid && (
                          <div className="text-xs">
                            <strong>Hindari:</strong> {item.note.avoid}
                          </div>
                        )}
                        {item.note?.notes && (
                          <div className="text-xs">
                            <strong>Catatan:</strong> {item.note.notes}
                          </div>
                        )}
                      </div>
                    )}

                    {isEditingNote && (
                      <div className="ref-note-editor stack-sm">
                        <div className="field-group">
                          <label htmlFor={`note-liked-${item.filename}`} className="text-xs">
                            <strong>Bagian yang disukai</strong>
                          </label>
                          <input
                            id={`note-liked-${item.filename}`}
                            className="input"
                            placeholder="Misal: warna hangat, tombol jelas, header rapi"
                            value={noteDraft.liked}
                            onChange={(e) => setNoteDraft((d) => ({ ...d, liked: e.target.value }))}
                          />
                        </div>
                        <div className="field-group">
                          <label htmlFor={`note-avoid-${item.filename}`} className="text-xs">
                            <strong>Yang tidak perlu ditiru</strong>
                          </label>
                          <input
                            id={`note-avoid-${item.filename}`}
                            className="input"
                            placeholder="Misal: animasi terlalu ramai atau teks terlalu kecil"
                            value={noteDraft.avoid}
                            onChange={(e) => setNoteDraft((d) => ({ ...d, avoid: e.target.value }))}
                          />
                        </div>
                        <div className="field-group">
                          <label htmlFor={`note-extra-${item.filename}`} className="text-xs">
                            <strong>Catatan tambahan (opsional)</strong>
                          </label>
                          <input
                            id={`note-extra-${item.filename}`}
                            className="input"
                            placeholder="Misal: jadikan inspirasi untuk halaman utama saja"
                            value={noteDraft.notes}
                            onChange={(e) => setNoteDraft((d) => ({ ...d, notes: e.target.value }))}
                          />
                        </div>
                        <div className="row-wrap">
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            disabled={savingNote}
                            onClick={() => void handleSaveNote(item)}
                          >
                            <Save size={13} aria-hidden="true" />
                            {savingNote ? "Menyimpan..." : "Simpan Catatan"}
                          </button>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => setEditingNoteFor(null)}
                          >
                            Batal
                          </button>
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="row-wrap ref-card-actions">
                    <button
                      type="button"
                      className="btn btn-sm"
                      aria-expanded={isEditingNote}
                      onClick={() => openNoteEditor(item)}
                    >
                      <MessageSquarePlus size={13} aria-hidden="true" />
                      {hasNote ? "Edit Catatan" : "Tambah Catatan"}
                    </button>

                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => handleCopyPath(item.relative_path)}
                    >
                      {copiedPath === item.relative_path ? (
                        <>
                          <Check size={13} aria-hidden="true" /> Tersalin
                        </>
                      ) : (
                        <>
                          <Copy size={13} aria-hidden="true" /> Salin Path
                        </>
                      )}
                    </button>

                    {session && (
                      <button
                        type="button"
                        className="btn btn-soft btn-sm"
                        onClick={() => void handleNotifyAi(item)}
                      >
                        <Sparkles size={13} aria-hidden="true" /> Beritahu AI
                      </button>
                    )}

                    {isConfirming ? (
                      <>
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={() => void handleDelete(item)}
                        >
                          Yakin Hapus?
                        </button>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => setConfirmDelete(null)}
                        >
                          Batal
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        aria-label={`Hapus ${item.filename}`}
                        onClick={() => setConfirmDelete(item.filename)}
                      >
                        <Trash2 size={14} aria-hidden="true" /> Hapus
                      </button>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>

      {previewItem && previewItem.is_image && (
        <div
          className="lightbox-backdrop"
          role="dialog"
          aria-modal="true"
          aria-label={`Pratinjau ${previewItem.filename}`}
          onClick={() => setPreviewItem(null)}
        >
          <div className="lightbox-dialog" onClick={(e) => e.stopPropagation()}>
            <div className="row-between">
              <div className="stack-xs">
                <strong className="subsection-title">{previewItem.filename}</strong>
                <span className="text-xs mono-text">
                  {previewItem.relative_path} • {formatBytes(previewItem.size_bytes)}
                </span>
              </div>
              <button
                type="button"
                className="btn btn-sm"
                aria-label="Tutup pratinjau"
                onClick={() => setPreviewItem(null)}
              >
                <X size={16} aria-hidden="true" /> Tutup
              </button>
            </div>
            <div className="lightbox-stage">
              <img
                src={previewItem.preview_url}
                alt={previewItem.filename}
                className="lightbox-img"
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
