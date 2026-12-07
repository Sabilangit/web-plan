import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  Columns2,
  Edit3,
  Eye,
  GitCompare,
  History,
  RotateCcw,
  Sparkles,
} from "lucide-react";
import { ApiError, studioApi } from "../api/client";
import { DocumentGroup, ProjectSummary, SessionInfo } from "../types/studio";
import { DesignSystemPreview } from "../components/Common/DesignSystemPreview";
import { MarkdownView } from "../components/Common/MarkdownView";
import { StructuredDocEditor } from "../components/Common/StructuredDocEditor";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface DocumentWorkspacePageProps {
  project: ProjectSummary;
  session: SessionInfo | null;
  initialDocumentPath?: string | null;
}

export function DocumentWorkspacePage({
  project,
  session,
  initialDocumentPath,
}: DocumentWorkspacePageProps) {
  const [groups, setGroups] = useState<DocumentGroup[]>([]);
  const [selectedPath, setSelectedPath] = useState<string>(
    initialDocumentPath || "01-project-brief.md"
  );
  const [docDetail, setDocDetail] = useState<{
    relative_path: string;
    title: string;
    plain_desc: string;
    status: string;
    sha256: string;
    content: string;
    placeholder_count: number;
    placeholder_lines: number[];
    history: Array<{
      id: string;
      sha256?: string;
      status: string;
      summary: string;
      actor: string;
      created_at: string;
    }>;
  } | null>(null);
  const [editing, setEditing] = useState(false);
  const [editMode, setEditMode] = useState<"markdown" | "form">("markdown");
  const [splitPreview, setSplitPreview] = useState(true);
  const [draftContent, setDraftContent] = useState("");
  const [pendingSwitchPath, setPendingSwitchPath] = useState<string | null>(null);
  const [externalUpdateNotice, setExternalUpdateNotice] = useState(false);
  const [conflictData, setConflictData] = useState<{
    message: string;
    actual_sha256: string;
    disk_content: string;
  } | null>(null);
  const [showHistory, setShowHistory] = useState(false);
  const [activeDiff, setActiveDiff] = useState<{
    snapshotId: string;
    createdAt: string;
    diff: string;
    hasDiff: boolean;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const loadList = async () => {
    const res = await studioApi.listDocuments(project.slug);
    setGroups(res.groups);
  };

  const loadDoc = async (relPath: string) => {
    try {
      setLoading(true);
      setError(null);
      setConflictData(null);
      setExternalUpdateNotice(false);
      setActiveDiff(null);
      const data = await studioApi.readDocument(project.slug, relPath);
      setDocDetail(data);
      setDraftContent(data.content);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membaca dokumen.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const target = initialDocumentPath || selectedPath;
    setSelectedPath(target);
    void loadList().then(() => loadDoc(target));
  }, [project.slug, initialDocumentPath]);

  // Auto-refresh when AI updates documents over SSE
  useEffect(() => {
    if (!session?.id || typeof EventSource === "undefined") return;
    let closed = false;
    const source = new EventSource(`/api/sessions/${encodeURIComponent(session.id)}/events`, {
      withCredentials: true,
    });
    const onDocUpdated = (raw: MessageEvent) => {
      if (closed) return;
      void loadList().catch(() => {});
      try {
        const ev = JSON.parse(raw.data) as { payload?: { relative_path?: string } };
        if (ev.payload?.relative_path === selectedPath) {
          if (editing) {
            setExternalUpdateNotice(true);
          } else {
            void loadDoc(selectedPath);
          }
        }
      } catch {
        // ignore parse errors
      }
    };
    source.addEventListener("document.updated", onDocUpdated);
    return () => {
      closed = true;
      source.close();
    };
  }, [session?.id, selectedPath, editing]);

  const hasUnsavedChanges = Boolean(editing && docDetail && draftContent !== docDetail.content);

  const handleSelect = (relPath: string) => {
    if (relPath === selectedPath) return;
    if (hasUnsavedChanges) {
      setPendingSwitchPath(relPath);
      return;
    }
    setSelectedPath(relPath);
    setSuccess(null);
    void loadDoc(relPath);
  };

  const confirmDiscardAndSwitch = () => {
    if (!pendingSwitchPath) return;
    const next = pendingSwitchPath;
    setPendingSwitchPath(null);
    setSelectedPath(next);
    setSuccess(null);
    void loadDoc(next);
  };

  const handleSave = async () => {
    if (!docDetail) return;
    try {
      setSaving(true);
      setError(null);
      setConflictData(null);
      await studioApi.updateDocument(project.slug, docDetail.relative_path, {
        content: draftContent,
        status: docDetail.status === "DISETUJUI" ? "MENUNGGU PERSETUJUAN" : docDetail.status,
        base_sha256: docDetail.sha256,
        summary: "Disunting lewat Ruang Dokumen Studio",
      });
      await loadList();
      await loadDoc(docDetail.relative_path);
      setSuccess("Perubahan dokumen berhasil disimpan.");
    } catch (err) {
      if (err instanceof ApiError && err.status === 409 && typeof err.detail === "object" && err.detail) {
        const d = err.detail as { message?: string; actual_sha256?: string; disk_content?: string };
        setConflictData({
          message: d.message || "Terjadi konflik perubahan file di disk.",
          actual_sha256: d.actual_sha256 || "",
          disk_content: d.disk_content || "",
        });
      } else {
        setError(err instanceof Error ? err.message : "Gagal menyimpan dokumen.");
      }
    } finally {
      setSaving(false);
    }
  };

  const handleApproveDoc = async () => {
    if (!docDetail) return;
    try {
      setSaving(true);
      setError(null);
      await studioApi.approveDocument(project.slug, docDetail.relative_path, {
        approved_by: "Pengguna",
        expected_sha256: docDetail.sha256,
      });
      await loadList();
      await loadDoc(docDetail.relative_path);
      setSuccess(`Dokumen '${docDetail.title}' telah Anda setujui.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyetujui dokumen.");
    } finally {
      setSaving(false);
    }
  };

  const handleAskAiRevise = async () => {
    if (!docDetail || !session) {
      setError("Hubungkan sesi AI agent terlebih dahulu untuk meminta bantuan revisi.");
      return;
    }
    try {
      await studioApi.sendUserNote(
        session.id,
        `Tolong bantu tinjau dan lengkapi bagian yang belum selesai di dokumen ${docDetail.title}.`,
        docDetail.relative_path
      );
      setSuccess("Permintaan revisi dikirim dan akan dibaca AI agent di giliran berikutnya.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengirim permintaan revisi.");
    }
  };

  const handleViewSnapshotDiff = async (snapshotId: string, createdAt: string) => {
    try {
      setError(null);
      const res = await studioApi.readSnapshot(project.slug, snapshotId);
      setActiveDiff({
        snapshotId,
        createdAt,
        diff: res.diff,
        hasDiff: res.has_diff,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membaca perbandingan versi snapshot.");
    }
  };

  const handleRestoreSnapshot = async (snapshotId: string) => {
    if (!docDetail) return;
    try {
      setSaving(true);
      setError(null);
      await studioApi.restoreSnapshot(project.slug, snapshotId, {
        base_sha256: docDetail.sha256,
        summary: "Dipulihkan dari riwayat snapshot di Studio",
      });
      setActiveDiff(null);
      await loadList();
      await loadDoc(docDetail.relative_path);
      setSuccess("Versi dokumen berhasil dipulihkan dari snapshot.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memulihkan versi snapshot.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">Langkah 04 • Ruang Dokumen</span>
          <h1 className="page-title">Dokumen Perencanaan Proyek</h1>
          <p className="page-subtitle">
            Semua dokumen dikelompokkan berdasarkan tahap perencanaan agar mudah dibaca, disunting
            dengan pratinjau langsung, dilihat riwayat versinya, dan disetujui.
          </p>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      {pendingSwitchPath && (
        <div className="alert alert-warning" role="alert" data-testid="unsaved-guard-banner">
          <div className="alert-body">
            <AlertTriangle size={17} className="alert-icon" aria-hidden="true" />
            <span>
              Anda memiliki perubahan yang belum disimpan di dokumen ini. Tetap pindah dan buang
              perubahan?
            </span>
          </div>
          <div className="row-wrap">
            <button type="button" className="btn btn-danger btn-sm" onClick={confirmDiscardAndSwitch}>
              Buang &amp; Pindah
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setPendingSwitchPath(null)}
            >
              Tetap Edit
            </button>
          </div>
        </div>
      )}

      {externalUpdateNotice && docDetail && (
        <div className="alert alert-info" role="status">
          <span>AI baru saja memperbarui dokumen ini di disk.</span>
          <button
            type="button"
            className="btn btn-sm"
            onClick={() => void loadDoc(docDetail.relative_path)}
          >
            Muat Versi Terbaru
          </button>
        </div>
      )}

      <div className="doc-workspace-grid">
        <aside className="panel doc-stage-sidebar stack-md" aria-label="Daftar tahap dan dokumen proyek">
          {groups.map((grp) => {
            const approvedInGroup = grp.documents.filter((d) => d.status === "DISETUJUI").length;
            return (
              <div key={grp.group_id} className="stack-xs">
                <div className="doc-stage-header">
                  <span>{grp.title}</span>
                  <span className="text-xs">
                    {approvedInGroup}/{grp.documents.length}
                  </span>
                </div>
                {grp.documents.map((doc) => {
                  const isActive = doc.relative_path === selectedPath;
                  return (
                    <button
                      key={doc.relative_path}
                      type="button"
                      className={`doc-nav-item ${isActive ? "selected" : ""}`}
                      aria-current={isActive ? "true" : undefined}
                      onClick={() => handleSelect(doc.relative_path)}
                    >
                      <strong className="subsection-title">{doc.title}</strong>
                      <div className="row-between">
                        <StatusBadge status={doc.status} />
                        {doc.requirement === "N/A" && (
                          <span className="text-xs">Opsional</span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            );
          })}
        </aside>

        <section className="panel stack-md" aria-live="polite">
          {loading ? (
            <LoadingState message="Membuka isi dokumen..." />
          ) : docDetail ? (
            <>
              <div className="row-between">
                <div className="stack-xs">
                  <div className="row-wrap">
                    <h2 className="section-title">{docDetail.title}</h2>
                    <StatusBadge status={docDetail.status} />
                  </div>
                  <span className="text-secondary">{docDetail.plain_desc}</span>
                </div>
                <div className="row-wrap">
                  <button
                    type="button"
                    className="btn btn-sm"
                    aria-expanded={showHistory}
                    onClick={() => setShowHistory((v) => !v)}
                  >
                    <History size={14} aria-hidden="true" /> Riwayat ({docDetail.history.length})
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => setEditing((v) => !v)}
                  >
                    {editing ? <Eye size={14} aria-hidden="true" /> : <Edit3 size={14} aria-hidden="true" />}
                    {editing ? "Mode Baca" : "Edit Manual"}
                  </button>
                  <button type="button" className="btn btn-soft btn-sm" onClick={handleAskAiRevise}>
                    <Sparkles size={14} aria-hidden="true" /> Minta AI Revisi
                  </button>
                  {docDetail.status !== "DISETUJUI" && docDetail.status !== "DILEWATI (TIDAK RELEVAN)" && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={saving}
                      onClick={handleApproveDoc}
                    >
                      <Check size={14} aria-hidden="true" /> Setujui Dokumen
                    </button>
                  )}
                </div>
              </div>

              {docDetail.placeholder_count > 0 && (
                <div className="alert alert-warning" role="status">
                  <div className="alert-body">
                    <AlertTriangle size={17} className="alert-icon" aria-hidden="true" />
                    <span>
                      Masih ada <strong>{docDetail.placeholder_count} bagian template</strong> yang
                      belum terisi (mis. baris {docDetail.placeholder_lines.slice(0, 5).join(", ")}).
                    </span>
                  </div>
                </div>
              )}

              {conflictData && (
                <div
                  className="alert alert-error alert-col"
                  role="alert"
                  data-testid="doc-conflict-banner"
                >
                  <div className="alert-body">
                    <AlertTriangle size={18} className="alert-icon" aria-hidden="true" />
                    <div className="stack-xs">
                      <strong>Konflik Perubahan Terdeteksi</strong>
                      <span>{conflictData.message} File di disk tidak ditimpa otomatis.</span>
                    </div>
                  </div>
                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-sm"
                      onClick={() => {
                        setDraftContent(conflictData.disk_content);
                        setConflictData(null);
                        void loadDoc(docDetail.relative_path);
                      }}
                    >
                      Muat Versi Terbaru dari Disk
                    </button>
                  </div>
                </div>
              )}

              {showHistory && (
                <div className="panel-muted stack-sm" data-testid="doc-history-panel">
                  <strong className="subsection-title">Riwayat Snapshot Perubahan</strong>
                  {docDetail.history.length === 0 ? (
                    <span className="text-muted">Belum ada snapshot tersimpan untuk dokumen ini.</span>
                  ) : (
                    docDetail.history.map((h) => (
                      <div key={h.id} className="row-between text-secondary">
                        <span>
                          {h.summary} <span className="text-muted">({h.actor})</span>{" "}
                          <span className="text-xs mono-text">• {h.created_at}</span>
                        </span>
                        <div className="row-wrap">
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => void handleViewSnapshotDiff(h.id, h.created_at)}
                          >
                            <GitCompare size={13} aria-hidden="true" /> Lihat Diff
                          </button>
                          <button
                            type="button"
                            className="btn btn-sm"
                            disabled={saving}
                            onClick={() => void handleRestoreSnapshot(h.id)}
                          >
                            <RotateCcw size={13} aria-hidden="true" /> Pulihkan
                          </button>
                        </div>
                      </div>
                    ))
                  )}

                  {activeDiff && (
                    <div className="stack-xs" style={{ marginTop: 8 }}>
                      <div className="row-between">
                        <strong className="text-xs">
                          Perbandingan terhadap snapshot {activeDiff.createdAt}
                        </strong>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => setActiveDiff(null)}
                        >
                          Tutup Diff
                        </button>
                      </div>
                      <pre className="code-block diff-block">
                        {activeDiff.hasDiff
                          ? activeDiff.diff
                          : "Isi snapshot sama persis dengan versi dokumen saat ini."}
                      </pre>
                    </div>
                  )}
                </div>
              )}

              {(docDetail.relative_path === "08-design-system.md" ||
                docDetail.relative_path === "06-visual-direction.md") && (
                <DesignSystemPreview content={editing ? draftContent : docDetail.content} />
              )}

              {editing ? (
                <div className="stack-md">
                  <div className="row-between">
                    <div className="row-wrap">
                      <div className="tablist-bar" role="tablist" aria-label="Mode penyuntingan dokumen">
                        <button
                          type="button"
                          role="tab"
                          aria-selected={editMode === "markdown"}
                          className="tab-btn"
                          onClick={() => setEditMode("markdown")}
                        >
                          Mode Markdown
                        </button>
                        <button
                          type="button"
                          role="tab"
                          aria-selected={editMode === "form"}
                          className="tab-btn"
                          onClick={() => setEditMode("form")}
                        >
                          Mode Formulir (Pemula)
                        </button>
                      </div>
                      <span className="text-xs">
                        {hasUnsavedChanges ? "Ada perubahan belum tersimpan" : "Siap disunting"}
                      </span>
                    </div>
                    {editMode === "markdown" && (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => setSplitPreview((v) => !v)}
                      >
                        <Columns2 size={14} aria-hidden="true" />
                        {splitPreview ? "Tutup Pratinjau Samping" : "Pratinjau Samping (Split)"}
                      </button>
                    )}
                  </div>

                  {editMode === "form" ? (
                    <StructuredDocEditor content={draftContent} onChange={setDraftContent} />
                  ) : (
                    <div className={splitPreview ? "editor-split-grid" : "stack-md"}>
                      <textarea
                        aria-label="Editor isi dokumen"
                        className="textarea textarea-code"
                        rows={18}
                        value={draftContent}
                        onChange={(e) => setDraftContent(e.target.value)}
                      />
                      {splitPreview && (
                        <div className="doc-reader-surface editor-preview-pane">
                          <MarkdownView content={draftContent} />
                        </div>
                      )}
                    </div>
                  )}

                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={saving}
                      onClick={handleSave}
                    >
                      {saving ? "Menyimpan..." : "Simpan Perubahan"}
                    </button>
                    <button
                      type="button"
                      className="btn"
                      onClick={() => {
                        setDraftContent(docDetail.content);
                        setEditing(false);
                      }}
                    >
                      Batalkan
                    </button>
                  </div>
                </div>
              ) : (
                <div className="doc-reader-surface">
                  <MarkdownView content={docDetail.content} />
                </div>
              )}
            </>
          ) : null}
        </section>
      </div>
    </div>
  );
}
