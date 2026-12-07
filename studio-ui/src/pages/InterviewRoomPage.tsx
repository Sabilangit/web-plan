import React, { useState } from "react";
import {
  Activity,
  Check,
  CheckCircle2,
  Circle,
  ClipboardList,
  Edit3,
  FileText,
  MessageSquare,
  Pause,
  Play,
  RefreshCw,
  Send,
  Sparkles,
  Square,
  X,
} from "lucide-react";
import { studioApi } from "../api/client";
import { useSessionStream } from "../hooks/useSessionStream";
import { AnswerKind, ProjectSummary, SessionInfo } from "../types/studio";
import { EmptyState, ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";
import { QuestionCard } from "../components/Interview/QuestionCard";

interface InterviewRoomPageProps {
  project: ProjectSummary;
  session: SessionInfo | null;
  onGoToAgentSetup: () => void;
  onGoToDocuments: () => void;
  onOpenDocument?: (relativePath: string) => void;
}

export function InterviewRoomPage({
  project,
  session: initialSession,
  onGoToAgentSetup,
  onGoToDocuments,
  onOpenDocument,
}: InterviewRoomPageProps) {
  const sessionId = initialSession?.id || null;
  const {
    session,
    activeQuestion,
    qaHistory,
    events,
    connection,
    progress,
    streamState,
    loading,
    error: streamError,
    refresh,
  } = useSessionStream(sessionId);

  const [submitting, setSubmitting] = useState(false);
  const [noteInput, setNoteInput] = useState("");
  const [editingQuestionId, setEditingQuestionId] = useState<string | null>(null);
  const [editFreeText, setEditFreeText] = useState("");
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  if (!sessionId) {
    return (
      <EmptyState
        title="Belum ada sesi wawancara aktif"
        description="Hubungkan AI agent yang sudah berjalan, jalankan agent CLI, atau gunakan Mode Mandiri agar wawancara bisa dimulai."
        action={
          <button type="button" className="btn btn-primary" onClick={onGoToAgentSetup}>
            Pilih &amp; Hubungkan AI Agent
          </button>
        }
      />
    );
  }

  if (loading && !session) {
    return <LoadingState message="Memuat Ruang Wawancara dan memulihkan riwayat..." />;
  }

  const handleSubmitAnswer = async (payload: {
    question_id: string;
    answer_kind: AnswerKind;
    selected_options: string[];
    free_text: string;
  }) => {
    try {
      setSubmitting(true);
      setActionError(null);
      await studioApi.submitAnswer(sessionId, payload);
      setActionSuccess(
        session?.mode === "manual"
          ? "Jawaban tersimpan ke draf dokumen."
          : "Jawaban terkirim ke AI agent."
      );
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal mengirim jawaban.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSaveEditedAnswer = async (questionId: string, existingOptions: string[]) => {
    try {
      setSubmitting(true);
      setActionError(null);
      await studioApi.updateAnswer(sessionId, questionId, {
        selected_options: existingOptions,
        free_text: editFreeText.trim(),
      });
      setEditingQuestionId(null);
      setActionSuccess("Koreksi jawaban disimpan dan dikirim sebagai catatan ke konteks AI.");
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal memperbarui jawaban.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartManualHere = async () => {
    try {
      setSubmitting(true);
      setActionError(null);
      await studioApi.startManualMode(sessionId);
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal memuat pertanyaan terpandu.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleControl = async (action: "pause" | "resume" | "stop") => {
    try {
      setActionError(null);
      if (action === "pause") await studioApi.pauseSession(sessionId);
      if (action === "resume") await studioApi.resumeSession(sessionId);
      if (action === "stop") await studioApi.stopSession(sessionId);
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal mengubah status sesi.");
    }
  };

  const handleSendNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteInput.trim()) return;
    try {
      setActionError(null);
      await studioApi.sendUserNote(sessionId, noteInput.trim());
      setNoteInput("");
      setActionSuccess("Catatan dikirim dan langsung terbaca oleh AI agent di giliran berikutnya.");
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal mengirim catatan.");
    }
  };

  const recommendations = events.filter((ev) => ev.event_type === "recommendation.shown");
  const activityFeed = events
    .filter((ev) =>
      ["document.updated", "decision.updated", "agent.stream", "user.note", "validation.completed"].includes(
        ev.event_type
      )
    )
    .slice(-6)
    .reverse();

  const isWaitingForAgent =
    !activeQuestion && (session?.status === "active" || session?.status === "waiting_agent");
  const answeredHistory = qaHistory.filter((q) => q.answer);

  return (
    <div className="focus-column stack-lg">
      <div className="interview-focus-strip">
        <div className="row-between">
          <div className="stack-xs">
            <div className="row-wrap">
              <span className="page-eyebrow">
                <MessageSquare size={14} aria-hidden="true" />
                Langkah 02 • {project.display_name}
              </span>
              {session?.mode === "manual" && <span className="badge badge-info">Mode Mandiri</span>}
              {session && <StatusBadge status={session.status} />}
            </div>
            <div className="row-wrap">
              <h1 className="section-title" style={{ fontFamily: "var(--font-display)", fontSize: 22 }}>
                Ruang Wawancara
              </h1>
              <span className="text-muted">
                • Topik: <strong>{(session?.current_topic || "ide").replace(/_/g, " ")}</strong>
              </span>
            </div>
          </div>

          <div className="row-wrap">
            {session?.status === "paused" ? (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => handleControl("resume")}>
                <Play size={14} aria-hidden="true" /> Lanjutkan
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                disabled={session?.status === "stopped"}
                onClick={() => handleControl("pause")}
              >
                <Pause size={14} aria-hidden="true" /> Jeda
              </button>
            )}
            <button
              type="button"
              className="btn btn-danger-quiet btn-sm"
              disabled={session?.status === "stopped"}
              onClick={() => handleControl("stop")}
            >
              <Square size={13} aria-hidden="true" /> Hentikan
            </button>
            <button type="button" className="btn btn-ghost btn-sm" onClick={refresh} title="Segarkan sesi">
              <RefreshCw size={14} aria-hidden="true" />
              <span className="sr-only">Segarkan</span>
            </button>
          </div>
        </div>

        {progress && (
          <div className="stack-xs">
            <div className="row-between text-xs">
              <span>
                Progres wawancara ({progress.questions_answered} jawaban tersimpan)
                {streamState === "reconnecting" ? " • Menyambung ulang..." : ""}
              </span>
              <strong>{progress.percent}%</strong>
            </div>
            <div className="progress-track" role="progressbar" aria-valuenow={progress.percent} aria-valuemin={0} aria-valuemax={100}>
              <div className="progress-fill" style={{ width: `${progress.percent}%` }} />
            </div>
          </div>
        )}
      </div>

      {(streamError || actionError) && (
        <ErrorBanner
          message={actionError || streamError || ""}
          onRetry={refresh}
          onDismiss={() => setActionError(null)}
        />
      )}
      {actionSuccess && (
        <SuccessBanner message={actionSuccess} onDismiss={() => setActionSuccess(null)} />
      )}

      {streamState === "reconnecting" && (
        <div className="alert alert-warning" role="status">
          <span>Koneksi pembaruan langsung sedang menyambung ulang. Jawaban Anda tetap tersimpan aman.</span>
        </div>
      )}

      <div className="stack-lg">
        {activeQuestion ? (
          <QuestionCard
            question={activeQuestion}
            submitting={submitting || session?.status === "paused" || session?.status === "stopped"}
            onSubmit={handleSubmitAnswer}
          />
        ) : (
          <div className="panel stack-md" data-testid="agent-thinking-panel">
            {session?.status === "paused" ? (
              <p className="text-secondary">
                Sesi wawancara sedang <strong>dijeda</strong>. Klik <strong>Lanjutkan</strong> kapan
                saja untuk meneruskan dari topik terakhir.
              </p>
            ) : session?.status === "completed" ? (
              <div className="stack-sm">
                <strong className="subsection-title">Seluruh topik wawancara telah selesai!</strong>
                <span className="text-secondary">
                  Lanjutkan ke Dokumen Rencana untuk meninjau &amp; melengkapi isi dokumen, lalu
                  setujui di Tinjau &amp; Setujui.
                </span>
                <div className="row-wrap">
                  <button type="button" className="btn btn-primary btn-sm" onClick={onGoToDocuments}>
                    Buka Dokumen Rencana
                  </button>
                </div>
              </div>
            ) : session?.status === "stopped" ? (
              <div className="stack-sm">
                <strong className="subsection-title">Sesi wawancara telah dihentikan.</strong>
                <span className="text-secondary">
                  Seluruh jawaban dan draf yang sudah dibuat tetap aman tersimpan. Anda dapat meninjau
                  dokumen atau memulai sesi baru kapan saja.
                </span>
                <div className="row-wrap">
                  <button type="button" className="btn btn-sm" onClick={onGoToDocuments}>
                    Buka Dokumen Rencana
                  </button>
                  <button type="button" className="btn btn-primary btn-sm" onClick={onGoToAgentSetup}>
                    Hubungkan Ulang Agent
                  </button>
                </div>
              </div>
            ) : session?.mode === "manual" ? (
              <div className="row-between">
                <div className="stack-xs">
                  <strong className="subsection-title">Mode Mandiri Siap Dilanjutkan</strong>
                  <span className="text-muted">
                    Klik tombol di samping untuk memunculkan pertanyaan terpandu berikutnya.
                  </span>
                </div>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  disabled={submitting}
                  onClick={() => void handleStartManualHere()}
                >
                  <ClipboardList size={14} aria-hidden="true" /> Muat Pertanyaan Berikutnya
                </button>
              </div>
            ) : (
              <div className="thinking-banner">
                <div className="thinking-dots" aria-hidden="true">
                  <span />
                  <span />
                  <span />
                </div>
                <div className="stack-xs input-grow">
                  <strong className="subsection-title">
                    {connection?.status === "connected" || connection?.status === "running"
                      ? "AI agent sedang berpikir dan menyusun pertanyaan berikutnya..."
                      : "Menunggu AI agent terhubung ke sesi ini..."}
                  </strong>
                  <span className="text-muted">
                    {isWaitingForAgent && connection?.status === "pending"
                      ? "Buka halaman Hubungkan AI Agent jika Anda belum mengirim pesan pembuka ke agent, atau coba Mode Mandiri."
                      : "Pertanyaan berikutnya akan muncul otomatis di sini begitu AI mengirimkannya."}
                  </span>
                </div>
                <div className="row-wrap">
                  <button type="button" className="btn btn-sm" onClick={onGoToAgentSetup}>
                    Cek Koneksi Agent
                  </button>
                </div>
              </div>
            )}
          </div>
        )}

        {recommendations.length > 0 && (
          <section className="stack-sm">
            <h2 className="subsection-title">Rekomendasi AI Terbaru</h2>
            {recommendations.slice(-2).map((rec) => {
              const p = rec.payload;
              return (
                <div key={rec.id} className="alert alert-info alert-col">
                  <div className="row-wrap">
                    <Sparkles size={16} aria-hidden="true" />
                    <strong>{String(p.title || "Rekomendasi AI")}</strong>
                    <span className="badge badge-info">Usulan (Belum Disetujui)</span>
                  </div>
                  <p className="text-secondary">{String(p.summary || "")}</p>
                  <div className="text-muted">
                    <strong>Saran utama:</strong> {String(p.recommended_option || "")} —{" "}
                    {String(p.rationale || "")}
                  </div>
                </div>
              );
            })}
          </section>
        )}

        <details className="quiet-disclosure">
          <summary>
            <span>Alur Topik Paket {project.tier} &amp; Aktivitas Terbaru</span>
            <span className="text-xs">
              {progress ? `${progress.current_topic_index + 1}/${progress.total_topics || progress.topics.length || 1} topik` : "Detail"}
            </span>
          </summary>
          <div className="quiet-disclosure-body stack-md">
            {progress && progress.topics.length > 0 ? (
              <ol className="topic-rail-list">
                {progress.topics.map((topic, index) => {
                  const isDone = index < progress.current_topic_index;
                  const isCurrent = index === progress.current_topic_index;
                  return (
                    <li
                      key={topic.id}
                      className={`topic-rail-item ${isDone ? "is-done" : ""} ${isCurrent ? "is-current" : ""}`}
                    >
                      {isDone ? (
                        <CheckCircle2 size={14} aria-hidden="true" />
                      ) : (
                        <Circle size={12} aria-hidden="true" />
                      )}
                      <span>{topic.label}</span>
                    </li>
                  );
                })}
              </ol>
            ) : (
              <p className="text-xs">Topik akan terisi otomatis begitu sesi aktif.</p>
            )}

            {activityFeed.length > 0 && (
              <div className="stack-xs" style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 12 }}>
                <div className="row-wrap">
                  <Activity size={14} color="var(--accent-primary)" aria-hidden="true" />
                  <strong className="subsection-title">Aktivitas Terbaru</strong>
                </div>
                <ul className="plain-list stack-xs" data-testid="live-activity-feed">
                  {activityFeed.map((ev) => {
                    const p = ev.payload || {};
                    const relPath = typeof p.relative_path === "string" ? p.relative_path : null;
                    let label = ev.event_type;
                    if (ev.event_type === "document.updated") {
                      label = `Dokumen diperbarui: ${relPath || "dokumen"}`;
                    } else if (ev.event_type === "decision.updated") {
                      label = `Usulan keputusan: ${String(p.decision_code || p.topic || "")}`;
                    } else if (ev.event_type === "user.note") {
                      label = `Catatan Anda: ${String(p.message || "").slice(0, 70)}`;
                    } else if (ev.event_type === "validation.completed") {
                      label = `Validasi selesai (${String(p.readiness_state || "OK")})`;
                    } else if (ev.event_type === "agent.stream") {
                      label = `AI: ${String(p.summary || "").slice(0, 70)}`;
                    }
                    return (
                      <li key={ev.id} className="panel-muted stack-xs" style={{ padding: "8px 10px" }}>
                        <span className="text-xs">{label}</span>
                        {relPath && onOpenDocument && (
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            style={{ alignSelf: "flex-start", padding: "2px 6px" }}
                            onClick={() => onOpenDocument(relPath)}
                          >
                            <FileText size={12} aria-hidden="true" /> Buka
                          </button>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}
          </div>
        </details>

        <details className="quiet-disclosure">
          <summary>
            <span>Riwayat Percakapan ({answeredHistory.length}) &amp; Catatan Tambahan</span>
            <span className="text-xs">Buka bila perlu koreksi</span>
          </summary>
          <div className="quiet-disclosure-body stack-md">
            {answeredHistory.length === 0 ? (
              <p className="text-muted">Belum ada tanya-jawab yang selesai.</p>
            ) : (
              <div className="qa-timeline">
                {answeredHistory.map((q, idx) => {
                  const isLast = idx === answeredHistory.length - 1;
                  const isEditingThis = editingQuestionId === q.id;
                  return (
                    <div key={q.id} className="qa-entry">
                      <div className="row-between">
                        <span className="text-xs">AI Partner • Pertanyaan #{q.sequence_no}</span>
                        {isLast && !isEditingThis && session?.status !== "stopped" && (
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm"
                            onClick={() => {
                              setEditingQuestionId(q.id);
                              setEditFreeText(q.answer?.free_text || "");
                            }}
                          >
                            <Edit3 size={13} aria-hidden="true" /> Koreksi Jawaban
                          </button>
                        )}
                      </div>
                      <strong>{q.prompt}</strong>
                      {isEditingThis ? (
                        <div className="stack-xs">
                          <textarea
                            aria-label="Koreksi teks jawaban"
                            className="textarea"
                            rows={2}
                            value={editFreeText}
                            onChange={(e) => setEditFreeText(e.target.value)}
                          />
                          <div className="row-wrap">
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={submitting}
                              onClick={() =>
                                void handleSaveEditedAnswer(q.id, q.answer?.selected_options || [])
                              }
                            >
                              <Check size={13} aria-hidden="true" /> Simpan Koreksi
                            </button>
                            <button
                              type="button"
                              className="btn btn-ghost btn-sm"
                              onClick={() => setEditingQuestionId(null)}
                            >
                              <X size={13} aria-hidden="true" /> Batal
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="qa-answer-bubble">
                          <strong>Jawaban Anda:</strong>{" "}
                          {q.answer?.selected_options?.join(", ")}{" "}
                          {q.answer?.free_text ? `— ${q.answer.free_text}` : ""}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            <form className="field-group" onSubmit={handleSendNote}>
              <label htmlFor="user-note-input" className="field-label">
                Kirim catatan tambahan atau koreksi kapan saja
              </label>
              <div className="row-wrap">
                <input
                  id="user-note-input"
                  className="input input-grow"
                  placeholder="Contoh: Tolong tambahkan catatan bahwa saya ingin tema warna hangat..."
                  value={noteInput}
                  onChange={(e) => setNoteInput(e.target.value)}
                />
                <button type="submit" className="btn btn-sm">
                  <Send size={14} aria-hidden="true" /> Kirim Catatan
                </button>
              </div>
            </form>
          </div>
        </details>
      </div>
    </div>
  );
}
