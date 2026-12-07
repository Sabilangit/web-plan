import React, { useState } from "react";
import {
  CheckCircle2,
  Circle,
  MessageSquare,
  Pause,
  Play,
  RefreshCw,
  Send,
  Sparkles,
  Square,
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
}

export function InterviewRoomPage({
  project,
  session: initialSession,
  onGoToAgentSetup,
  onGoToDocuments,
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
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  if (!sessionId) {
    return (
      <EmptyState
        title="Belum ada sesi wawancara aktif"
        description="Hubungkan AI agent yang sudah berjalan atau jalankan agent CLI terlebih dahulu agar wawancara bisa dimulai."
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
      setActionSuccess("Jawaban terkirim ke AI agent.");
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal mengirim jawaban.");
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
      setActionSuccess("Catatan dikirim ke konteks sesi.");
      await refresh();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Gagal mengirim catatan.");
    }
  };

  const recommendations = events.filter((ev) => ev.event_type === "recommendation.shown");
  const isWaitingForAgent =
    !activeQuestion && (session?.status === "active" || session?.status === "waiting_agent");
  const answeredHistory = qaHistory.filter((q) => q.answer);

  return (
    <div className="stack-lg">
      <div className="panel stack-md">
        <div className="row-between">
          <div className="stack-xs">
            <div className="row-wrap">
              <span className="page-eyebrow">
                <MessageSquare size={14} aria-hidden="true" />
                Langkah 02 • Wawancara Proyek {project.display_name}
              </span>
            </div>
            <div className="row-wrap">
              <h1 className="page-title">Ruang Wawancara</h1>
              {session && <StatusBadge status={session.status} />}
              {connection && <StatusBadge status={connection.status} />}
            </div>
            <span className="text-muted">
              Tahap: <strong>{session?.current_stage || "Discovery"}</strong> • Topik:{" "}
              <strong>{(session?.current_topic || "ide").replace(/_/g, " ")}</strong> • Stream:{" "}
              {streamState === "connected"
                ? "Tersambung"
                : streamState === "reconnecting"
                  ? "Menyambung ulang..."
                  : "Siap"}
            </span>
          </div>

          <div className="row-wrap">
            {session?.status === "paused" ? (
              <button type="button" className="btn btn-primary btn-sm" onClick={() => handleControl("resume")}>
                <Play size={14} aria-hidden="true" /> Lanjutkan
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-sm"
                disabled={session?.status === "stopped"}
                onClick={() => handleControl("pause")}
              >
                <Pause size={14} aria-hidden="true" /> Jeda
              </button>
            )}
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={session?.status === "stopped"}
              onClick={() => handleControl("stop")}
            >
              <Square size={14} aria-hidden="true" /> Hentikan
            </button>
            <button type="button" className="btn btn-sm" onClick={refresh}>
              <RefreshCw size={14} aria-hidden="true" /> Segarkan
            </button>
          </div>
        </div>

        {progress && (
          <div className="stack-xs">
            <div className="row-between text-muted">
              <span>Progres wawancara ({progress.questions_answered} jawaban tersimpan)</span>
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

      <div className="interview-layout">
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
                        ? "Buka halaman Hubungkan AI Agent jika Anda belum mengirim pesan pembuka ke agent."
                        : "Pertanyaan berikutnya akan muncul otomatis di sini begitu AI mengirimkannya."}
                    </span>
                  </div>
                  <button type="button" className="btn btn-sm" onClick={onGoToAgentSetup}>
                    Cek Koneksi Agent
                  </button>
                </div>
              )}
            </div>
          )}

          {recommendations.length > 0 && (
            <section className="stack-sm">
              <h2 className="section-title">Rekomendasi AI Terbaru</h2>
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

          <section className="panel stack-md">
            <h2 className="section-title">Riwayat Percakapan ({answeredHistory.length})</h2>
            {answeredHistory.length === 0 ? (
              <p className="text-muted">Belum ada tanya-jawab yang selesai.</p>
            ) : (
              <div className="qa-timeline">
                {answeredHistory.map((q) => (
                  <div key={q.id} className="qa-entry">
                    <span className="text-xs">AI Partner • Pertanyaan #{q.sequence_no}</span>
                    <strong>{q.prompt}</strong>
                    <div className="qa-answer-bubble">
                      <strong>Jawaban Anda:</strong>{" "}
                      {q.answer?.selected_options?.join(", ")}{" "}
                      {q.answer?.free_text ? `— ${q.answer.free_text}` : ""}
                    </div>
                  </div>
                ))}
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
          </section>
        </div>

        <aside className="panel interview-rail stack-md" aria-label="Peta tahapan wawancara">
          <div className="stack-xs">
            <h2 className="subsection-title">Alur Topik Paket {project.tier}</h2>
            <span className="text-xs">
              AI menanyakan topik sesuai skala proyek tanpa mengulang informasi yang sudah dijawab.
            </span>
          </div>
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
        </aside>
      </div>
    </div>
  );
}
