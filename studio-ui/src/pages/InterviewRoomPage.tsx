import React, { useState } from "react";
import { Pause, Play, RefreshCw, Sparkles, Square, Send } from "lucide-react";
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

  return (
    <div className="stack-lg">
      <div className="panel stack-md">
        <div className="row-between">
          <div className="stack-sm" style={{ gap: 4 }}>
            <div className="row-wrap">
              <h1 style={{ margin: 0, fontSize: 22 }}>Ruang Wawancara</h1>
              {session && <StatusBadge status={session.status} />}
              {connection && <StatusBadge status={connection.status} />}
            </div>
            <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
              Tahap: <strong>{session?.current_stage || "Discovery"}</strong> • Topik:{" "}
              <strong>{(session?.current_topic || "ide").replace(/_/g, " ")}</strong> • Koneksi
              langsung:{" "}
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
                <Play size={14} /> Lanjutkan
              </button>
            ) : (
              <button
                type="button"
                className="btn btn-sm"
                disabled={session?.status === "stopped"}
                onClick={() => handleControl("pause")}
              >
                <Pause size={14} /> Jeda
              </button>
            )}
            <button
              type="button"
              className="btn btn-danger btn-sm"
              disabled={session?.status === "stopped"}
              onClick={() => handleControl("stop")}
            >
              <Square size={14} /> Hentikan
            </button>
            <button type="button" className="btn btn-sm" onClick={refresh}>
              <RefreshCw size={14} /> Segarkan
            </button>
          </div>
        </div>

        {progress && (
          <div className="stack-sm">
            <div className="row-between" style={{ fontSize: 13 }}>
              <span>
                Progres wawancara ({progress.questions_answered} jawaban tersimpan)
              </span>
              <strong>{progress.percent}%</strong>
            </div>
            <div className="progress-track">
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
        <div className="alert alert-warning">
          <span>Koneksi pembaruan langsung sedang menyambung ulang. Jawaban Anda tetap tersimpan aman.</span>
        </div>
      )}

      {activeQuestion ? (
        <QuestionCard
          question={activeQuestion}
          submitting={submitting || session?.status === "paused" || session?.status === "stopped"}
          onSubmit={handleSubmitAnswer}
        />
      ) : (
        <div className="panel stack-md" data-testid="agent-thinking-panel">
          {session?.status === "paused" ? (
            <p style={{ margin: 0 }}>
              Sesi wawancara sedang <strong>dijeda</strong>. Klik <strong>Lanjutkan</strong> kapan saja
              untuk meneruskan dari topik terakhir.
            </p>
          ) : session?.status === "stopped" ? (
            <div className="stack-sm">
              <strong>Sesi wawancara telah dihentikan.</strong>
              <span style={{ fontSize: 14, color: "var(--ink-secondary)" }}>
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
            <div className="row-between">
              <div className="stack-sm" style={{ gap: 4 }}>
                <strong>
                  {connection?.status === "connected" || connection?.status === "running"
                    ? "AI agent sedang berpikir dan menyusun pertanyaan berikutnya..."
                    : "Menunggu AI agent terhubung ke sesi ini..."}
                </strong>
                <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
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
          <h2 style={{ margin: 0, fontSize: 17 }}>Rekomendasi AI Terbaru</h2>
          {recommendations.slice(-2).map((rec) => {
            const p = rec.payload;
            return (
              <div key={rec.id} className="alert alert-info" style={{ flexDirection: "column" }}>
                <div className="row-wrap">
                  <Sparkles size={16} />
                  <strong>{String(p.title || "Rekomendasi AI")}</strong>
                  <span className="badge badge-info">Usulan (Belum Disetujui)</span>
                </div>
                <p style={{ margin: 0, fontSize: 14 }}>{String(p.summary || "")}</p>
                <div style={{ fontSize: 13 }}>
                  <strong>Saran utama:</strong> {String(p.recommended_option || "")} —{" "}
                  {String(p.rationale || "")}
                </div>
              </div>
            );
          })}
        </section>
      )}

      <section className="panel stack-md">
        <h2 style={{ margin: 0, fontSize: 17 }}>Riwayat Percakapan ({qaHistory.length})</h2>
        {qaHistory.filter((q) => q.status === "answered").length === 0 ? (
          <p style={{ margin: 0, fontSize: 14, color: "var(--ink-muted)" }}>
            Belum ada tanya-jawab yang selesai.
          </p>
        ) : (
          <div className="stack-md">
            {qaHistory
              .filter((q) => q.answer)
              .map((q) => (
                <div key={q.id} className="panel-muted stack-sm">
                  <div style={{ fontSize: 13, color: "var(--ink-muted)" }}>
                    AI Agent • Pertanyaan #{q.sequence_no}
                  </div>
                  <strong>{q.prompt}</strong>
                  <div style={{ fontSize: 14, color: "var(--accent-primary)" }}>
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
              className="input"
              style={{ flex: 1, minWidth: 220 }}
              placeholder="Contoh: Oh ya, tolong tambahkan catatan bahwa saya ingin tema warna hangat..."
              value={noteInput}
              onChange={(e) => setNoteInput(e.target.value)}
            />
            <button type="submit" className="btn btn-sm">
              <Send size={14} /> Kirim Catatan
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
