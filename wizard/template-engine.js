/**
 * Single-source-of-truth template loader & markdown enricher.
 * Fetches templates directly from ./02-project-template/ without duplicating
 * template body content inside JavaScript.
 */
(function (global) {
  "use strict";

  const TEMPLATE_BASE = "./02-project-template";

  /**
   * Canonical document manifest matching 02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md.
   * Only metadata (file name, label, tier rule) lives here — never template prose.
   */
  const TEMPLATE_DOCS = [
    { id: "01", file: "01-project-brief.md", label: "01 — Project Brief", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "02", file: "02-product-requirements.md", label: "02 — Product Requirements", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "03", file: "03-user-personas.md", label: "03 — User Personas", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "04", file: "04-user-flow.md", label: "04 — User Flow", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "05", file: "05-feature-specification.md", label: "05 — Feature Specification", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "06", file: "06-visual-direction.md", label: "06 — Visual Direction", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "07", file: "07-page-specification.md", label: "07 — Page Specification", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "08", file: "08-design-system.md", label: "08 — Design System", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "09", file: "09-technical-architecture.md", label: "09 — Technical Architecture", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "10", file: "10-database-schema.md", label: "10 — Database Schema", tiers: { Lite: "skip", Standard: "required", Full: "required" } },
    { id: "11", file: "11-api-specification.md", label: "11 — API Specification", tiers: { Lite: "skip", Standard: "conditional", Full: "required" } },
    { id: "12", file: "12-security-specification.md", label: "12 — Security Specification", tiers: { Lite: "skip", Standard: "required", Full: "required" } },
    { id: "13", file: "13-project-roadmap.md", label: "13 — Project Roadmap", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "14", file: "14-acceptance-criteria.md", label: "14 — Acceptance Criteria", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "15", file: "15-decision-log.md", label: "15 — Decision Log", tiers: { Lite: "required", Standard: "required", Full: "required" } },
    { id: "16", file: "16-change-log.md", label: "16 — Change Log", tiers: { Lite: "optional", Standard: "required", Full: "required" } },
    { id: "17", file: "17-coding-handoff.md", label: "17 — Coding Handoff", tiers: { Lite: "required", Standard: "required", Full: "required" } },
  ];

  const EXTRA_TEMPLATE_FILES = [
    "progress/PROGRESS.md",
    "00-TIERS-DAN-PETA-DOKUMEN.md",
  ];

  const cache = new Map();

  function slugifyProjectName(name) {
    const base = String(name || "")
      .toLowerCase()
      .normalize("NFKD")
      .replace(/[^\w\s-]/g, "")
      .trim()
      .replace(/[\s_]+/g, "-")
      .replace(/-+/g, "-")
      .replace(/^-|-$/g, "");
    return base || "proyek-website-baru";
  }

  function todayIso() {
    const d = new Date();
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  async function fetchTemplateRaw(relativePath) {
    if (cache.has(relativePath)) {
      return cache.get(relativePath);
    }
    const url = `${TEMPLATE_BASE}/${relativePath}`;
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) {
      throw new Error(`Gagal memuat template ${relativePath} (HTTP ${response.status})`);
    }
    const text = await response.text();
    cache.set(relativePath, text);
    return text;
  }

  function getDocStatusForTier(doc, tier, state) {
    const rule = doc.tiers[tier] || "optional";
    if (rule === "required") return "active";
    if (rule === "conditional") {
      return state.needsApiIntegration === "ya" ? "active" : "skip";
    }
    return "skip";
  }

  function getDocsForTier(tier, state) {
    return TEMPLATE_DOCS.map((doc) => ({
      ...doc,
      rule: doc.tiers[tier] || "optional",
      mode: getDocStatusForTier(doc, tier, state),
    }));
  }

  function buildWizardSummaryNote(docId, state, stylePreset) {
    const val = (v, fallback) => (v && String(v).trim() ? String(v).trim() : fallback);
    const joinList = (arr, fallback) =>
      Array.isArray(arr) && arr.length > 0 ? arr.join(", ") : fallback;
    const tier = state.tier || "Lite";
    const fastTag = tier === "Lite" && state.fastMode ? " (Mode Cepat <=10 pertanyaan)" : "";

    switch (docId) {
      case "01":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard** *(lengkapi lewat wawancara AI)*:",
          `> - **Nama Proyek:** ${val(state.projectName, "Belum ditentukan (minta rekomendasi AI)")}`,
          `> - **Tier Direkomendasikan:** \`${tier}\`${fastTag}`,
          `> - **Ide Singkat:** ${val(state.idea, "Belum diisi — bantu gali lewat wawancara.")}`,
          `> - **Tujuan Utama:** ${joinList(state.goals, "Belum tahu — minta rekomendasi AI")}`,
          `> - **Aksi Utama Pengunjung (CTA):** ${val(state.primaryCta, "Belum tahu — minta rekomendasi AI")}`,
          `> - **Perangkat Utama:** ${val(state.deviceFocus, "Belum tahu — minta rekomendasi AI")}`,
          `> - **Target Waktu / Rilis:** ${val(state.timeline, "MVP cepat / belum ditentukan")}`,
          `> - **Di Luar Cakupan Versi Pertama (\`NOT NOW\`):** ${val(state.notNow, "Belum ditentukan — bantu kunci agar MVP tetap fokus.")}`,
          `> - **Ukuran Keberhasilan:** ${val(state.successMetric, "Belum tahu — minta rekomendasi AI")}`,
        ].join("\n");

      case "03":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          `> - **Target Pengunjung Utama:** ${val(state.audience, "Belum tahu — minta rekomendasi AI")}`,
          `> - **Perangkat Dominan:** ${val(state.deviceFocus, "HP & Desktop")}`,
          `> - **Masalah / Hambatan Pengguna:** ${val(state.userPain, "Belum diisi — bantu gali saat wawancara.")}`,
        ].join("\n");

      case "02":
      case "04":
      case "05":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          `> - **Fitur Wajib (\`MUST\`):** ${val(state.mustFeatures, "Belum diisi — minta rekomendasi AI")}`,
          `> - **Sengaja Ditunda (\`NOT NOW\`):** ${val(state.notNow, "Belum diisi — minta rekomendasi AI")}`,
          `> - **Perlu Login/Akun:** ${val(state.quizLogin, "belum-tahu")} | **Simpan Data Dinamis:** ${val(state.quizData, "belum-tahu")} | **Pembayaran/Multi-Role/API:** ${val(state.quizComplex, "belum-tahu")}`,
        ].join("\n");

      case "06":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          `> - **Gaya Visual Dipilih:** ${stylePreset ? `${stylePreset.name} (${stylePreset.mood})` : "Belum tahu — minta AI mengusulkan 2–3 opsi konsep visual"}`,
          `> - **Arah Warna & Tipografi:** ${stylePreset ? `Latar \`${stylePreset.tokens.bg}\`, Teks \`${stylePreset.tokens.text}\`, Aksen \`${stylePreset.tokens.primary}\`; Font \`${stylePreset.fonts.heading}\` + \`${stylePreset.fonts.body}\`` : "Minta rekomendasi AI"}`,
          `> - **Referensi / Inspirasi:** ${val(state.visualReference, "Belum ada — boleh gunakan arahan gaya terpilih")}`,
          `> - **Hal Visual yang Tidak Disukai (Anti-Patterns):** ${val(state.visualAvoid, stylePreset ? stylePreset.antiPatterns : "Hindari desain generik / gradient ungu neon")}`,
        ].join("\n");

      case "07": {
        const orderedPages =
          Array.isArray(state.pages) && state.pages.length > 0
            ? state.pages.map((p, idx) => `${idx + 1}. ${p}`).join(" → ")
            : "Belum tahu — minta rekomendasi AI";
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          `> - **Urutan Halaman / Seksi (Atas ke Bawah):** ${orderedPages}`,
          `> - **Aksi Utama di Halaman (CTA):** ${val(state.primaryCta, "Minta rekomendasi AI")}`,
          `> - **Konten yang Sering Diubah Sendiri:** ${val(state.editableContent, "Belum ditentukan")}`,
        ].join("\n");
      }

      case "08":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          stylePreset
            ? `> - **Preset Awal:** \`${stylePreset.name}\` — \`--bg-primary: ${stylePreset.tokens.bg}\`, \`--bg-surface: ${stylePreset.tokens.surface}\`, \`--text-primary: ${stylePreset.tokens.text}\`, \`--brand-primary: ${stylePreset.tokens.primary}\`, \`--border-default: ${stylePreset.tokens.border}\`\n> - **Tipografi:** Heading \`${stylePreset.fonts.heading}\`, Body \`${stylePreset.fonts.body}\` | **Radius:** ${stylePreset.radiusLabel}`
            : "> - **Preset Awal:** Belum memilih gaya — minta AI menyusun token warna & tipografi setelah `06-visual-direction.md` disetujui.",
        ].join("\n");

      case "14":
        return [
          "> **Ringkasan Awal dari Web Plan Wizard**:",
          `> - **Definisi Berhasil Versi Pertama:** ${val(state.successMetric, "Belum diisi — minta AI bantu turunkan ke skenario Given / When / Then.")}`,
        ].join("\n");

      case "15":
        return [
          "> **Keputusan Awal dari Web Plan Wizard** *(status masih usulan sampai disetujui eksplisit pengguna)*:",
          `> - **Perkiraan Tier:** \`${tier}\`${fastTag}`,
          tier === "Standard"
            ? `> - **Deklarasi \`11-api-specification.md\` (Kondisional):** ${state.needsApiIntegration === "ya" ? "Dipakai (perlu kontrak API / integrasi)" : "Dilewati (tidak ada integrasi API terpisah)"}`
            : `> - **Gaya Visual Awal:** ${stylePreset ? stylePreset.name : "Minta rekomendasi AI"}`,
        ].join("\n");

      case "17":
        return [
          "> **Catatan Awal dari Web Plan Wizard**:",
          `> Dokumen ini adalah draf awal untuk proyek **${val(state.projectName, "Proyek Baru")}** (Tier \`${tier}\`${fastTag}). Lengkapi semua dokumen wajib dan jalankan validasi silang sebelum menyerahkan ke AI Coding Agent.`,
        ].join("\n");

      default:
        return "";
    }
  }

  /**
   * Apply non-destructive enrichment on top of the verbatim template from 02-project-template/.
   */
  function enrichTemplate(doc, rawMarkdown, state, stylePreset) {
    const tier = state.tier || "Lite";
    const isSkipped = getDocStatusForTier(doc, tier, state) === "skip";
    const dateStr = todayIso();
    let content = rawMarkdown;

    if (isSkipped) {
      content = content.replace(
        /- \*\*Status:\*\* `BELUM DIISI`/,
        "- **Status:** `DILEWATI (TIDAK RELEVAN)`"
      );
      content = content.replace(
        /- \*\*Terakhir diperbarui:\*\* `-`/,
        `- **Terakhir diperbarui:** \`${dateStr}\``
      );
      content = content.replace(
        /\r?\n---\r?\n/,
        `\n\n> **Alasan dilewati (Tier \`${tier}\`):** Dokumen ini tidak wajib pada Tier \`${tier}\` sesuai \`02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md\`.\n\n---\n`
      );
      return content;
    }

    const note = buildWizardSummaryNote(doc.id, state, stylePreset);
    if (note) {
      content = content.replace(
        /- \*\*Status:\*\* `BELUM DIISI`/,
        "- **Status:** `SEDANG DIBAHAS`"
      );
      content = content.replace(
        /- \*\*Terakhir diperbarui:\*\* `-`/,
        `- **Terakhir diperbarui:** \`${dateStr}\``
      );
      if (content.includes("## Bagian A — Input Pengguna")) {
        content = content.replace(
          "## Bagian A — Input Pengguna",
          `## Bagian A — Input Pengguna\n\n${note}`
        );
      } else {
        content = `${content.trimEnd()}\n\n---\n\n${note}\n`;
      }
    }

    return content;
  }

  function enrichProgress(rawProgress, state) {
    const tier = state.tier || "Lite";
    const name = (state.projectName || "Proyek Baru").trim();
    const dateStr = todayIso();
    let out = rawProgress
      .replace(/\*\*Nama Proyek:\*\* .*$/m, `**Nama Proyek:** ${name}`)
      .replace(/\*\*Tier Proyek:\*\* .*$/m, `**Tier Proyek:** \`${tier}\``)
      .replace(/\*\*Terakhir diperbarui:\*\* .*$/m, `**Terakhir diperbarui:** \`${dateStr}\``);

    for (const doc of TEMPLATE_DOCS) {
      const mode = getDocStatusForTier(doc, tier, state);
      const targetStatus =
        mode === "skip"
          ? "`DILEWATI (TIDAK RELEVAN)`"
          : ["01", "03", "06", "07", "08", "14", "15", "17"].includes(doc.id) ||
            (tier !== "Lite" && ["02", "04", "05"].includes(doc.id))
          ? "`SEDANG DIBAHAS`"
          : "`BELUM DIISI`";
      const escapedFile = doc.file.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const rowPattern = new RegExp(`(\\|\\s*${doc.id}\\s*\\|\\s*\`${escapedFile}\`[^\\n]*\\|\\s*)\`BELUM DIISI\`(\\s*\\|)`, "m");
      out = out.replace(rowPattern, `$1${targetStatus}$2`);
    }
    return out;
  }

  /**
   * Build the ready-to-copy master prompt ("Mulai di Sini") pre-filled with wizard answers.
   */
  function buildMasterPrompt(state, stylePreset) {
    const tier = state.tier || "Lite";
    const fastMode = tier === "Lite" && Boolean(state.fastMode);
    const val = (v, fallback) => (v && String(v).trim() ? String(v).trim() : fallback);
    const joinList = (arr, fallback) =>
      Array.isArray(arr) && arr.length > 0 ? arr.join(", ") : fallback;

    const visualLine = stylePreset
      ? `${stylePreset.name} (${stylePreset.mood}) — Latar ${stylePreset.tokens.bg}, Teks ${stylePreset.tokens.text}, Aksen ${stylePreset.tokens.primary}; Font ${stylePreset.fonts.heading} + ${stylePreset.fonts.body}. Hindari: ${stylePreset.antiPatterns}`
      : "Belum tahu — tolong usulkan 2–3 konsep visual yang tidak generik beserta alasannya.";

    const lines = [
      "Halo! Saya ingin merencanakan website/web app menggunakan framework **Web Plan** di repository ini.",
      "Jalankan alur lengkap secara otomatis & bertahap dari wawancara, validasi silang, sampai `17-coding-handoff.md`.",
      "",
      "### Aturan Kerja",
      "1. **PLANNING ONLY:** Jangan menulis kode aplikasi di tahap ini.",
      "2. **Bahasa sehari-hari:** Hindari istilah teknis yang membingungkan; jika terpaksa, jelaskan dalam 1 kalimat sederhana.",
      "3. **Baca konteks repo lebih dulu:** `AGENTS.md`, `01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md`, `01-ai-operating-system/AI-INTERVIEW-METHOD.md`, `00-global-context/`, dan `02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md`.",
      "4. **1 pertanyaan utama per giliran:** Beri 3–6 pilihan konkret + opsi *\"Lainnya\"*, *\"Belum tahu\"*, dan *\"Minta rekomendasi AI\"*. Jangan tanyakan ulang informasi yang sudah saya isi di bawah.",
      "5. **Persetujuan eksplisit:** Tandai `[FAKTA]`, `[ASUMSI]`, `[REKOMENDASI AI]`. Jangan mengubah status menjadi `DISETUJUI`, mencatat approval proyek, atau menyatakan `READY` atas nama saya tanpa konfirmasi eksplisit.",
      "6. **Tanpa rahasia:** Tolak dan ingatkan jika ada password, API key, token, atau data pribadi nyata.",
      "",
      "### Ringkasan Awal Proyek (dari Web Plan Wizard)",
      `- **Nama Proyek:** ${val(state.projectName, "Belum ditentukan (bantu usulkan nama)")}`,
      `- **Folder Usulan:** \`projects/${slugifyProjectName(state.projectName)}/\``,
      `- **Rekomendasi Tier:** \`${tier}\`${fastMode ? " — **Mode Cepat (maksimal 10 pertanyaan total untuk landing page)**" : ""}`,
      `- **Hasil Kuis Skala:** Login/akun = ${val(state.quizLogin, "belum tahu")}; Simpan data dinamis = ${val(state.quizData, "belum tahu")}; Pembayaran/multi-role/API kompleks = ${val(state.quizComplex, "belum tahu")}`,
      `- **Ide Utama:** ${val(state.idea, "Belum ditulis — bantu gali dari pertanyaan pertama")}`,
      `- **Tujuan Website:** ${joinList(state.goals, "Belum tahu — minta rekomendasi AI")}`,
      `- **Target Pengunjung:** ${val(state.audience, "Belum tahu — minta rekomendasi AI")}`,
      `- **Perangkat Utama:** ${val(state.deviceFocus, "Belum tahu — minta rekomendasi AI")}`,
      `- **Aksi Utama Pengunjung (CTA):** ${val(state.primaryCta, "Belum tahu — minta rekomendasi AI")}`,
      `- **Fitur Wajib (\`MUST\`):** ${val(state.mustFeatures, "Belum tahu — bantu rekomendasikan fitur paling esensial untuk MVP")}`,
      `- **Sengaja Ditunda (\`NOT NOW\`):** ${val(state.notNow, "Belum ditentukan — bantu kunci agar versi pertama tetap ramping")}`,
      `- **Urutan Halaman / Seksi (Atas ke Bawah):** ${
        Array.isArray(state.pages) && state.pages.length > 0
          ? state.pages.map((p, idx) => `${idx + 1}. ${p}`).join(" → ")
          : "Belum tahu — minta rekomendasi AI"
      }`,
      `- **Arah Gaya Visual:** ${visualLine}`,
      state.visualReference && state.visualReference.trim()
        ? `- **Referensi Inspirasi:** ${state.visualReference.trim()}`
        : null,
      state.visualAvoid && state.visualAvoid.trim()
        ? `- **Hal Visual yang Tidak Disukai:** ${state.visualAvoid.trim()}`
        : null,
      `- **Ukuran Keberhasilan:** ${val(state.successMetric, "Belum tahu — bantu rumuskan kriteria uji yang jelas")}`,
      tier === "Standard"
        ? `- **Status \`11-api-specification.md\` (Kondisional):** ${state.needsApiIntegration === "ya" ? "Perlu API/integrasi eksternal" : "Sementara dilewati (catat deklarasinya di 15-decision-log.md)"}`
        : null,
      "",
      "### Langkah yang Saya Minta Sekarang",
      `1. Konfirmasi singkat nama folder & Tier \`${tier}\`${fastMode ? " (Mode Cepat <=10 pertanyaan)" : ""}, lalu setelah saya setuju siapkan folder proyek di \`projects/${slugifyProjectName(state.projectName)}/\` (utamakan \`python -B scripts/web-plan.py init\` bila CLI tersedia; jangan pakai \`--yes\` tanpa izin saya).`,
      fastMode
        ? "2. Lanjutkan wawancara **Mode Cepat (maks. 10 pertanyaan total)** dengan melompati hal yang sudah jelas di atas, lalu susun 8 dokumen inti `Lite` dan tandai 9 dokumen lain `DILEWATI (TIDAK RELEVAN)`."
        : "2. Lanjutkan wawancara bertahap untuk melengkapi bagian yang masih kosong atau bertanda *\"Belum tahu\"*, lalu isi dokumen wajib secara inkremental.",
      "3. Setelah semua dokumen wajib saya setujui, jalankan validasi silang (`03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md` + pemeriksaan read-only `validate`, `traceability`, `status` bila CLI tersedia) dan susun file final `17-coding-handoff.md`.",
    ].filter((line) => line !== null);

    return lines.join("\n");
  }

  /**
   * Generate all enriched project markdown files directly from 02-project-template/.
   */
  async function generateProjectFiles(state, stylePreset, options) {
    const opts = options || {};
    const includeSkipped = opts.includeSkipped !== false;
    const tier = state.tier || "Lite";
    const folder = slugifyProjectName(state.projectName);
    const docs = getDocsForTier(tier, state);
    const entries = [];

    // Fetch required/selected docs in parallel directly from 02-project-template/
    const docsToInclude = includeSkipped
      ? docs
      : docs.filter((d) => d.mode === "active");

    const loadedDocs = await Promise.all(
      docsToInclude.map(async (doc) => {
        const raw = await fetchTemplateRaw(doc.file);
        return {
          doc,
          content: enrichTemplate(doc, raw, state, stylePreset),
        };
      })
    );

    const [rawProgress, rawTiersMap] = await Promise.all([
      fetchTemplateRaw("progress/PROGRESS.md"),
      fetchTemplateRaw("00-TIERS-DAN-PETA-DOKUMEN.md"),
    ]);

    entries.push({
      path: `${folder}/00-PROMPT-MULAI-DI-SINI.md`,
      filename: "00-PROMPT-MULAI-DI-SINI.md",
      label: "00 — Prompt Siap Tempel ke AI",
      active: true,
      content: `# Prompt Mulai di Sini — ${state.projectName || "Proyek Baru"}\n\nSalin blok di bawah ini dan tempel ke chat AI (Antigravity, Cursor, Claude Code, Codex, ChatGPT, Claude, atau Gemini).\n\n\`\`\`markdown\n${buildMasterPrompt(state, stylePreset)}\n\`\`\`\n`,
    });

    entries.push({
      path: `${folder}/00-TIERS-DAN-PETA-DOKUMEN.md`,
      filename: "00-TIERS-DAN-PETA-DOKUMEN.md",
      label: "Peta Dokumen & Tier",
      active: true,
      content: rawTiersMap,
    });

    for (const item of loadedDocs) {
      entries.push({
        path: `${folder}/${item.doc.file}`,
        filename: item.doc.file,
        label: item.doc.label,
        active: item.doc.mode === "active",
        content: item.content,
      });
    }

    entries.push({
      path: `${folder}/progress/PROGRESS.md`,
      filename: "PROGRESS.md",
      label: "Progress Tracker",
      active: true,
      content: enrichProgress(rawProgress, state),
    });

    return {
      folder,
      entries,
    };
  }

  global.WebPlanTemplates = {
    TEMPLATE_BASE,
    TEMPLATE_DOCS,
    EXTRA_TEMPLATE_FILES,
    slugifyProjectName,
    getDocsForTier,
    fetchTemplateRaw,
    buildMasterPrompt,
    generateProjectFiles,
  };
})(typeof window !== "undefined" ? window : globalThis);
