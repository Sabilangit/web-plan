/**
 * Curated non-generic visual style presets with live miniature UI preview data.
 * Each preset maps directly to 06-visual-direction.md & 08-design-system.md tokens.
 */
(function (global) {
  "use strict";

  const VISUAL_STYLES = [
    {
      id: "warm-artisan",
      name: "Hangat & Artisan",
      tag: "Cocok untuk kuliner, UMKM, kafe, kriya",
      mood: "Hangat, akrab, terasa dekat dan jujur seperti katalog butik lokal",
      radiusLabel: "10px–14px (membulat lembut)",
      radiusPx: "12px",
      fonts: {
        heading: "Fraunces",
        body: "Plus Jakarta Sans",
        headingStack: "'Fraunces', Georgia, serif",
        bodyStack: "'Plus Jakarta Sans', system-ui, sans-serif",
      },
      tokens: {
        bg: "#FAF6F0",
        surface: "#FFFFFF",
        text: "#231815",
        muted: "#6B5B53",
        primary: "#9A3412",
        primaryText: "#FFFFFF",
        accentSoft: "#F5E6D8",
        border: "#E6DDD2",
      },
      preview: {
        brand: "Kopi & Roti",
        heroTitle: "Racikan hangat setiap pagi",
        heroSub: "Menu segar tanpa antre, pesan langsung lewat WA.",
        cta: "Pesan Sekarang",
        pills: ["Kopi", "Roti", "Lokasi"],
        cards: ["Es Kopi Susu", "Croissant Mentega"],
      },
      antiPatterns: "Hindari gradient neon, latar hitam futuristik, atau menu berupa gambar buram.",
    },
    {
      id: "editorial-clean",
      name: "Editorial Bersih",
      tag: "Cocok untuk portofolio, studio, agensi, konsultan",
      mood: "Lapang, percaya diri, tipografi tegas dengan banyak ruang napas",
      radiusLabel: "4px–6px (tegas & rapi)",
      radiusPx: "5px",
      fonts: {
        heading: "Instrument Serif / Fraunces",
        body: "Plus Jakarta Sans",
        headingStack: "'Fraunces', Georgia, serif",
        bodyStack: "'Plus Jakarta Sans', system-ui, sans-serif",
      },
      tokens: {
        bg: "#F8F8F6",
        surface: "#FFFFFF",
        text: "#141413",
        muted: "#575652",
        primary: "#1C1917",
        primaryText: "#FAFAF9",
        accentSoft: "#ECECE6",
        border: "#DDDBD5",
      },
      preview: {
        brand: "Studio Arsa",
        heroTitle: "Identitas visual yang tenang & tajam",
        heroSub: "Studi kasus pilihan untuk brand independen 2024–2026.",
        cta: "Lihat Karya",
        pills: ["Karya", "Tentang", "Kontak"],
        cards: ["Rebrand Karsa", "Web Katalog"],
      },
      antiPatterns: "Hindari kartu bertumpuk bayangan tebal, warna pelangi, atau pop-up mengganggu.",
    },
    {
      id: "structured-saas",
      name: "Terstruktur & Profesional",
      tag: "Cocok untuk web app, dashboard, portal tim, edukasi",
      mood: "Rapi, mudah dipindai, fokus keterbacaan tabel dan alur kerja",
      radiusLabel: "8px–10px (seimbang)",
      radiusPx: "8px",
      fonts: {
        heading: "Plus Jakarta Sans",
        body: "Plus Jakarta Sans",
        headingStack: "'Plus Jakarta Sans', system-ui, sans-serif",
        bodyStack: "'Plus Jakarta Sans', system-ui, sans-serif",
      },
      tokens: {
        bg: "#F5F7FA",
        surface: "#FFFFFF",
        text: "#0F172A",
        muted: "#475569",
        primary: "#1D4ED8",
        primaryText: "#FFFFFF",
        accentSoft: "#DBEAFE",
        border: "#DCE3EC",
      },
      preview: {
        brand: "RuangKerja",
        heroTitle: "Pantau tugas tim di 1 layar",
        heroSub: "Pembagian tugas jelas, progres real-time tanpa chat tercecer.",
        cta: "Buka Workspace",
        pills: ["Ringkasan", "Tugas", "Tim"],
        cards: ["12 Selesai", "3 Menunggu"],
      },
      antiPatterns: "Hindari gradient ungu generik, grafik dekoratif tanpa data, atau menu tersembunyi.",
    },
    {
      id: "community-fresh",
      name: "Komunitas Ramah",
      tag: "Cocok untuk kursus, komunitas, acara, layanan publik",
      mood: "Segar, terbuka, mudah dipahami semua usia dan ramah di layar HP",
      radiusLabel: "12px–16px (ramah & organik)",
      radiusPx: "14px",
      fonts: {
        heading: "Plus Jakarta Sans",
        body: "Plus Jakarta Sans",
        headingStack: "'Plus Jakarta Sans', system-ui, sans-serif",
        bodyStack: "'Plus Jakarta Sans', system-ui, sans-serif",
      },
      tokens: {
        bg: "#F4F8F5",
        surface: "#FFFFFF",
        text: "#14261C",
        muted: "#486153",
        primary: "#166534",
        primaryText: "#FFFFFF",
        accentSoft: "#DCFCE7",
        border: "#D3E4D9",
      },
      preview: {
        brand: "TemuBelajar",
        heroTitle: "Belajar bareng mentor lokal",
        heroSub: "Jadwal fleksibel, materi praktik langsung, gratis daftar.",
        cta: "Daftar Kelas",
        pills: ["Jadwal", "Mentor", "FAQ"],
        cards: ["Kelas Dasar", "Sesi Praktik"],
      },
      antiPatterns: "Hindari teks kontras rendah, form pendaftaran terlalu panjang, atau jargon kaku.",
    },
    {
      id: "precision-dark",
      name: "Studio Gelap Presisi",
      tag: "Cocok untuk developer tool, produk audio/video, gaming",
      mood: "Fokus tinggi, kontras tajam, nuansa studio profesional tanpa silau",
      radiusLabel: "8px (presisi)",
      radiusPx: "8px",
      fonts: {
        heading: "Plus Jakarta Sans",
        body: "Plus Jakarta Sans",
        headingStack: "'Plus Jakarta Sans', system-ui, sans-serif",
        bodyStack: "'Plus Jakarta Sans', system-ui, sans-serif",
      },
      tokens: {
        bg: "#111315",
        surface: "#1B1F24",
        text: "#F3F4F6",
        muted: "#9CA3AF",
        primary: "#F59E0B",
        primaryText: "#111315",
        accentSoft: "#292316",
        border: "#2B3139",
      },
      preview: {
        brand: "VektorLab",
        heroTitle: "Alur kerja cepat bebas distraksi",
        heroSub: "Pintasan keyboard penuh dengan ekspor instan satu klik.",
        cta: "Mulai Coba",
        pills: ["Fitur", "Harga", "Docs"],
        cards: ["Latensi 12ms", "Mode Offline"],
      },
      antiPatterns: "Hindari glow neon berlebihan, warna teks abu-abu terlalu redup, atau animasi berat.",
    },
  ];

  function getStyleById(id) {
    return VISUAL_STYLES.find((s) => s.id === id) || null;
  }

  function escapeHtml(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  /**
   * Renders a self-contained miniature website preview using the preset's real tokens.
   * When orderedSections is supplied (from Step 3), renders a live wireframe stack
   * reflecting the user's exact top-to-bottom section order.
   */
  function renderMiniPreviewHtml(style, customTitle, orderedSections) {
    const t = style.tokens;
    const p = style.preview;
    const title = customTitle && customTitle.trim() ? customTitle.trim() : p.brand;
    const cleanSections = Array.isArray(orderedSections)
      ? orderedSections.filter((s) => s && !/belum tahu/i.test(s))
      : [];

    const navPills = cleanSections.length > 0 ? cleanSections.slice(0, 3) : p.pills;
    const pillsHtml = navPills
      .map(
        (pill) =>
          `<span class="mini-pill" style="background:${t.accentSoft};color:${t.text};border-radius:${style.radiusPx}">${escapeHtml(pill.split("/")[0].trim())}</span>`
      )
      .join("");

    const bodyBlocksHtml =
      cleanSections.length > 0
        ? `<div class="mini-wireframe-stack">${cleanSections
            .map(
              (sec, idx) =>
                `<div class="mini-wireframe-row" style="background:${t.surface};border:1px solid ${t.border};color:${t.text};border-radius:${style.radiusPx}">
                  <span class="mini-wf-num" style="background:${t.accentSoft};color:${t.text}">${idx + 1}</span>
                  <span class="mini-wf-label">${escapeHtml(sec)}</span>
                </div>`
            )
            .join("")}</div>`
        : `<div class="mini-cards">${p.cards
            .map(
              (card) =>
                `<div class="mini-card" style="background:${t.surface};border:1px solid ${t.border};color:${t.text};border-radius:${style.radiusPx}"><span>${escapeHtml(card)}</span></div>`
            )
            .join("")}</div>`;

    return `
      <div class="mini-site" style="background:${t.bg};color:${t.text};border:1px solid ${t.border};font-family:${style.fonts.bodyStack};border-radius:${style.radiusPx}">
        <div class="mini-topbar" style="border-bottom:1px solid ${t.border}">
          <strong class="mini-brand" style="font-family:${style.fonts.headingStack}">${escapeHtml(title)}</strong>
          <div class="mini-pills">${pillsHtml}</div>
        </div>
        <div class="mini-hero">
          <div class="mini-heading" style="font-family:${style.fonts.headingStack}">${escapeHtml(p.heroTitle)}</div>
          <div class="mini-sub" style="color:${t.muted}">${escapeHtml(p.heroSub)}</div>
          <span class="mini-cta" style="background:${t.primary};color:${t.primaryText};border-radius:${style.radiusPx}">${escapeHtml(p.cta)}</span>
        </div>
        ${bodyBlocksHtml}
      </div>
    `;
  }

  global.WebPlanStyles = {
    VISUAL_STYLES,
    getStyleById,
    renderMiniPreviewHtml,
  };
})(typeof window !== "undefined" ? window : globalThis);
