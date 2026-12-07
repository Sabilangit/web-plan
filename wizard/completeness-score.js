/**
 * Real-time Plan Completeness Scoring Engine (0–100) + actionable improvement tips.
 * Evaluates beginner answers without penalizing honest "Belum tahu" choices unfairly.
 */
(function (global) {
  "use strict";

  function hasText(v, minLen) {
    return typeof v === "string" && v.trim().length >= (minLen || 1);
  }

  function isAiDelegated(v) {
    return typeof v === "string" && /belum tahu|rekomendasi ai/i.test(v);
  }

  function evaluatePlan(state) {
    const items = [];
    const suggestions = [];

    // 1. Kejelasan Skala & Tier (15 pts)
    let tierScore = 0;
    const quizAnswered = [state.quizLogin, state.quizData, state.quizComplex].filter(Boolean).length;
    if (quizAnswered >= 3) tierScore += 10;
    else if (quizAnswered >= 1) tierScore += 5;
    if (state.tier) tierScore += 5;
    items.push({
      id: "tier",
      label: "Skala & Tier Proyek",
      score: tierScore,
      max: 15,
    });
    if (quizAnswered < 3) {
      suggestions.push({
        priority: "high",
        step: 1,
        fieldId: "quiz-login",
        text: "Jawab 3 pertanyaan skala di Langkah 1 agar rekomendasi Tier (Lite/Standard/Full) benar-benar akurat.",
      });
    }

    // 2. Ide & Tujuan Proyek (20 pts)
    let briefScore = 0;
    if (hasText(state.projectName, 2)) briefScore += 5;
    if (hasText(state.idea, 18)) briefScore += 10;
    else if (hasText(state.idea, 5)) briefScore += 5;
    if (Array.isArray(state.goals) && state.goals.length > 0) briefScore += 5;
    items.push({
      id: "brief",
      label: "Ide & Tujuan Utama",
      score: briefScore,
      max: 20,
    });
    if (!hasText(state.projectName, 2)) {
      suggestions.push({
        priority: "medium",
        step: 2,
        fieldId: "project-name",
        text: "Isi nama sementara proyek (boleh nama usaha atau klik 'Belum tahu') supaya nama folder rapi.",
      });
    }
    if (!hasText(state.idea, 18)) {
      suggestions.push({
        priority: "high",
        step: 2,
        fieldId: "project-idea",
        text: "Ceritakan ide website minimal 1–2 kalimat agar AI langsung paham konteks bisnisnya.",
      });
    }
    if (!Array.isArray(state.goals) || state.goals.length === 0) {
      suggestions.push({
        priority: "medium",
        step: 2,
        fieldId: "goals-group",
        text: "Pilih minimal 1 tujuan utama website (mis. dapat pelanggan, pamer portofolio, atau kelola data).",
      });
    }

    // 3. Target Pengunjung & Aksi Utama (15 pts)
    let audienceScore = 0;
    if (hasText(state.audience, 4)) audienceScore += 6;
    if (hasText(state.deviceFocus, 2)) audienceScore += 4;
    if (hasText(state.primaryCta, 3)) audienceScore += 5;
    items.push({
      id: "audience",
      label: "Pengunjung & CTA Utama",
      score: audienceScore,
      max: 15,
    });
    if (!hasText(state.audience, 4)) {
      suggestions.push({
        priority: "high",
        step: 2,
        fieldId: "project-audience",
        text: "Tentukan siapa pengunjung utamanya (mis. pelanggan lokal via HP) agar tata letak tepat sasaran.",
      });
    }
    if (!hasText(state.primaryCta, 3)) {
      suggestions.push({
        priority: "medium",
        step: 2,
        fieldId: "primary-cta",
        text: "Tulis 1 aksi utama yang kamu harapkan dari pengunjung (mis. klik tombol WhatsApp atau daftar akun).",
      });
    }

    // 4. Ruang Lingkup Fitur (MUST vs NOT NOW) & Halaman (20 pts)
    let scopeScore = 0;
    if (hasText(state.mustFeatures, 8)) scopeScore += 8;
    else if (hasText(state.mustFeatures, 3)) scopeScore += 4;
    if (hasText(state.notNow, 6)) scopeScore += 6;
    if (Array.isArray(state.pages) && state.pages.length > 0) scopeScore += 6;
    items.push({
      id: "scope",
      label: "Fitur Wajib, Batasan & Halaman",
      score: scopeScore,
      max: 20,
    });
    if (!hasText(state.mustFeatures, 8)) {
      suggestions.push({
        priority: "high",
        step: 3,
        fieldId: "must-features",
        text: "Tuliskan 2–3 hal yang wajib ada di versi pertama (MUST) supaya AI tidak mengarang fitur.",
      });
    }
    if (!hasText(state.notNow, 6)) {
      suggestions.push({
        priority: "medium",
        step: 3,
        fieldId: "not-now",
        text: "Sebutkan minimal 1 hal yang sengaja ditunda (NOT NOW), mis. 'belum perlu login / pembayaran online'.",
      });
    }
    if (!Array.isArray(state.pages) || state.pages.length === 0) {
      suggestions.push({
        priority: "medium",
        step: 3,
        fieldId: "pages-group",
        text: "Centang halaman/seksi utama yang dibutuhkan (Hero, Menu/Layanan, Kontak, dll.).",
      });
    }

    // 5. Arah Gaya Visual & Anti-Patterns (15 pts)
    let visualScore = 0;
    if (hasText(state.visualStyleId, 2)) visualScore += 10;
    if (hasText(state.visualAvoid, 5) || hasText(state.visualReference, 5) || state.visualStyleId === "ai-recommend") {
      visualScore += 5;
    }
    items.push({
      id: "visual",
      label: "Arah Visual & Anti-Generik",
      score: visualScore,
      max: 15,
    });
    if (!hasText(state.visualStyleId, 2)) {
      suggestions.push({
        priority: "high",
        step: 4,
        fieldId: "visual-styles-grid",
        text: "Pilih salah satu gaya visual (atau klik 'Belum tahu, minta rekomendasi AI') agar hasil tidak generik.",
      });
    } else if (!hasText(state.visualAvoid, 5) && !hasText(state.visualReference, 5) && state.visualStyleId !== "ai-recommend") {
      suggestions.push({
        priority: "low",
        step: 4,
        fieldId: "visual-avoid",
        text: "Tambahkan 1 catatan tampilan yang tidak disukai atau referensi favorit untuk mengunci rasa desain.",
      });
    }

    // 6. Kriteria Berhasil (15 pts)
    let successScore = 0;
    if (hasText(state.successMetric, 10)) successScore += 15;
    else if (hasText(state.successMetric, 3)) successScore += 8;
    items.push({
      id: "success",
      label: "Definisi Berhasil Versi Pertama",
      score: successScore,
      max: 15,
    });
    if (!hasText(state.successMetric, 10)) {
      suggestions.push({
        priority: "medium",
        step: 3,
        fieldId: "success-metric",
        text: "Isi ukuran berhasil (mis. 'pengunjung bisa lihat harga & langsung klik WA di HP tanpa bingung').",
      });
    }

    const total = items.reduce((acc, item) => acc + item.score, 0);

    // Bonus gentle note if many fields are delegated to AI (valid for beginners!)
    const delegatedCount = [
      state.projectName,
      state.audience,
      state.primaryCta,
      state.mustFeatures,
      state.notNow,
      state.successMetric,
    ].filter(isAiDelegated).length;

    let level = "Baru Mulai";
    let tone = "low";
    let summary = "Lengkapi beberapa detail dasar dulu agar AI langsung mengerti arah proyekmu.";

    if (total >= 85) {
      level = "Sangat Matang";
      tone = "great";
      summary = "Rencana awal sudah sangat jelas. Siap salin prompt atau unduh paket ZIP ke AI!";
    } else if (total >= 65) {
      level = "Siap Wawancara";
      tone = "good";
      summary = "Sudah cukup kuat untuk mulai ngobrol dengan AI. Melengkapi 1–2 saran di bawah akan membuatnya makin tajam.";
    } else if (total >= 35) {
      level = "Cukup Jelas";
      tone = "mid";
      summary = "Pondasi awal sudah terbentuk. Lengkapi langkah berikutnya supaya fitur & desain terkunci.";
    }

    if (delegatedCount >= 3 && total >= 50) {
      summary += " (Tenang: pilihan 'Belum tahu' tetap aman — AI akan bantu pilihkan rekomendasi terbaik.)";
    }

    const priorityRank = { high: 0, medium: 1, low: 2 };
    suggestions.sort((a, b) => priorityRank[a.priority] - priorityRank[b.priority]);

    return {
      total,
      level,
      tone,
      summary,
      items,
      suggestions: suggestions.slice(0, 5),
    };
  }

  global.WebPlanScoring = {
    evaluatePlan,
  };
})(typeof window !== "undefined" ? window : globalThis);
