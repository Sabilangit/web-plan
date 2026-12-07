import React, { useEffect, useState } from "react";
import { Check, HelpCircle, PenLine, Send, Sparkles } from "lucide-react";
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

const OPTION_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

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

  const handleTextareaKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !submitting) {
      e.preventDefault();
      if (question.question_type === "confirmation") {
        void onSubmit({
          question_id: question.id,
          answer_kind: "confirm",
          selected_options: ["Setuju & Lanjutkan"],
          free_text: freeText.trim(),
        });
      } else {
        void handlePrimarySubmit(e as unknown as React.FormEvent);
      }
    }
  };

  const confirmItems = Array.isArray(question.metadata?.items)
    ? (question.metadata.items as string[])
    : [];

  return (
    <form className="panel stack-md" onSubmit={handlePrimarySubmit} data-testid="active-question-card">
      <div className="row-between">
        <span className="badge badge-accent">Pertanyaan #{question.sequence_no}</span>
        <span className="text-xs">Topik: {question.topic.replace(/_/g, " ")}</span>
      </div>

      <div className="stack-xs">
        <h2 className="section-title">{question.prompt}</h2>
        {question.helper_text && <p className="text-secondary">{question.helper_text}</p>}
      </div>

      {confirmItems.length > 0 && (
        <ul className="panel-muted compact-list">
          {confirmItems.map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
        </ul>
      )}

      {question.question_type === "single_choice" && (
        <div className="stack-sm" role="radiogroup" aria-label={question.prompt}>
          {question.options.map((opt, idx) => {
            const isSelected = !otherMode && selectedSingle === opt.label;
            const letter = OPTION_LETTERS[idx] || String(idx + 1);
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
                <span className="option-key" aria-hidden="true">
                  {isSelected ? <Check size={14} /> : letter}
                </span>
                <div className="stack-xs">
                  <strong>{opt.label}</strong>
                  {opt.description && <span className="text-muted">{opt.description}</span>}
                </div>
              </button>
            );
          })}
        </div>
      )}

      {question.question_type === "multiple_choice" && (
        <div className="stack-sm" role="group" aria-label={question.prompt}>
          <span className="text-xs">Boleh pilih lebih dari satu opsi</span>
          {question.options.map((opt, idx) => {
            const isSelected = selectedMulti.includes(opt.label);
            const letter = OPTION_LETTERS[idx] || String(idx + 1);
            return (
              <button
                key={opt.id || opt.label}
                type="button"
                aria-pressed={isSelected}
                className={`choice-card ${isSelected ? "selected" : ""}`}
                onClick={() => toggleMulti(opt.label)}
              >
                <span className="option-key" aria-hidden="true">
                  {isSelected ? <Check size={14} /> : letter}
                </span>
                <div className="stack-xs">
                  <strong>{opt.label}</strong>
                  {opt.description && <span className="text-muted">{opt.description}</span>}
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
                aria-pressed={isSelected}
                className={`choice-card ${isSelected ? "selected" : ""}`}
                onClick={() => setSelectedSingle(opt.label)}
              >
                <span className="option-key" aria-hidden="true">
                  <Sparkles size={14} />
                </span>
                <div className="stack-xs">
                  <strong>{opt.label}</strong>
                  {opt.description && <span className="text-muted">{opt.description}</span>}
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
              <Check size={16} aria-hidden="true" />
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
                onKeyDown={handleTextareaKeyDown}
              />
              <span className="text-xs">Tip: tekan Ctrl+Enter untuk langsung mengirim jawaban.</span>
            </div>
          )}

          <div className="row-between">
            <div className="row-wrap">
              {question.allow_other &&
                (question.question_type === "single_choice" ||
                  question.question_type === "multiple_choice") && (
                  <button
                    type="button"
                    className={`btn btn-sm ${otherMode ? "btn-soft" : ""}`}
                    onClick={() => {
                      setOtherMode((v) => !v);
                      setSelectedSingle("");
                    }}
                  >
                    <PenLine size={14} aria-hidden="true" />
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
                  <HelpCircle size={14} aria-hidden="true" />
                  Belum tahu
                </button>
              )}
              {question.allow_recommendation && (
                <button
                  type="button"
                  className="btn btn-sm btn-soft"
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
                  <Sparkles size={14} aria-hidden="true" />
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
              <Send size={15} aria-hidden="true" />
              {question.question_type === "info" ? "Lanjutkan" : "Kirim Jawaban"}
            </button>
          </div>
        </>
      )}
    </form>
  );
}
