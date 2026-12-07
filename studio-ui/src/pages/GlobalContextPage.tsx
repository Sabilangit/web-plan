import React, { useEffect, useState } from "react";
import {
  Check,
  Code2,
  Eye,
  FolderOpen,
  RefreshCw,
  Save,
  SlidersHorizontal,
} from "lucide-react";
import { studioApi } from "../api/client";
import {
  GlobalContextCheckbox,
  GlobalContextField,
  GlobalContextFile,
  GlobalContextListResponse,
} from "../types/studio";
import { ErrorBanner, LoadingState, SuccessBanner } from "../components/Common/StateViews";
import { StatusBadge } from "../components/Common/StatusBadge";
import { MarkdownView } from "../components/Common/MarkdownView";

export function GlobalContextPage() {
  const [data, setData] = useState<GlobalContextListResponse | null>(null);
  const [activeFilename, setActiveFilename] = useState<string>("01-working-preferences.md");
  const [checkboxes, setCheckboxes] = useState<Record<number, { checked: boolean; other_value: string }>>({});
  const [fields, setFields] = useState<Record<number, string>>({});
  const [showMarkdown, setShowMarkdown] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const hydrateDraft = (file: GlobalContextFile | undefined) => {
    if (!file) return;
    const cbMap: Record<number, { checked: boolean; other_value: string }> = {};
    const fieldMap: Record<number, string> = {};
    for (const sec of file.sections) {
      for (const cb of sec.checkboxes) {
        cbMap[cb.line] = { checked: cb.checked, other_value: cb.other_value };
      }
      for (const f of sec.fields) {
        fieldMap[f.line] = f.value;
      }
    }
    setCheckboxes(cbMap);
    setFields(fieldMap);
  };

  const load = async (targetFilename?: string) => {
    try {
      setLoading(true);
      setError(null);
      const res = await studioApi.listGlobalContext();
      setData(res);
      const chosenName = targetFilename || activeFilename;
      const found = res.items.find((i) => i.filename === chosenName) || res.items[0];
      if (found) {
        setActiveFilename(found.filename);
        hydrateDraft(found);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat preferensi global.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const activeFile = data?.items.find((i) => i.filename === activeFilename);

  const handleSelectTab = (file: GlobalContextFile) => {
    setActiveFilename(file.filename);
    setSuccess(null);
    setShowMarkdown(false);
    hydrateDraft(file);
  };

  const handleTabKeyDown = (event: React.KeyboardEvent) => {
    if (!data || data.items.length < 2) return;
    const currentIdx = data.items.findIndex((i) => i.filename === activeFilename);
    if (event.key === "ArrowRight") {
      event.preventDefault();
      handleSelectTab(data.items[(currentIdx + 1) % data.items.length]);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      handleSelectTab(data.items[(currentIdx - 1 + data.items.length) % data.items.length]);
    }
  };

  const toggleCheckbox = (cb: GlobalContextCheckbox) => {
    setCheckboxes((prev) => {
      const current = prev[cb.line] ?? { checked: cb.checked, other_value: cb.other_value };
      return {
        ...prev,
        [cb.line]: { ...current, checked: !current.checked },
      };
    });
  };

  const updateOtherValue = (cb: GlobalContextCheckbox, value: string) => {
    setCheckboxes((prev) => ({
      ...prev,
      [cb.line]: { checked: value.trim().length > 0 ? true : prev[cb.line]?.checked ?? cb.checked, other_value: value },
    }));
  };

  const updateField = (field: GlobalContextField, value: string) => {
    setFields((prev) => ({ ...prev, [field.line]: value }));
  };

  const handleSave = async () => {
    if (!activeFile || !activeFile.editable) return;
    try {
      setSaving(true);
      setError(null);
      setSuccess(null);
      const cbPayload = Object.entries(checkboxes).map(([lineStr, val]) => ({
        line: Number(lineStr),
        checked: val.checked,
        other_value: val.other_value,
      }));
      const fieldPayload = Object.entries(fields).map(([lineStr, val]) => ({
        line: Number(lineStr),
        value: val,
      }));
      await studioApi.saveGlobalContextFile(activeFile.filename, {
        checkboxes: cbPayload,
        fields: fieldPayload,
        mark_configured: true,
      });
      await load(activeFile.filename);
      setSuccess(`Preferensi '${activeFile.title}' berhasil disimpan langsung ke ${activeFile.relative_path}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan preferensi global.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingState message="Membaca preferensi global dari folder 00-global-context/..." />;
  if (error && !data) return <ErrorBanner message={error} onRetry={() => void load()} />;
  if (!data || !activeFile) return null;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">
            <SlidersHorizontal size={13} aria-hidden="true" /> Pengaturan Sekali Isi • 00-global-context/
          </span>
          <div className="row-wrap">
            <h1 className="page-title">Preferensi Kerja &amp; Desain Global</h1>
            <span className="badge badge-accent" data-testid="global-context-progress">
              {data.configured_count}/{data.editable_total} Terisi
            </span>
          </div>
          <p className="page-subtitle">
            Cukup centang pilihan di sini satu kali saja tanpa perlu mengedit file Markdown manual.
            AI akan otomatis membaca preferensi ini setiap kali kamu memulai proyek baru.
          </p>
        </div>
        <button type="button" className="btn btn-sm" onClick={() => void load(activeFile.filename)}>
          <RefreshCw size={14} aria-hidden="true" /> Muat Ulang
        </button>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}
      {success && <SuccessBanner message={success} onDismiss={() => setSuccess(null)} />}

      <div className="row-between">
        <div
          className="tablist-bar"
          role="tablist"
          aria-label="Kategori preferensi global"
          onKeyDown={handleTabKeyDown}
        >
          {data.items.map((item) => (
            <button
              key={item.filename}
              type="button"
              role="tab"
              aria-selected={item.filename === activeFile.filename}
              className="tab-btn"
              onClick={() => handleSelectTab(item)}
            >
              {item.short_label}
              {item.editable && item.configured && (
                <Check size={13} className="tab-check-icon" aria-hidden="true" />
              )}
            </button>
          ))}
        </div>

        <span className="badge mono-text">
          <FolderOpen size={13} aria-hidden="true" />
          {activeFile.relative_path}
        </span>
      </div>

      <section className="panel stack-lg" role="tabpanel" aria-label={activeFile.title}>
        <div className="row-between">
          <div className="stack-xs">
            <div className="row-wrap">
              <h2 className="section-title">{activeFile.title}</h2>
              {activeFile.editable && <StatusBadge status={activeFile.status} />}
            </div>
            <p className="text-secondary">{activeFile.description}</p>
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setShowMarkdown((v) => !v)}
            >
              {showMarkdown ? <Eye size={14} aria-hidden="true" /> : <Code2 size={14} aria-hidden="true" />}
              {showMarkdown ? "Mode Form" : "Lihat Markdown"}
            </button>
            {activeFile.editable && (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={saving}
                onClick={handleSave}
              >
                <Save size={14} aria-hidden="true" />
                {saving ? "Menyimpan..." : "Simpan Preferensi"}
              </button>
            )}
          </div>
        </div>

        {!activeFile.editable || showMarkdown ? (
          <div className="doc-reader-surface">
            <MarkdownView content={activeFile.content} />
          </div>
        ) : (
          <div className="stack-lg">
            {activeFile.sections.map((section) => (
              <fieldset key={section.id} className="pref-section stack-sm">
                <legend className="subsection-title">{section.title}</legend>
                {section.helper && <p className="text-muted">{section.helper}</p>}

                {section.checkboxes.length > 0 && (
                  <div className="pref-check-grid">
                    {section.checkboxes.map((cb) => {
                      const state = checkboxes[cb.line] ?? {
                        checked: cb.checked,
                        other_value: cb.other_value,
                      };
                      return (
                        <div
                          key={cb.line}
                          className={`pref-check-item ${state.checked ? "is-checked" : ""}`}
                        >
                          <label className="checkbox-label">
                            <input
                              type="checkbox"
                              checked={state.checked}
                              onChange={() => toggleCheckbox(cb)}
                            />
                            <span>{cb.label}</span>
                          </label>
                          {cb.is_other && (
                            <input
                              type="text"
                              aria-label={`Isi lainnya untuk ${section.title}`}
                              className="input"
                              placeholder="Tulis pilihan sendiri..."
                              value={state.other_value}
                              onChange={(e) => updateOtherValue(cb, e.target.value)}
                            />
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}

                {section.fields.length > 0 && (
                  <div className="stack-sm">
                    {section.fields.map((field) => (
                      <div key={field.line} className="field-group">
                        <label htmlFor={`gc-field-${field.line}`} className="field-label">
                          {field.label}
                        </label>
                        <input
                          id={`gc-field-${field.line}`}
                          className="input"
                          placeholder={`Tulis ${field.label.toLowerCase()} (opsional)...`}
                          value={fields[field.line] ?? field.value}
                          onChange={(e) => updateField(field, e.target.value)}
                        />
                      </div>
                    ))}
                  </div>
                )}
              </fieldset>
            ))}

            <div className="row-between">
              <span className="text-muted">
                Perubahan langsung memperbarui file <code className="mono-text">{activeFile.relative_path}</code>.
              </span>
              <button
                type="button"
                className="btn btn-primary btn-lg"
                disabled={saving}
                onClick={handleSave}
              >
                <Save size={16} aria-hidden="true" />
                {saving ? "Menyimpan..." : "Simpan Preferensi"}
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
