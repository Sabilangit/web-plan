import React, { useMemo } from "react";
import { CheckSquare, ListChecks } from "lucide-react";

interface ParsedCheckbox {
  lineIndex: number;
  checked: boolean;
  label: string;
}

interface ParsedField {
  lineIndex: number;
  prefix: string;
  label: string;
  value: string;
}

interface ParsedSection {
  title: string;
  checkboxes: ParsedCheckbox[];
  fields: ParsedField[];
}

interface StructuredDocEditorProps {
  content: string;
  onChange: (nextContent: string) => void;
}

const CHECKBOX_RE = /^(\s*-\s+\[)([ xX])(\]\s+)(.*)$/;
const ANSWER_RE = /^(Jawaban\s*:\s*)(.*)$/i;
const BOLD_FIELD_RE = /^(\s*-\s+\*\*([^*]+):\*\*\s*)(.*)$/;

export function StructuredDocEditor({ content, onChange }: StructuredDocEditorProps) {
  const lines = useMemo(() => content.split("\n"), [content]);

  const sections = useMemo<ParsedSection[]>(() => {
    const out: ParsedSection[] = [];
    let current: ParsedSection = { title: "Informasi Umum", checkboxes: [], fields: [] };
    lines.forEach((line, idx) => {
      const trimmed = line.trim();
      if (trimmed.startsWith("## ")) {
        if (current.checkboxes.length > 0 || current.fields.length > 0) {
          out.push(current);
        }
        current = { title: trimmed.slice(3).trim(), checkboxes: [], fields: [] };
        return;
      }
      const cbMatch = CHECKBOX_RE.exec(line);
      if (cbMatch) {
        current.checkboxes.push({
          lineIndex: idx,
          checked: cbMatch[2].toLowerCase() === "x",
          label: cbMatch[4],
        });
        return;
      }
      const ansMatch = ANSWER_RE.exec(trimmed);
      if (ansMatch) {
        current.fields.push({
          lineIndex: idx,
          prefix: ansMatch[1],
          label: "Jawaban",
          value: ansMatch[2] === "..." ? "" : ansMatch[2],
        });
        return;
      }
      const boldMatch = BOLD_FIELD_RE.exec(line);
      if (boldMatch) {
        const keyLower = boldMatch[2].trim().toLowerCase();
        // Skip immutable metadata headers managed by DocumentEngine
        if (keyLower === "status" || keyLower === "tier" || keyLower === "terakhir diperbarui") {
          return;
        }
        current.fields.push({
          lineIndex: idx,
          prefix: boldMatch[1],
          label: boldMatch[2].trim(),
          value: boldMatch[3],
        });
      }
    });
    if (current.checkboxes.length > 0 || current.fields.length > 0) {
      out.push(current);
    }
    return out;
  }, [lines]);

  const updateLine = (lineIndex: number, nextLine: string) => {
    const copy = [...lines];
    copy[lineIndex] = nextLine;
    onChange(copy.join("\n"));
  };

  if (sections.length === 0) {
    return (
      <div className="panel-muted stack-xs" data-testid="structured-doc-empty">
        <strong className="subsection-title">Dokumen ini berbentuk narasi bebas / tabel</strong>
        <span className="text-secondary">
          Beralih ke <strong>Mode Markdown</strong> untuk menyunting teks atau tabel secara lengkap.
        </span>
      </div>
    );
  }

  return (
    <div className="stack-md" data-testid="structured-doc-editor">
      <div className="alert alert-info">
        <div className="alert-body">
          <ListChecks size={16} className="alert-icon" aria-hidden="true" />
          <span>
            <strong>Mode Formulir Pemula:</strong> Centang pilihan dan isi kolom di bawah tanpa
            khawatir merusak struktur Markdown. Perubahan otomatis tersinkron ke dokumen.
          </span>
        </div>
      </div>

      {sections.map((sec, sIdx) => (
        <div key={sIdx} className="panel-muted stack-sm">
          <div className="row-wrap">
            <CheckSquare size={15} color="var(--accent-primary)" aria-hidden="true" />
            <strong className="subsection-title">{sec.title}</strong>
          </div>

          {sec.checkboxes.length > 0 && (
            <div className="stack-xs">
              {sec.checkboxes.map((cb) => (
                <label key={cb.lineIndex} className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={cb.checked}
                    onChange={(e) => {
                      const mark = e.target.checked ? "x" : " ";
                      const updated = lines[cb.lineIndex].replace(
                        CHECKBOX_RE,
                        `$1${mark}$3$4`
                      );
                      updateLine(cb.lineIndex, updated);
                    }}
                  />
                  <span>{cb.label}</span>
                </label>
              ))}
            </div>
          )}

          {sec.fields.map((fld) => (
            <div key={fld.lineIndex} className="field-group">
              <label htmlFor={`sf-${fld.lineIndex}`} className="field-label">
                {fld.label}
              </label>
              <input
                id={`sf-${fld.lineIndex}`}
                className="input"
                placeholder="Isi dengan bahasa sehari-hari..."
                value={fld.value}
                onChange={(e) => updateLine(fld.lineIndex, `${fld.prefix}${e.target.value}`)}
              />
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
