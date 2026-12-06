import React, { useEffect, useState } from "react";
import { HelpCircle, Sparkles, Check, Send } from "lucide-react";
import { AnswerKind, InterviewQuestion } from "../../types/studio";

interface QuestionCardProps {
  question: InterviewQuestion;
  submitting: boolean;
  onSubmit: (payload: {
    question_id: string;
    answer_kind: AnswerKind;
    selected_options: string[];
    free_text: string;
  }) => Promise<void>;
}

export function QuestionCard({ question, submitting, onSubmit }: QuestionCardProps) {
  const [selectedSingle, setSelectedSingle] = useState<string>("");
  const [selectedMulti, setSelectedMulti] = useState<string[]>([]);
  const [freeText, setFreeText] = useState("");
  const [otherMode, setOtherMode] = useState(false);

  useEffect(() => {
    setSelectedSingle("");
    setSelectedMulti([]);
    setFreeText("");
    setOtherMode(false);
  }, [question.id]);

  const toggleMulti = (label: string) => {
    setOtherMode(false);
    setSelectedMulti((prev) =>
      prev.includes(label) ? prev.filter((x) => x !== label) : [...prev, label]
    );
  };

  const handlePrimarySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (question.question_type === "single_choice") {
      if (otherMode && freeText.trim()) {
        await onSubmit({
          question_id: question.id,
          answer_kind: "other",
          selected_options: [],
          free_text: freeText.trim(),
        });
        return;
      }
      if (!selectedSingle) return;
      await onSubmit({
        question_id: question.id,
        answer_kind: "choice",
        selected_options: [selectedSingle],
        free_text: freeText.trim(),
      });
      return;
    }

    if (question.question_type === "multiple_choice") {
      if (otherMode && freeText.trim() && selectedMulti.length === 0) {
        await onSubmit({
          question_id: question.id,
          answer_kind: "other",
          selected_options: [],
          free_text: freeText.trim(),
        });
        return;
      }
      if (selectedMulti.length === 0 && !freeText.trim()) return;
      await onSubmit({
        question_id: question.id,
        answer_kind: "multiple",
        selected_options: selectedMulti,
        free_text: freeText.trim(),
      });
      return;
    }

    if (question.question_type === "text") {
      if (!freeText.trim()) return;
      await onSubmit({
        question_id: question.id,
        answer_kind: "text",
        selected_options: [],
        free_text: freeText.trim(),
      });
      return;
    }

    if (question.question_type === "recommendation") {
      await onSubmit({
        question_id: question.id,
        answer_kind: "choice",
        selected_options: selectedSingle ? [selectedSingle] : ["Terima Rekomendasi"],
        free_text: freeText.trim(),
      });
      return;
    }

    if (question.question_type === "info") {
      await onSubmit({
        question_id: question.id,
        answer_kind: "confirm",
        selected_options: ["Dimengerti"],
        free_text: freeText.trim(),
      });
    }
  };

  const confirmItems = Array.isArray(question.metadata?.items)
    ? (question.metadata.items as string[])
    : [];

  return (
    <form className="panel stack-md" onSubmit={handlePrimarySubmit} data-testid="active-question-card">
      <div className="row-between">
        <span className="badge badge-info">Pertanyaan #{question.sequence_no}</span>
        <span style={{ fontSize: 12, color: "var(--ink-muted)" }}>
          Topik: {question.topic.replace(/_/g, " ")}
        </span>
      </div>

      <div className="stack-sm">
        <h3 style={{ margin: 0, fontSize: 18, lineHeight: 1.4 }}>{question.prompt}</h3>
        {question.helper_text && (
          <p style={{ margin: 0, color: "var(--ink-secondary)", fontSize: 14 }}>
            {question.helper_text}
          </p>
        )}
      </div>

      {confirmItems.length > 0 && (
        <ul className="panel-muted" style={{ margin: 0, paddingLeft: 28 }}>
          {confirmItems.map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
        </ul>
      )}

      {question.question_type === "single_choice" && (
        <div className="stack-sm" role="radiogroup" aria-label={question.prompt}>
          {question.options.map((opt) => {
            const isSelected = !otherMode && selectedSingle === opt.label;
            return (
              <button
                key={opt.id || opt.label}
                type="button"
                role="radio"
                aria-checked={isSelected}
                className={`choice-card ${isSelected ? "selected" : ""}`}
                onClick={() => {
                  setOtherMode(false);
                  setSelectedSingle(opt.label);
                }}
              >
                <span style={{ fontWeight: 700 }}>{isSelected ? "●" : "○"}</span>
                <div className="stack-sm" style={{ gap: 2 }}>
                  <strong>{opt.label}</strong>
                  {opt.description && (
                    <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                      {opt.description}
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      )}

      {question.question_type === "multiple_choice" && (
        <div className="stack-sm" role="group" aria-label={question.prompt}>
          {question.options.map((opt) => {
            const isSelected = selectedMulti.includes(opt.label);
            return (
              <button
                key={opt.id || opt.label}
                type="button"
                aria-pressed={isSelected}
                className={`choice-card ${isSelected ? "selected" : ""}`}
                onClick={() => toggleMulti(opt.label)}
              >
                <span style={{ fontWeight: 700 }}>{isSelected ? "☑" : "☐"}</span>
                <div className="stack-sm" style={{ gap: 2 }}>
                  <strong>{opt.label}</strong>
                  {opt.description && (
                    <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                      {opt.description}
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      )}

      {question.question_type === "recommendation" && question.options.length > 0 && (
        <div className="stack-sm">
          {question.options.map((opt) => {
            const isSelected = selectedSingle === opt.label;
            return (
              <button
                key={opt.id || opt.label}
                type="button"
                className={`choice-card ${isSelected ? "selected" : ""}`}
                onClick={() => setSelectedSingle(opt.label)}
              >
                <Sparkles size={16} color="var(--accent-primary)" />
                <div className="stack-sm" style={{ gap: 2 }}>
                  <strong>{opt.label}</strong>
                  {opt.description && (
                    <span style={{ fontSize: 13, color: "var(--ink-secondary)" }}>
                      {opt.description}
                    </span>
                  )}
                </div>
              </button>
            );
          })}
        </div>
      )}

      {question.question_type === "confirmation" && (
        <div className="stack-md">
          <div className="field-group">
            <label htmlFor="confirm-note" className="field-label">
              Catatan atau bagian yang perlu dikoreksi (opsional)
            </label>
            <textarea
              id="confirm-note"
              className="textarea"
              rows={2}
              placeholder="Contoh: Sudah sesuai, lanjutkan — atau tuliskan bagian yang ingin diubah."
              value={freeText}
              onChange={(e) => setFreeText(e.target.value)}
            />
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-primary"
              disabled={submitting}
              onClick={() =>
                onSubmit({
                  question_id: question.id,
                  answer_kind: "confirm",
                  selected_options: ["Setuju & Lanjutkan"],
                  free_text: freeText.trim(),
                })
              }
            >
              <Check size={16} />
              Setuju &amp; Lanjutkan
            </button>
            <button
              type="button"
              className="btn"
              disabled={submitting}
              onClick={() =>
                onSubmit({
                  question_id: question.id,
                  answer_kind: "revise",
                  selected_options: ["Perlu Revisi"],
                  free_text: freeText.trim() || "Mohon perbaiki ringkasan ini.",
                })
              }
            >
              Perlu Revisi
            </button>
          </div>
        </div>
      )}

      {question.question_type !== "confirmation" && (
        <>
          {(question.question_type === "text" || question.allow_free_text || otherMode) && (
            <div className="field-group">
              <label htmlFor="answer-free-text" className="field-label">
                {question.question_type === "text"
                  ? "Jawaban Anda"
                  : otherMode
                    ? "Tuliskan pilihan Anda dengan bahasa sendiri"
                    : "Tambahan penjelasan atau jawaban bebas (opsional)"}
              </label>
              <textarea
                id="answer-free-text"
                className="textarea"
                rows={3}
                placeholder="Ceritakan dengan bahasa sehari-hari..."
                value={freeText}
                onChange={(e) => setFreeText(e.target.value)}
              />
            </div>
          )}

          <div className="row-between">
            <div className="row-wrap">
              {question.allow_other &&
                (question.question_type === "single_choice" ||
                  question.question_type === "multiple_choice") && (
                  <button
                    type="button"
                    className={`btn btn-sm ${otherMode ? "btn-primary" : ""}`}
                    onClick={() => {
                      setOtherMode((v) => !v);
                      setSelectedSingle("");
                    }}
                  >
                    Lainnya
                  </button>
                )}
              {question.allow_dont_know && (
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={submitting}
                  onClick={() =>
                    onSubmit({
                      question_id: question.id,
                      answer_kind: "dont_know",
                      selected_options: [],
                      free_text: freeText.trim() || "Saya belum tahu, tolong jelaskan dengan contoh sederhana.",
                    })
                  }
                >
                  <HelpCircle size={15} />
                  Belum tahu
                </button>
              )}
              {question.allow_recommendation && (
                <button
                  type="button"
                  className="btn btn-sm"
                  disabled={submitting}
                  onClick={() =>
                    onSubmit({
                      question_id: question.id,
                      answer_kind: "request_recommendation",
                      selected_options: [],
                      free_text: freeText.trim() || "Minta rekomendasi AI beserta alasannya.",
                    })
                  }
                >
                  <Sparkles size={15} />
                  Minta rekomendasi AI
                </button>
              )}
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={
                submitting ||
                (question.question_type === "single_choice" && !selectedSingle && !(otherMode && freeText.trim())) ||
                (question.question_type === "multiple_choice" &&
                  selectedMulti.length === 0 &&
                  !freeText.trim()) ||
                (question.question_type === "text" && !freeText.trim())
              }
            >
              <Send size={15} />
              {question.question_type === "info" ? "Lanjutkan" : "Kirim Jawaban"}
            </button>
          </div>
        </>
      )}
    </form>
  );
}
