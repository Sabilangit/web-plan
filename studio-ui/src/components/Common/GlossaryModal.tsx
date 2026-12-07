import React, { useEffect, useState } from "react";
import { BookOpen, Search, X } from "lucide-react";
import { studioApi } from "../../api/client";
import { GlossaryItem } from "../../types/studio";

interface GlossaryModalProps {
  open: boolean;
  initialQuery?: string;
  onClose: () => void;
}

const FALLBACK_TERMS: GlossaryItem[] = [
  {
    term: "Tier Proyek (Lite / Standard / Full)",
    definition:
      "Tingkat kelengkapan dokumen agar proyek sederhana (seperti company profile) tidak perlu mengisi spesifikasi teknis rumit seperti database atau API.",
  },
  {
    term: "MVP (Minimum Viable Product)",
    definition:
      "Versi pertama aplikasi dengan fitur paling penting saja agar cepat selesai dan bisa segera dipakai pengguna nyata.",
  },
  {
    term: "Handoff (17-coding-handoff.md)",
    definition:
      "Paket spesifikasi final yang sudah disetujui dan terverifikasi untuk diserahkan ke AI Coding Agent.",
  },
  {
    term: "Fingerprint (Sidik Jari Dokumen)",
    definition:
      "Kode unik SHA-256 yang mengunci persetujuan Anda pada isi file saat ini agar perubahan diam-diam selalu terdeteksi.",
  },
  {
    term: "Traceability (Keterlacakan)",
    definition:
      "Keterkaitan antara Tujuan, Fitur, Halaman, dan Uji Coba sehingga tidak ada kebutuhan yang terlewat.",
  },
  {
    term: "MCP (Model Context Protocol)",
    definition:
      "Koneksi lokal standar agar AI IDE/CLI Anda dapat mewawancarai Anda dan mengisi dokumen langsung melalui Web Plan Studio.",
  },
];

export function GlossaryModal({ open, initialQuery = "", onClose }: GlossaryModalProps) {
  const [items, setItems] = useState<GlossaryItem[]>(FALLBACK_TERMS);
  const [query, setQuery] = useState(initialQuery);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery, open]);

  useEffect(() => {
    if (!open || loaded) return;
    void studioApi
      .getGlossary()
      .then((res) => {
        if (Array.isArray(res.items) && res.items.length > 0) {
          setItems(res.items);
        }
        setLoaded(true);
      })
      .catch(() => {
        setLoaded(true);
      });
  }, [open, loaded]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const q = query.trim().toLowerCase();
  const filtered = q
    ? items.filter(
        (it) => it.term.toLowerCase().includes(q) || it.definition.toLowerCase().includes(q)
      )
    : items;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Kamus Istilah Web Plan"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="panel modal-card stack-md">
        <div className="row-between">
          <div className="row-wrap">
            <BookOpen size={18} color="var(--accent-primary)" aria-hidden="true" />
            <h2 className="section-title">Kamus Istilah Pemula</h2>
          </div>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            aria-label="Tutup kamus istilah"
            onClick={onClose}
          >
            <X size={16} aria-hidden="true" /> Tutup
          </button>
        </div>

        <div className="field-group">
          <label htmlFor="glossary-search" className="text-xs">
            Cari istilah yang terasa asing
          </label>
          <div className="row-wrap">
            <Search size={15} className="text-muted" aria-hidden="true" />
            <input
              id="glossary-search"
              className="input input-grow"
              placeholder="Contoh: Tier, MVP, Handoff, MCP, Fingerprint..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
        </div>

        <div className="glossary-list stack-sm">
          {filtered.length === 0 ? (
            <p className="text-muted">Tidak ditemukan istilah yang cocok dengan "{query}".</p>
          ) : (
            filtered.map((item, idx) => (
              <div key={idx} className="panel-muted stack-xs">
                <strong className="subsection-title">{item.term}</strong>
                <span className="text-secondary">{item.definition}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
