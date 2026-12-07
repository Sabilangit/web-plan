import React, { useEffect, useState } from "react";
import { BookOpen, FileText } from "lucide-react";
import { studioApi } from "../api/client";
import { ExampleProjectSummary } from "../types/studio";
import { MarkdownView } from "../components/Common/MarkdownView";
import { EmptyState, ErrorBanner, LoadingState } from "../components/Common/StateViews";

export function ExamplesPage() {
  const [examples, setExamples] = useState<ExampleProjectSummary[]>([]);
  const [selectedSlug, setSelectedSlug] = useState<string>("");
  const [selectedDoc, setSelectedDoc] = useState<string>("");
  const [docContent, setDocContent] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [docLoading, setDocLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDoc = async (slug: string, docName: string) => {
    try {
      setDocLoading(true);
      setError(null);
      const res = await studioApi.readExampleDoc(slug, docName);
      setDocContent(res.content);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal membaca dokumen contoh.");
    } finally {
      setDocLoading(false);
    }
  };

  useEffect(() => {
    const init = async () => {
      try {
        setLoading(true);
        const res = await studioApi.listExamples();
        setExamples(res.examples);
        if (res.examples.length > 0) {
          const first = res.examples[0];
          const firstDoc =
            first.documents.find((d) => d.startsWith("01-")) || first.documents[0] || "";
          setSelectedSlug(first.slug);
          setSelectedDoc(firstDoc);
          if (firstDoc) {
            await loadDoc(first.slug, firstDoc);
          }
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat daftar proyek contoh.");
      } finally {
        setLoading(false);
      }
    };
    void init();
  }, []);

  if (loading) {
    return <LoadingState message="Memuat contoh proyek lengkap Web Plan..." />;
  }

  const activeExample = examples.find((e) => e.slug === selectedSlug) || null;

  return (
    <div className="stack-lg">
      <div className="page-header">
        <div className="page-header-copy">
          <span className="page-eyebrow">
            <BookOpen size={14} aria-hidden="true" />
            Inspirasi &amp; Referensi Struktur
          </span>
          <h1 className="page-title">Contoh Proyek Lengkap</h1>
          <p className="page-subtitle">
            Pelajari seperti apa hasil dokumen perencanaan yang sudah jadi untuk setiap skala paket
            (Lite, Standard, dan Full). Semua dokumen di halaman ini bersifat baca-saja.
          </p>
        </div>
      </div>

      {error && <ErrorBanner message={error} onDismiss={() => setError(null)} />}

      {examples.length === 0 ? (
        <EmptyState
          title="Belum ada contoh proyek"
          description="Folder examples/ di repository tidak memiliki proyek contoh."
        />
      ) : (
        <>
          <div className="split-grid">
            {examples.map((ex) => {
              const isSelected = ex.slug === selectedSlug;
              return (
                <button
                  key={ex.slug}
                  type="button"
                  className={`choice-card ${isSelected ? "selected" : ""}`}
                  onClick={() => {
                    setSelectedSlug(ex.slug);
                    const defaultDoc =
                      ex.documents.find((d) => d.startsWith("01-")) || ex.documents[0] || "";
                    setSelectedDoc(defaultDoc);
                    if (defaultDoc) void loadDoc(ex.slug, defaultDoc);
                  }}
                >
                  <div className="stack-xs" style={{ width: "100%" }}>
                    <div className="row-between">
                      <strong>{ex.display_name}</strong>
                      <span className="badge badge-accent">Paket {ex.tier}</span>
                    </div>
                    <span className="text-muted">{ex.summary}</span>
                    <span className="text-xs">{ex.documents.length} file contoh</span>
                  </div>
                </button>
              );
            })}
          </div>

          {activeExample && (
            <div className="doc-workspace-grid">
              <aside className="panel doc-stage-sidebar stack-xs" aria-label="Daftar dokumen contoh">
                <strong className="subsection-title">Dokumen {activeExample.display_name}</strong>
                {activeExample.documents.map((docName) => (
                  <button
                    key={docName}
                    type="button"
                    className={`doc-nav-item ${selectedDoc === docName ? "selected" : ""}`}
                    onClick={() => {
                      setSelectedDoc(docName);
                      void loadDoc(activeExample.slug, docName);
                    }}
                  >
                    <div className="row-wrap">
                      <FileText size={14} aria-hidden="true" />
                      <span className="mono-text text-xs">{docName}</span>
                    </div>
                  </button>
                ))}
              </aside>

              <section className="panel stack-md">
                <div className="row-between">
                  <div className="stack-xs">
                    <h2 className="section-title mono-text">{selectedDoc}</h2>
                    <span className="text-xs">
                      Contoh paket {activeExample.tier} • {activeExample.display_name}
                    </span>
                  </div>
                  <span className="badge">Baca Saja</span>
                </div>
                {docLoading ? (
                  <LoadingState message="Membaca dokumen contoh..." />
                ) : (
                  <div className="doc-reader-surface">
                    <MarkdownView content={docContent} />
                  </div>
                )}
              </section>
            </div>
          )}
        </>
      )}
    </div>
  );
}
