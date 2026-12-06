import React, { useEffect, useState } from "react";
import { Check, Edit3, Eye, History, Sparkles } from "lucide-react";
import { ApiError, studioApi } from "../api/client";
import { DocumentGroup, ProjectSummary, SessionInfo } from "../types/studio";
import { MarkdownView } from "../components/Common/MarkdownView";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";

interface DocumentWorkspacePageProps {
  project: ProjectSummary;
  session: SessionInfo | null;
}

export function DocumentWorkspacePage({ project, session }: DocumentWorkspacePageProps) {
  const [groups, setGroups] = useState<DocumentGroup[]>([]);
  const [selectedPath, setSelectedPath] = useState<string>("01-project-brief.md");
  const [docDetail, setDocDetail] = useState<{
    relative_path: string;
    title: string;
    plain_desc: string;
    status: string;
    sha256: string;
    content: string;
    placeholder_count: number;
    placeholder_lines: number[];
    history: Array<{ id: string; status: string; summary: string; actor: string; created_at: string }>;
  } | null>(null);
  const [editing, setEditing] = useState(false);
  const [draftContent, setDraftContent] = useState("");
  const [conflictData, setConflictData] = useState<{
    message: string;
    actual_sha256: string;
    disk_content: string;
  } | null>(null);
  const [showHistory, setShowHistory] = useState(false);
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
    void loadList().then(() => loadDoc(selectedPath));
  }, [project.slug]);

  const handleSelect = (relPath: string) => {
    setSelectedPath(relPath);
    void loadDoc(relPath);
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
      setSuccess("Permintaan revisi dikirim ke konteks sesi AI agent.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengirim permintaan revisi.");
    }
  };

  return (
    <div className="stack-lg">
      <div className="page-header">
        <h1 className="page-title">Dokumen Perencanaan Proyek</h1>
        <p className="page-subtitle">
          Dokumen dikelompokkan sesuai alur perencanaan agar mudah dipahami tanpa istilah teknis
          yang membingungkan.
        </p>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <div style={{ display: "grid", gridTemplateColumns: "minmax(260px, 320px) minmax(0, 1fr)", gap: 20, alignItems: "start" }}>
        <aside className="panel stack-md" style={{ padding: 16 }}>
          {groups.map((grp) => (
            <div key={grp.group_id} className="stack-sm">
              <strong style={{ fontSize: 13 }}>{grp.title}</strong>
              {grp.documents.map((doc) => {
                const isActive = doc.relative_path === selectedPath;
                return (
                  <button
                    key={doc.relative_path}
                    type="button"
                    className={`choice-card ${isActive ? "selected" : ""}`}
                    style={{ padding: "10px 12px" }}
                    onClick={() => handleSelect(doc.relative_path)}
                  >
                    <div className="stack-sm" style={{ gap: 4, width: "100%" }}>
                      <div className="row-between">
                        <strong style={{ fontSize: 13 }}>{doc.title}</strong>
                      </div>
                      <div className="row-between">
                        <StatusBadge status={doc.status} />
                        {doc.requirement === "N/A" && (
                          <span style={{ fontSize: 11, color: "var(--ink-muted)" }}>Opsional/Lewati</span>
                        )}
                      </div>
                    </div>
                  </button>
                );
              })}
            </div>
          ))}
        </aside>

        <section className="panel stack-md">
          {loading ? (
            <LoadingState message="Membuka isi dokumen..." />
          ) : docDetail ? (
            <>
              <div className="row-between">
                <div className="stack-sm" style={{ gap: 4 }}>
                  <div className="row-wrap">
                    <h2 style={{ margin: 0, fontSize: 20 }}>{docDetail.title}</h2>
                    <StatusBadge status={docDetail.status} />
                  </div>
                  <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                    {docDetail.plain_desc}
                  </span>
                </div>
                <div className="row-wrap">
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => setShowHistory((v) => !v)}
                  >
                    <History size={14} /> Riwayat ({docDetail.history.length})
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => setEditing((v) => !v)}
                  >
                    {editing ? <Eye size={14} /> : <Edit3 size={14} />}
                    {editing ? "Mode Baca" : "Edit Manual"}
                  </button>
                  <button type="button" className="btn btn-sm" onClick={handleAskAiRevise}>
                    <Sparkles size={14} /> Minta AI Revisi
                  </button>
                  {docDetail.status !== "DISETUJUI" && docDetail.status !== "DILEWATI (TIDAK RELEVAN)" && (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      disabled={saving}
                      onClick={handleApproveDoc}
                    >
                      <Check size={14} /> Setujui Dokumen
                    </button>
                  )}
                </div>
              </div>

              {docDetail.placeholder_count > 0 && (
                <div className="alert alert-warning">
                  <span>
                    Masih ada <strong>{docDetail.placeholder_count} bagian template</strong> yang
                    belum terisi (mis. baris {docDetail.placeholder_lines.slice(0, 5).join(", ")}).
                  </span>
                </div>
              )}

              {conflictData && (
                <div className="alert alert-error" style={{ flexDirection: "column" }} data-testid="doc-conflict-banner">
                  <strong>Konflik Perubahan Terdeteksi</strong>
                  <span>{conflictData.message} File di disk tidak ditimpa otomatis.</span>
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
                <div className="panel-muted stack-sm">
                  <strong>Riwayat Snapshot Perubahan</strong>
                  {docDetail.history.map((h) => (
                    <div key={h.id} className="row-between" style={{ fontSize: 13 }}>
                      <span>
                        {h.summary} ({h.actor})
                      </span>
                      <span style={{ color: "var(--ink-muted)" }}>{h.created_at}</span>
                    </div>
                  ))}
                </div>
              )}

              {editing ? (
                <div className="stack-md">
                  <textarea
                    aria-label="Editor isi dokumen"
                    className="textarea"
                    rows={18}
                    style={{ fontFamily: "var(--font-mono)", fontSize: 13 }}
                    value={draftContent}
                    onChange={(e) => setDraftContent(e.target.value)}
                  />
                  <div className="row-wrap">
                    <button
                      type="button"
                      className="btn btn-primary"
                      disabled={saving}
                      onClick={handleSave}
                    >
                      Simpan Perubahan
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
                <div className="panel-muted">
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
