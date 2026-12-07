import React, { useMemo, useState } from "react";
import { Check, Palette, Type } from "lucide-react";

interface SwatchItem {
  hex: string;
  label: string;
  contrastWhite: number;
  contrastDark: number;
}

function normalizeHex(raw: string): string {
  const clean = raw.replace("#", "").trim();
  if (clean.length === 3) {
    return "#" + clean.split("").map((c) => c + c).join("").toUpperCase();
  }
  return "#" + clean.toUpperCase();
}

function relativeLuminance(hex: string): number {
  const h = hex.replace("#", "");
  const r = parseInt(h.slice(0, 2), 16) / 255;
  const g = parseInt(h.slice(2, 4), 16) / 255;
  const b = parseInt(h.slice(4, 6), 16) / 255;
  const toLinear = (c: number) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  return 0.2126 * toLinear(r) + 0.7152 * toLinear(g) + 0.0722 * toLinear(b);
}

function contrastRatio(hexA: string, hexB: string): number {
  const l1 = relativeLuminance(hexA);
  const l2 = relativeLuminance(hexB);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return Math.round(((lighter + 0.05) / (darker + 0.05)) * 10) / 10;
}

export function DesignSystemPreview({ content }: { content: string }) {
  const [copiedHex, setCopiedHex] = useState<string | null>(null);

  const { swatches, fonts } = useMemo(() => {
    const seen = new Set<string>();
    const foundSwatches: SwatchItem[] = [];
    const lines = content.split("\n");
    const hexRe = /#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b/g;

    for (const line of lines) {
      let match: RegExpExecArray | null;
      while ((match = hexRe.exec(line)) !== null) {
        const hex = normalizeHex(match[0]);
        if (seen.has(hex)) continue;
        seen.add(hex);
        const label =
          line
            .replace(/[`|*_#]/g, " ")
            .replace(match[0], "")
            .trim()
            .slice(0, 38) || "Warna Token";
        foundSwatches.push({
          hex,
          label,
          contrastWhite: contrastRatio(hex, "#FFFFFF"),
          contrastDark: contrastRatio(hex, "#171715"),
        });
        if (foundSwatches.length >= 16) break;
      }
      if (foundSwatches.length >= 16) break;
    }

    const fontCandidates = [
      "Inter",
      "Plus Jakarta Sans",
      "Fraunces",
      "Poppins",
      "DM Sans",
      "Playfair Display",
      "Lora",
      "Montserrat",
      "Outfit",
      "Space Grotesk",
      "JetBrains Mono",
      "Roboto",
      "Nunito",
      "Merriweather",
    ];
    const foundFonts = fontCandidates.filter((f) =>
      new RegExp(`\\b${f.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "i").test(content)
    );
    return { swatches: foundSwatches, fonts: foundFonts };
  }, [content]);

  if (swatches.length === 0 && fonts.length === 0) {
    return null;
  }

  return (
    <section className="panel-muted stack-md" data-testid="design-system-preview">
      <div className="row-between">
        <div className="row-wrap">
          <Palette size={16} color="var(--accent-primary)" aria-hidden="true" />
          <strong className="subsection-title">Pratinjau Visual Design System &amp; Kontras WCAG</strong>
        </div>
        <span className="text-xs">Terdeteksi otomatis dari isi dokumen</span>
      </div>

      {swatches.length > 0 && (
        <div className="swatch-grid">
          {swatches.map((sw) => {
            const bestBg = sw.contrastWhite >= sw.contrastDark ? "#FFFFFF" : "#171715";
            const bestRatio = Math.max(sw.contrastWhite, sw.contrastDark);
            const wcagLabel = bestRatio >= 7 ? "AAA" : bestRatio >= 4.5 ? "AA" : bestRatio >= 3 ? "AA Besar" : "Rendah";
            return (
              <button
                key={sw.hex}
                type="button"
                className="swatch-card"
                title={`Klik untuk menyalin ${sw.hex}`}
                onClick={() => {
                  void navigator.clipboard?.writeText(sw.hex);
                  setCopiedHex(sw.hex);
                  window.setTimeout(() => setCopiedHex((c) => (c === sw.hex ? null : c)), 1500);
                }}
              >
                <div
                  className="swatch-color-bar"
                  style={{ backgroundColor: sw.hex, color: bestBg }}
                >
                  <span className="mono-text" style={{ fontSize: 12, fontWeight: 700 }}>
                    {copiedHex === sw.hex ? (
                      <>
                        <Check size={12} style={{ verticalAlign: "middle" }} /> Tersalin
                      </>
                    ) : (
                      sw.hex
                    )}
                  </span>
                </div>
                <div className="swatch-meta stack-xs">
                  <span className="text-xs" style={{ fontWeight: 600 }}>
                    {sw.label}
                  </span>
                  <span className="text-xs">
                    Kontras {bestRatio}:1 ({wcagLabel})
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      )}

      {fonts.length > 0 && (
        <div className="stack-xs">
          <div className="row-wrap">
            <Type size={15} color="var(--accent-primary)" aria-hidden="true" />
            <strong className="text-xs">Tipografi Terdeteksi</strong>
          </div>
          <div className="split-grid">
            {fonts.slice(0, 4).map((font) => (
              <div key={font} className="panel stack-xs" style={{ padding: 12 }}>
                <span className="text-xs mono-text">{font}</span>
                <div style={{ fontFamily: `"${font}", var(--font-sans)`, fontSize: 20, fontWeight: 700 }}>
                  Aa Bb Cc — Judul Halaman
                </div>
                <div style={{ fontFamily: `"${font}", var(--font-sans)`, fontSize: 13.5, color: "var(--ink-secondary)" }}>
                  Paragraf contoh untuk mengecek keterbacaan antarmuka aplikasi.
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
