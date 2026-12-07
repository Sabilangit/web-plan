/**
 * Web Plan Wizard — Main Client-Side Controller
 * Pure static JS: zero backend, zero login, zero API key.
 * Single source of truth: fetches templates from ./02-project-template/ and
 * read-only example docs from ./examples/.
 */
(function () {
  "use strict";

  const STORAGE_KEY = "web_plan_wizard_draft_v1";
  const THEME_KEY = "web_plan_wizard_theme_v1";
  const TOTAL_STEPS = 5;

  const SVG_ARROW_RIGHT = `<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"></path><path d="m12 5 7 7-7 7"></path></svg>`;
  const SVG_CHEVRON_UP = `<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m18 15-6-6-6 6"></path></svg>`;
  const SVG_CHEVRON_DOWN = `<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"></path></svg>`;
  const SVG_CLOSE = `<svg class="icon icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18"></path><path d="m6 6 12 12"></path></svg>`;

  const STEP_TITLES = {
    1: "Skala & Tier Proyek",
    2: "Ide & Target Pengunjung",
    3: "Fitur Wajib, Batasan & Halaman",
    4: "Gaya Visual & Preview",
    5: "Hasil Prompt & Unduh Paket",
  };

  const DEFAULT_STATE = {
    activeView: "wizard",
    step: 1,
    quizLogin: "tidak",
    quizData: "tidak",
    quizComplex: "tidak",
    tierOverride: "",
    tier: "Lite",
    fastMode: true,
    needsApiIntegration: "tidak",
    projectName: "",
    idea: "",
    goals: [],
    audience: "",
    deviceFocus: "HP (mobile-first)",
    primaryCta: "",
    mustFeatures: "",
    notNow: "",
    pages: [],
    editableContent: "",
    successMetric: "",
    visualStyleId: "warm-artisan",
    visualReference: "",
    visualAvoid: "",
    includeSkippedInZip: true,
  };

  let state = loadInitialState();
  let lastGeneratedPackage = null;
  let templateLoadError = null;
  let toastTimer = null;
  let lastFocusedBeforeModal = null;
  let currentModalDownload = null;
  let glossaryEntries = null;

  const $ = (sel) => document.querySelector(sel);
  const $$ = (sel) => Array.from(document.querySelectorAll(sel));

  function sanitizeImportedState(rawObj) {
    if (!rawObj || typeof rawObj !== "object") return null;
    const clean = { ...DEFAULT_STATE };
    for (const key of Object.keys(DEFAULT_STATE)) {
      if (!(key in rawObj)) continue;
      if (Array.isArray(DEFAULT_STATE[key])) {
        clean[key] = Array.isArray(rawObj[key])
          ? rawObj[key].map((v) => String(v).trim()).filter(Boolean).slice(0, 20)
          : [];
      } else if (typeof DEFAULT_STATE[key] === "boolean") {
        clean[key] = Boolean(rawObj[key]);
      } else if (typeof DEFAULT_STATE[key] === "number") {
        clean[key] = Number(rawObj[key]) || DEFAULT_STATE[key];
      } else {
        clean[key] = String(rawObj[key] ?? "").slice(0, 2000);
      }
    }
    return clean;
  }

  function encodeShareDraft(obj) {
    const json = JSON.stringify(obj);
    const bytes = new TextEncoder().encode(json);
    let binary = "";
    for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
    return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function decodeShareDraft(encoded) {
    if (!encoded || encoded.length > 24000) return null;
    const padded = encoded.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((encoded.length + 3) % 4);
    const binary = atob(padded);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    const json = new TextDecoder().decode(bytes);
    return sanitizeImportedState(JSON.parse(json));
  }

  function loadInitialState() {
    try {
      const hash = window.location.hash || "";
      const match = hash.match(/draft=([A-Za-z0-9_-]+)/);
      if (match) {
        const fromHash = decodeShareDraft(match[1]);
        if (fromHash) {
          fromHash.activeView = "wizard";
          try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(fromHash));
          } catch (_e) {}
          return fromHash;
        }
      }
    } catch (_err) {
      // Fall back to local draft if share hash is invalid
    }
    return loadDraft();
  }

  function loadDraft() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return { ...DEFAULT_STATE };
      const parsed = JSON.parse(raw);
      return {
        ...DEFAULT_STATE,
        ...parsed,
        goals: Array.isArray(parsed.goals) ? parsed.goals : [],
        pages: Array.isArray(parsed.pages) ? parsed.pages : [],
      };
    } catch (_err) {
      return { ...DEFAULT_STATE };
    }
  }

  function saveDraft() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      const pill = $("#draft-status-pill");
      if (pill) {
        const now = new Date();
        const hh = String(now.getHours()).padStart(2, "0");
        const mm = String(now.getMinutes()).padStart(2, "0");
        pill.textContent = `Draft tersimpan ${hh}:${mm}`;
      }
    } catch (_err) {
      // Ignore storage quota / private mode errors gracefully
    }
  }

  function showToast(message) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = message;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.hidden = true;
    }, 3200);
  }

  function computeRecommendedTier() {
    if (state.tierOverride && ["Lite", "Standard", "Full"].includes(state.tierOverride)) {
      return state.tierOverride;
    }
    if (state.quizComplex === "ya") {
      return "Full";
    }
    if (state.quizLogin === "ya" || state.quizData === "ya") {
      return "Standard";
    }
    return "Lite";
  }

  function syncTierAndUI() {
    state.tier = computeRecommendedTier();
    const badge = $("#tier-badge");
    const count = $("#tier-doc-count");
    const title = $("#tier-result-title");
    const desc = $("#tier-result-desc");
    const fastWrap = $("#fast-mode-wrapper");
    const fastCheck = $("#fast-mode-checkbox");
    const stdApiWrap = $("#standard-api-wrapper");

    const meta = {
      Lite: {
        cls: "lite",
        badge: "Rekomendasi: Lite",
        count: "8 dokumen inti",
        title: "Cocok untuk Landing Page, Profil Usaha, atau Portofolio",
        desc: "Cukup 8 dokumen inti — tanpa database & API. Aktifkan Mode Cepat di bawah untuk wawancara maksimal 10 pertanyaan.",
      },
      Standard: {
        cls: "standard",
        badge: "Rekomendasi: Standard",
        count: state.needsApiIntegration === "ya" ? "17 dokumen aktif" : "16 dokumen wajib",
        title: "Cocok untuk Web App dengan Login, Database, atau Dashboard",
        desc: "Mencakup PRD, user flow, desain, skema database, keamanan, dan roadmap. Dokumen API bersifat kondisional.",
      },
      Full: {
        cls: "full",
        badge: "Rekomendasi: Full",
        count: "17 dokumen lengkap",
        title: "Cocok untuk E-Commerce, SaaS, Marketplace, atau Multi-Role Kompleks",
        desc: "Seluruh 17 dokumen aktif termasuk kontrak API, webhook pembayaran, keamanan RBAC, dan rencana uji penuh.",
      },
    }[state.tier];

    if (badge) {
      badge.className = `tier-badge ${meta.cls}`;
      badge.textContent = state.tierOverride ? `Dipilih Manual: ${state.tier}` : meta.badge;
    }
    if (count) count.textContent = meta.count;
    if (title) title.textContent = meta.title;
    if (desc) desc.textContent = meta.desc;

    if (fastWrap) fastWrap.hidden = state.tier !== "Lite";
    if (fastCheck) fastCheck.checked = Boolean(state.fastMode);
    if (stdApiWrap) stdApiWrap.hidden = state.tier !== "Standard";

    $$("[data-tier-override]").forEach((btn) => {
      const val = btn.getAttribute("data-tier-override");
      btn.classList.toggle("active", state.tier === val);
    });
  }

  function switchView(viewName) {
    state.activeView = viewName;
    $$(".nav-tab").forEach((tab) => {
      const isSelected = tab.getAttribute("data-view") === viewName;
      tab.setAttribute("aria-selected", String(isSelected));
    });
    $$(".view-panel").forEach((panel) => {
      panel.hidden = panel.id !== `view-${viewName}`;
    });
    saveDraft();
  }

  function goToStep(stepNum, focusFieldId) {
    const clamped = Math.max(1, Math.min(TOTAL_STEPS, Number(stepNum) || 1));
    state.step = clamped;

    $$("[data-step-panel]").forEach((panel) => {
      panel.hidden = Number(panel.getAttribute("data-step-panel")) !== clamped;
    });

    $$("#step-list .step-btn").forEach((btn) => {
      const s = Number(btn.getAttribute("data-step"));
      if (s === clamped) {
        btn.setAttribute("aria-current", "step");
        btn.classList.remove("is-done");
      } else {
        btn.removeAttribute("aria-current");
        btn.classList.toggle("is-done", s < clamped);
      }
    });

    const pct = Math.round((clamped / TOTAL_STEPS) * 100);
    const label = $("#progress-label");
    const pctEl = $("#progress-percent");
    const bar = $("#progress-bar");
    const fill = $("#progress-fill");
    if (label) label.innerHTML = `<strong>Langkah ${clamped} dari ${TOTAL_STEPS}</strong> — ${STEP_TITLES[clamped]}`;
    if (pctEl) pctEl.textContent = `${pct}%`;
    if (bar) bar.setAttribute("aria-valuenow", String(pct));
    if (fill) fill.style.width = `${pct}%`;

    const prevBtn = $("#btn-prev-step");
    const nextBtn = $("#btn-next-step");
    if (prevBtn) prevBtn.disabled = clamped === 1;
    if (nextBtn) {
      nextBtn.hidden = clamped === TOTAL_STEPS;
      nextBtn.innerHTML =
        clamped === TOTAL_STEPS - 1
          ? `Lihat Hasil &amp; Unduh ${SVG_ARROW_RIGHT}`
          : `Lanjut ${SVG_ARROW_RIGHT}`;
    }

    if (clamped === 4) {
      renderVisualStyles();
    }
    if (clamped === 5) {
      renderOutputs();
    }

    saveDraft();

    if (focusFieldId) {
      setTimeout(() => {
        const target = document.getElementById(focusFieldId);
        if (target) {
          target.scrollIntoView({ behavior: "smooth", block: "center" });
          if (typeof target.focus === "function") {
            target.focus();
          }
        }
      }, 60);
    }
  }

  function syncFormInputsFromState() {
    const textMap = [
      ["#project-name", "projectName"],
      ["#project-idea", "idea"],
      ["#project-audience", "audience"],
      ["#primary-cta", "primaryCta"],
      ["#must-features", "mustFeatures"],
      ["#not-now", "notNow"],
      ["#editable-content", "editableContent"],
      ["#success-metric", "successMetric"],
      ["#visual-reference", "visualReference"],
      ["#visual-avoid", "visualAvoid"],
    ];

    for (const [selector, key] of textMap) {
      const el = $(selector);
      if (el && el.value !== (state[key] || "")) {
        el.value = state[key] || "";
      }
    }

    $$("[data-quiz-field]").forEach((group) => {
      const field = group.getAttribute("data-quiz-field");
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(state[field] === btn.getAttribute("data-value")));
      });
    });

    $$("[data-single-field]").forEach((group) => {
      const field = group.getAttribute("data-single-field");
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(state[field] === btn.getAttribute("data-value")));
      });
    });

    $$("[data-multi-field]").forEach((group) => {
      const field = group.getAttribute("data-multi-field");
      const list = Array.isArray(state[field]) ? state[field] : [];
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(list.includes(btn.getAttribute("data-value"))));
      });
    });

    const incSkipped = $("#include-skipped-checkbox");
    if (incSkipped) incSkipped.checked = state.includeSkippedInZip !== false;

    syncTierAndUI();
    renderSectionOrder();
    renderPrivacyGuard();
  }

  function renderPrivacyGuard() {
    const bar = $("#privacy-alert-bar");
    const list = $("#privacy-findings-list");
    const badge = $("#privacy-count-badge");
    if (!bar || !list || !window.WebPlanPrivacy) return;

    const scan = window.WebPlanPrivacy.scanState(state);
    if (scan.count === 0) {
      bar.hidden = true;
      list.innerHTML = "";
      return;
    }

    bar.hidden = false;
    if (badge) {
      badge.textContent = `${scan.count} temuan (${scan.hasHighRisk ? "Risiko Tinggi" : "Periksa"})`;
    }
    list.innerHTML = scan.findings
      .map(
        (f) => `
          <li>
            <strong>${escapeHtml(f.fieldLabel)}:</strong> ${escapeHtml(f.label)} — ${escapeHtml(f.advice)}
            <button type="button" class="mini-link-btn" data-privacy-jump-step="${f.step}" data-privacy-jump-field="${f.fieldId}" style="margin-left:6px;padding:2px 7px;min-height:26px;">Buka Kolom</button>
          </li>
        `
      )
      .join("");

    list.querySelectorAll("[data-privacy-jump-step]").forEach((btn) => {
      btn.addEventListener("click", () => {
        switchView("wizard");
        goToStep(
          Number(btn.getAttribute("data-privacy-jump-step")),
          btn.getAttribute("data-privacy-jump-field")
        );
      });
    });
  }

  function renderSectionOrder() {
    const listEl = $("#section-order-list");
    if (!listEl) return;
    const pages = Array.isArray(state.pages) ? state.pages : [];
    if (pages.length === 0) {
      listEl.innerHTML = `<li style="font-size:0.83rem;color:var(--muted);">Belum ada seksi dipilih. Klik tombol di atas atau tambahkan seksi kustom untuk mengatur urutan halaman.</li>`;
      return;
    }

    listEl.innerHTML = pages
      .map(
        (page, idx) => `
          <li class="section-order-item">
            <span class="section-order-label">
              <span class="section-order-num">${idx + 1}</span>
              <span>${escapeHtml(page)}</span>
            </span>
            <div class="section-order-btns">
              <button type="button" class="mini-link-btn" data-sec-move="up" data-sec-idx="${idx}" ${idx === 0 ? "disabled" : ""} aria-label="Geser ${escapeHtml(page)} ke atas">${SVG_CHEVRON_UP}</button>
              <button type="button" class="mini-link-btn" data-sec-move="down" data-sec-idx="${idx}" ${idx === pages.length - 1 ? "disabled" : ""} aria-label="Geser ${escapeHtml(page)} ke bawah">${SVG_CHEVRON_DOWN}</button>
              <button type="button" class="mini-link-btn" data-sec-remove="${idx}" aria-label="Hapus ${escapeHtml(page)}">${SVG_CLOSE}</button>
            </div>
          </li>
        `
      )
      .join("");

    listEl.querySelectorAll("[data-sec-move]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-sec-idx"));
        const dir = btn.getAttribute("data-sec-move");
        const next = [...state.pages];
        const targetIdx = dir === "up" ? idx - 1 : idx + 1;
        if (targetIdx < 0 || targetIdx >= next.length) return;
        const temp = next[idx];
        next[idx] = next[targetIdx];
        next[targetIdx] = temp;
        state.pages = next;
        syncFormInputsFromState();
        saveDraft();
        renderVisualStyles();
        renderScore();
      });
    });

    listEl.querySelectorAll("[data-sec-remove]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-sec-remove"));
        const next = [...state.pages];
        next.splice(idx, 1);
        state.pages = next;
        syncFormInputsFromState();
        saveDraft();
        renderVisualStyles();
        renderScore();
      });
    });
  }

  function renderVisualStyles() {
    const grid = $("#visual-styles-grid");
    const stage = $("#live-preview-stage");
    if (!grid || !stage || !window.WebPlanStyles) return;

    const styles = window.WebPlanStyles.VISUAL_STYLES;
    const selected = window.WebPlanStyles.getStyleById(state.visualStyleId);
    const projectLabel = state.projectName && !/belum tahu/i.test(state.projectName)
      ? state.projectName
      : "";

    // Render Live Preview Stage at top
    if (selected) {
      const t = selected.tokens;
      const customPreviewStyle = {
        ...selected,
        preview: {
          ...selected.preview,
          brand: projectLabel || selected.preview.brand,
          cta:
            state.primaryCta && state.primaryCta.trim().length <= 28 && !/belum tahu/i.test(state.primaryCta)
              ? state.primaryCta.trim()
              : selected.preview.cta,
        },
      };
      stage.innerHTML = `
        <div class="live-preview-meta">
          <h3>Live Preview: <strong>${selected.name}</strong> — <span style="font-weight:500;color:var(--muted);">${selected.mood}</span></h3>
          <div class="token-swatches">
            <span class="swatch-chip"><span class="swatch-dot" style="background:${t.bg}"></span>Latar ${t.bg}</span>
            <span class="swatch-chip"><span class="swatch-dot" style="background:${t.text}"></span>Teks ${t.text}</span>
            <span class="swatch-chip"><span class="swatch-dot" style="background:${t.primary}"></span>Aksen ${t.primary}</span>
          </div>
        </div>
        ${window.WebPlanStyles.renderMiniPreviewHtml(customPreviewStyle, projectLabel, state.pages)}
        <p style="margin:10px 0 0;font-size:0.82rem;color:var(--muted);">
          <strong>Tipografi:</strong> Heading <code>${selected.fonts.heading}</code> + Body <code>${selected.fonts.body}</code> •
          <strong>Urutan Seksi:</strong> ${Array.isArray(state.pages) && state.pages.length > 0 ? `${state.pages.length} blok aktif dari Langkah 3` : "Default (atur di Langkah 3)"} •
          <strong>Anti-Patterns:</strong> ${selected.antiPatterns}
        </p>
      `;
    } else {
      stage.innerHTML = `
        <div class="live-preview-meta">
          <h3>Mode: <strong>Minta Rekomendasi AI</strong></h3>
        </div>
        <p style="margin:0;font-size:0.9rem;color:var(--ink-soft);">
          Kamu menyerahkan arah visual ke AI. Saat wawancara, AI akan menyusun <strong>2–3 opsi konsep visual yang tidak generik</strong> lengkap dengan palet warna dan alasan pemilihannya di <code>06-visual-direction.md</code>.
        </p>
      `;
    }

    // Render selectable cards
    const cardsHtml = styles
      .map((s) => {
        const isSelected = state.visualStyleId === s.id;
        return `
          <button type="button" class="style-card" data-style-id="${s.id}" aria-pressed="${isSelected}">
            <div class="style-card-head">
              <span class="style-card-name">${s.name}</span>
              <span class="doc-tag ${isSelected ? "active" : "skip"}">${isSelected ? "Dipilih" : "Pilih"}</span>
            </div>
            <span class="style-card-tag">${s.tag}</span>
            ${window.WebPlanStyles.renderMiniPreviewHtml(s, "")}
          </button>
        `;
      })
      .join("");

    const aiSelected = state.visualStyleId === "ai-recommend";
    const aiCardHtml = `
      <button type="button" class="style-card" data-style-id="ai-recommend" aria-pressed="${aiSelected}">
        <div class="style-card-head">
          <span class="style-card-name">Belum tahu, minta rekomendasi AI</span>
          <span class="doc-tag ${aiSelected ? "active" : "skip"}">${aiSelected ? "Dipilih" : "Pilih"}</span>
        </div>
        <span class="style-card-tag">AI akan mengusulkan 2–3 konsep visual khusus sesuai jenis usahamu</span>
        <div style="padding:18px;border:1.5px dashed var(--border-strong);border-radius:10px;text-align:center;color:var(--muted);font-size:0.86rem;background:var(--bg);">
          Cocok bila kamu belum terbayang warna atau gaya desain.<br>AI tetap wajib menghindari tampilan generik.
        </div>
      </button>
    `;

    grid.innerHTML = cardsHtml + aiCardHtml;

    grid.querySelectorAll(".style-card").forEach((card) => {
      card.addEventListener("click", () => {
        state.visualStyleId = card.getAttribute("data-style-id");
        saveDraft();
        renderVisualStyles();
        renderScore();
      });
    });
  }

  function renderScore() {
    if (!window.WebPlanScoring) return;
    const result = window.WebPlanScoring.evaluatePlan(state);

    const ring = $("#score-ring");
    const val = $("#score-value");
    const level = $("#score-level");
    const summary = $("#score-summary");
    const breakdown = $("#score-breakdown");
    const sugList = $("#suggestion-list");

    if (ring) {
      ring.style.setProperty("--pct", String(result.total));
      ring.className = `score-ring tone-${result.tone}`;
    }
    if (val) val.textContent = String(result.total);
    if (level) level.textContent = `${result.level} (${result.total}/100)`;
    if (summary) summary.textContent = result.summary;

    updateHeroArtifact(result);

    if (breakdown) {
      breakdown.innerHTML = result.items
        .map((item) => {
          const pct = Math.round((item.score / item.max) * 100);
          return `
            <div class="score-row">
              <div class="score-row-head">
                <span>${item.label}</span>
                <strong>${item.score}/${item.max}</strong>
              </div>
              <div class="score-bar"><div class="score-bar-fill" style="width:${pct}%"></div></div>
            </div>
          `;
        })
        .join("");
    }

    if (sugList) {
      if (result.suggestions.length === 0) {
        sugList.innerHTML = `<li style="font-size:0.84rem;color:var(--ok);font-weight:600;">Semua komponen inti sudah lengkap! Lanjut ke Langkah 5 untuk salin prompt atau unduh ZIP.</li>`;
      } else {
        sugList.innerHTML = result.suggestions
          .map(
            (s, idx) => `
              <li>
                <button type="button" class="suggestion-btn" data-jump-step="${s.step}" data-jump-field="${s.fieldId}" data-sug-idx="${idx}">
                  <strong>Langkah ${s.step}:</strong> ${s.text}
                </button>
              </li>
            `
          )
          .join("");

        sugList.querySelectorAll(".suggestion-btn").forEach((btn) => {
          btn.addEventListener("click", () => {
            switchView("wizard");
            goToStep(
              Number(btn.getAttribute("data-jump-step")),
              btn.getAttribute("data-jump-field")
            );
          });
        });
      }
    }
  }

  async function renderOutputs() {
    const promptEl = $("#generated-prompt");
    const listEl = $("#doc-download-list");
    const warnEl = $("#template-fetch-warning");
    const zipBtn = $("#btn-download-zip");
    if (!promptEl || !listEl || !window.WebPlanTemplates) return;

    const stylePreset = window.WebPlanStyles.getStyleById(state.visualStyleId);
    const promptText = window.WebPlanTemplates.buildMasterPrompt(state, stylePreset);
    promptEl.textContent = promptText;

    listEl.innerHTML = `<li class="doc-download-item"><span>Memuat template asli dari <code>02-project-template/</code>...</span></li>`;
    if (warnEl) warnEl.hidden = true;
    templateLoadError = null;

    try {
      const pkg = await window.WebPlanTemplates.generateProjectFiles(state, stylePreset, {
        includeSkipped: state.includeSkippedInZip !== false,
      });
      lastGeneratedPackage = pkg;
      if (zipBtn) zipBtn.disabled = false;

      listEl.innerHTML = pkg.entries
        .map(
          (entry, index) => `
            <li class="doc-download-item">
              <div class="doc-download-meta">
                <strong>${entry.label}</strong>
                <code style="font-size:0.78rem;color:var(--muted);">${entry.filename}</code>
                <span class="doc-tag ${entry.active ? "active" : "skip"}">${entry.active ? "Aktif" : "Dilewati"}</span>
              </div>
              <div class="doc-download-actions">
                <button type="button" class="mini-link-btn" data-preview-idx="${index}">Pratinjau</button>
                <button type="button" class="mini-link-btn" data-download-idx="${index}">Unduh .md</button>
              </div>
            </li>
          `
        )
        .join("");

      listEl.querySelectorAll("[data-preview-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const entry = pkg.entries[Number(btn.getAttribute("data-preview-idx"))];
          if (entry) {
            openMarkdownModal(entry.label, entry.content, null, {
              filename: entry.filename,
              content: entry.content,
            });
          }
        });
      });

      listEl.querySelectorAll("[data-download-idx]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const entry = pkg.entries[Number(btn.getAttribute("data-download-idx"))];
          if (entry) {
            triggerDownload(entry.filename, entry.content, "text/markdown;charset=utf-8");
            showToast(`Mengunduh ${entry.filename}`);
          }
        });
      });
    } catch (err) {
      lastGeneratedPackage = null;
      templateLoadError = err;
      if (zipBtn) zipBtn.disabled = true;

      if (warnEl) {
        warnEl.hidden = false;
        const isFileProtocol = window.location.protocol === "file:";
        warnEl.innerHTML = isFileProtocol
          ? `<strong>Browser memblokir pembacaan folder <code>02-project-template/</code> lewat <code>file://</code>.</strong><br>
             Tenang: <strong>Prompt Siap Salin</strong> di atas tetap 100% bisa dipakai. Untuk mengaktifkan unduhan Markdown &amp; ZIP langsung dari template asli repo, buka lewat GitHub Pages atau jalankan <code>python -m http.server 8000</code> lalu buka <code>http://localhost:8000</code>.`
          : `<strong>Gagal memuat template dari <code>02-project-template/</code>:</strong> ${err.message}. Pastikan folder <code>02-project-template/</code> berada satu level dengan <code>index.html</code>.`;
      }
      listEl.innerHTML = "";
    }
  }

  function triggerDownload(filename, content, mimeType) {
    const blob = content instanceof Blob ? content : new Blob([content], { type: mimeType || "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function escapeHtml(text) {
    return String(text || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderSimpleMarkdown(md) {
    // Clean, safe readable preview (no raw HTML injection)
    const escaped = escapeHtml(md);
    const blocks = escaped.split(/\n```/);
    let html = "";
    for (let i = 0; i < blocks.length; i++) {
      if (i % 2 === 1) {
        const firstNewline = blocks[i].indexOf("\n");
        const codeBody = firstNewline >= 0 ? blocks[i].slice(firstNewline + 1) : blocks[i];
        html += `<pre><code>${codeBody}</code></pre>`;
      } else {
        const lines = blocks[i].split("\n");
        for (const line of lines) {
          if (/^###\s+/.test(line)) {
            html += `<h4 style="margin:14px 0 6px;">${line.replace(/^###\s+/, "")}</h4>`;
          } else if (/^##\s+/.test(line)) {
            html += `<h3 style="margin:18px 0 8px;font-family:var(--font-display);">${line.replace(/^##\s+/, "")}</h3>`;
          } else if (/^#\s+/.test(line)) {
            html += `<h2 style="margin:0 0 10px;font-family:var(--font-display);">${line.replace(/^#\s+/, "")}</h2>`;
          } else if (/^&gt;\s?/.test(line)) {
            html += `<blockquote style="margin:6px 0;padding:8px 12px;border-left:3px solid var(--brand);background:var(--bg);">${formatInline(line.replace(/^&gt;\s?/, ""))}</blockquote>`;
          } else if (/^---+$/.test(line.trim())) {
            html += `<hr style="border:0;border-top:1px solid var(--border);margin:14px 0;">`;
          } else if (line.trim() === "") {
            html += "";
          } else {
            html += `<p style="margin:4px 0;">${formatInline(line)}</p>`;
          }
        }
      }
    }
    return html;
  }

  function formatInline(line) {
    return line
      .replace(/`([^`]+)`/g, `<code style="background:var(--surface-soft);padding:1px 5px;border-radius:4px;font-family:var(--font-mono);font-size:0.84em;">$1</code>`)
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  }

  function openMarkdownModal(title, markdownText, tabsConfig, downloadPayload) {
    const modal = $("#doc-modal");
    const titleEl = $("#modal-title");
    const tabsEl = $("#modal-tabs");
    const bodyEl = $("#modal-body-content");
    const dlBtn = $("#btn-modal-download");
    if (!modal || !titleEl || !bodyEl) return;

    lastFocusedBeforeModal = document.activeElement;
    titleEl.textContent = title;
    bodyEl.innerHTML = renderSimpleMarkdown(markdownText);

    currentModalDownload = downloadPayload || null;
    if (dlBtn) {
      dlBtn.hidden = !currentModalDownload;
    }

    if (tabsEl) {
      if (Array.isArray(tabsConfig) && tabsConfig.length > 0) {
        tabsEl.hidden = false;
        tabsEl.innerHTML = tabsConfig
          .map(
            (t, idx) =>
              `<button type="button" class="mini-link-btn ${idx === 0 ? "active" : ""}" data-modal-tab="${idx}">${escapeHtml(t.label)}</button>`
          )
          .join("");
        tabsEl.querySelectorAll("[data-modal-tab]").forEach((btn) => {
          btn.addEventListener("click", async () => {
            const idx = Number(btn.getAttribute("data-modal-tab"));
            tabsEl.querySelectorAll("[data-modal-tab]").forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            bodyEl.innerHTML = `<p style="color:var(--muted);">Memuat ${escapeHtml(tabsConfig[idx].label)}...</p>`;
            try {
              const txt = await tabsConfig[idx].load();
              bodyEl.innerHTML = renderSimpleMarkdown(txt);
            } catch (err) {
              bodyEl.innerHTML = `<div class="alert-banner">Gagal memuat dokumen contoh: ${escapeHtml(err.message)}. Jalankan lewat GitHub Pages atau <code>python -m http.server 8000</code>.</div>`;
            }
          });
        });
      } else {
        tabsEl.hidden = true;
        tabsEl.innerHTML = "";
      }
    }

    modal.hidden = false;
    const closeBtn = $("#btn-modal-close");
    if (closeBtn) closeBtn.focus();
  }

  function closeModal() {
    const modal = $("#doc-modal");
    if (!modal) return;
    modal.hidden = true;
    currentModalDownload = null;
    if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === "function") {
      lastFocusedBeforeModal.focus();
    }
  }

  function renderGlossaryList(query) {
    const listEl = $("#glossary-list");
    if (!listEl || !window.WebPlanGlossary) return;
    if (!glossaryEntries) return;
    const filtered = window.WebPlanGlossary.filterEntries(glossaryEntries, query);
    if (filtered.length === 0) {
      listEl.innerHTML = `<p style="color:var(--muted);font-size:0.88rem;">Tidak ditemukan istilah yang cocok dengan "${escapeHtml(query)}".</p>`;
      return;
    }
    listEl.innerHTML = filtered
      .map(
        (entry) => `
          <div class="glossary-item">
            <dt>${escapeHtml(entry.term)}</dt>
            <dd>${formatInline(escapeHtml(entry.definition))}</dd>
          </div>
        `
      )
      .join("");
  }

  async function openGlossaryModal() {
    const modal = $("#glossary-modal");
    const listEl = $("#glossary-list");
    const searchEl = $("#glossary-search-input");
    if (!modal || !listEl || !window.WebPlanGlossary) return;

    lastFocusedBeforeModal = document.activeElement;
    modal.hidden = false;
    if (searchEl) {
      searchEl.value = "";
      searchEl.focus();
    }

    if (!glossaryEntries) {
      listEl.innerHTML = `<p style="color:var(--muted);font-size:0.88rem;">Memuat istilah dari <code>03-quick-start/06-GLOSARIUM-SINGKAT.md</code>...</p>`;
      try {
        glossaryEntries = await window.WebPlanGlossary.loadGlossary();
        renderGlossaryList("");
      } catch (_err) {
        listEl.innerHTML = `<div class="alert-banner">Tidak bisa memuat glosarium lewat protokol <code>file://</code>. Buka langsung <a href="./03-quick-start/06-GLOSARIUM-SINGKAT.md" target="_blank" rel="noopener">03-quick-start/06-GLOSARIUM-SINGKAT.md</a> atau jalankan lewat GitHub Pages / <code>python -m http.server 8000</code>.</div>`;
      }
    } else {
      renderGlossaryList("");
    }
  }

  function closeGlossaryModal() {
    const modal = $("#glossary-modal");
    if (!modal) return;
    modal.hidden = true;
    if (lastFocusedBeforeModal && typeof lastFocusedBeforeModal.focus === "function") {
      lastFocusedBeforeModal.focus();
    }
  }

  function applyTheme(theme) {
    const resolved = theme === "dark" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", resolved);
    const moon = $("#icon-theme-moon");
    const sun = $("#icon-theme-sun");
    if (moon) moon.hidden = resolved === "dark";
    if (sun) sun.hidden = resolved !== "dark";
    try {
      localStorage.setItem(THEME_KEY, resolved);
    } catch (_e) {}
  }

  function initTheme() {
    let saved = "";
    try {
      saved = localStorage.getItem(THEME_KEY) || "";
    } catch (_e) {}
    if (!saved && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      saved = "dark";
    }
    applyTheme(saved || "light");
  }

  function updateHeroArtifact(scoreResult) {
    const nameEl = $("#hero-artifact-name");
    const tierEl = $("#hero-artifact-tier");
    const docsEl = $("#hero-artifact-docs");
    const scoreEl = $("#hero-artifact-score");
    const styleEl = $("#hero-artifact-style");
    const swatchesEl = $("#hero-artifact-swatches");
    if (!nameEl) return;

    const cleanName =
      state.projectName && !/belum tahu/i.test(state.projectName)
        ? state.projectName.trim()
        : "Proyek Website Baru";
    nameEl.textContent = cleanName;

    const tier = state.tier || "Lite";
    if (tierEl) {
      tierEl.className = `tier-badge ${tier.toLowerCase()}`;
      tierEl.textContent = tier === "Lite" && state.fastMode ? "Lite • Cepat" : tier;
    }
    if (docsEl) {
      docsEl.textContent =
        tier === "Lite"
          ? "8 dokumen inti"
          : tier === "Standard"
          ? state.needsApiIntegration === "ya"
            ? "17 dokumen aktif"
            : "16 dokumen wajib"
          : "17 dokumen lengkap";
    }
    if (scoreEl && scoreResult) {
      scoreEl.textContent = `${scoreResult.total} / 100`;
    }

    const preset = window.WebPlanStyles ? window.WebPlanStyles.getStyleById(state.visualStyleId) : null;
    if (styleEl) {
      styleEl.textContent = preset ? `Gaya: ${preset.name}` : "Gaya: Rekomendasi AI";
    }
    if (swatchesEl) {
      swatchesEl.innerHTML = preset
        ? [preset.tokens.bg, preset.tokens.text, preset.tokens.primary]
            .map((hex) => `<span class="swatch-dot" style="background:${hex}" title="${hex}"></span>`)
            .join("")
        : "";
    }
  }

  async function copyShareLink() {
    if (window.WebPlanPrivacy) {
      const scan = window.WebPlanPrivacy.scanState(state);
      if (scan.count > 0) {
        showToast("Hapus atau sensor dulu data sensitif (Peringatan Privasi) sebelum membuat tautan bagikan!");
        renderPrivacyGuard();
        return;
      }
    }
    const sharePayload = { ...state };
    delete sharePayload.activeView;
    const encoded = encodeShareDraft(sharePayload);
    const baseUrl = `${window.location.origin}${window.location.pathname}`;
    const fullUrl = `${baseUrl}#draft=${encoded}`;
    try {
      await navigator.clipboard.writeText(fullUrl);
      showToast("Tautan draft berhasil disalin! Buka tautan tersebut di perangkat lain untuk melanjutkan.");
    } catch (_err) {
      window.location.hash = `draft=${encoded}`;
      showToast("Tautan draft dimuat di address bar browser — silakan salin dari sana.");
    }
  }

  function renderPrintSummary() {
    const el = $("#print-summary");
    if (!el) return;
    const stylePreset = window.WebPlanStyles ? window.WebPlanStyles.getStyleById(state.visualStyleId) : null;
    const score = window.WebPlanScoring ? window.WebPlanScoring.evaluatePlan(state) : { total: 0, level: "-" };
    const safeVal = (v, fb) => escapeHtml(v && String(v).trim() ? String(v).trim() : fb);
    const pagesHtml =
      Array.isArray(state.pages) && state.pages.length > 0
        ? `<ol style="margin:4px 0;padding-left:18px;">${state.pages.map((p) => `<li>${escapeHtml(p)}</li>`).join("")}</ol>`
        : "<p>Belum ditentukan (minta rekomendasi AI)</p>";

    const visualHtml = stylePreset
      ? `<p><strong>${escapeHtml(stylePreset.name)}</strong> — ${escapeHtml(stylePreset.mood)}</p>
         <p>Font: ${escapeHtml(stylePreset.fonts.heading)} + ${escapeHtml(stylePreset.fonts.body)}</p>
         <div class="print-swatches">
           <span class="print-swatch">Latar: ${stylePreset.tokens.bg}</span>
           <span class="print-swatch">Teks: ${stylePreset.tokens.text}</span>
           <span class="print-swatch">Aksen: ${stylePreset.tokens.primary}</span>
         </div>`
      : "<p>Minta rekomendasi 2–3 konsep visual dari AI.</p>";

    el.innerHTML = `
      <div class="print-sheet">
        <h1>Ringkasan Rencana Website: ${safeVal(state.projectName, "Proyek Baru")}</h1>
        <div class="print-meta">
          <span><strong>Tier:</strong> ${escapeHtml(state.tier)}${state.tier === "Lite" && state.fastMode ? " (Mode Cepat <=10 pertanyaan)" : ""}</span>
          <span><strong>Skor Kelengkapan:</strong> ${score.total}/100 (${escapeHtml(score.level)})</span>
          <span><strong>Dibuat:</strong> ${new Date().toLocaleDateString("id-ID")}</span>
        </div>
        <div class="print-grid">
          <div class="print-box">
            <h2>1. Ide &amp; Tujuan Utama</h2>
            <p>${safeVal(state.idea, "Belum diisi")}</p>
            <p><strong>Tujuan:</strong> ${escapeHtml((state.goals || []).join(", ") || "Minta rekomendasi AI")}</p>
            <p><strong>Aksi Utama (CTA):</strong> ${safeVal(state.primaryCta, "Minta rekomendasi AI")}</p>
          </div>
          <div class="print-box">
            <h2>2. Target Pengunjung &amp; Keberhasilan</h2>
            <p><strong>Pengunjung:</strong> ${safeVal(state.audience, "Minta rekomendasi AI")}</p>
            <p><strong>Perangkat Utama:</strong> ${safeVal(state.deviceFocus, "HP & Desktop")}</p>
            <p><strong>Definisi Berhasil:</strong> ${safeVal(state.successMetric, "Minta rekomendasi AI")}</p>
          </div>
          <div class="print-box">
            <h2>3. Ruang Lingkup (MUST vs NOT NOW)</h2>
            <p><strong>Wajib (MUST):</strong> ${safeVal(state.mustFeatures, "Minta rekomendasi AI")}</p>
            <p><strong>Ditunda (NOT NOW):</strong> ${safeVal(state.notNow, "Belum ditentukan")}</p>
          </div>
          <div class="print-box">
            <h2>4. Urutan Seksi Halaman</h2>
            ${pagesHtml}
          </div>
        </div>
        <div class="print-box">
          <h2>5. Arah Gaya Visual &amp; Anti-Patterns</h2>
          ${visualHtml}
          <p><strong>Hindari:</strong> ${safeVal(state.visualAvoid, stylePreset ? stylePreset.antiPatterns : "Desain generik")}</p>
        </div>
      </div>
    `;
  }

  function renderGallery() {
    const grid = $("#gallery-grid");
    if (!grid || !window.WebPlanExamples) return;

    grid.innerHTML = window.WebPlanExamples.EXAMPLES_CATALOG.map((ex) => {
      const tierCls = ex.tier.toLowerCase();
      const dots = ex.palette
        .map((hex) => `<span class="swatch-dot" style="width:18px;height:18px;background:${hex}" title="${hex}"></span>`)
        .join("");
      const highlights = ex.highlights.map((h) => `<li>${escapeHtml(h)}</li>`).join("");

      return `
        <article class="example-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="tier-badge ${tierCls}">Tier ${ex.tier}</span>
            <span style="font-size:0.8rem;color:var(--muted);font-weight:600;">${escapeHtml(ex.docCount)}</span>
          </div>
          <div>
            <h2>${escapeHtml(ex.name)}</h2>
            <div style="font-size:0.82rem;color:var(--muted);margin-top:2px;">${escapeHtml(ex.category)}</div>
          </div>
          <p>${escapeHtml(ex.tagline)}</p>
          <div class="example-palette" aria-label="Palet warna contoh">
            <span style="font-size:0.78rem;color:var(--muted);margin-right:4px;">Palet:</span>
            ${dots}
          </div>
          <ul class="example-highlights">${highlights}</ul>
          <div class="example-actions">
            <button type="button" class="btn btn-primary" data-example-read="${ex.slug}">Baca Dokumen Asli</button>
            <button type="button" class="btn btn-secondary" data-example-remix="${ex.slug}">Jadikan Inspirasi di Wizard</button>
          </div>
        </article>
      `;
    }).join("");

    grid.querySelectorAll("[data-example-read]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const ex = window.WebPlanExamples.getExampleBySlug(btn.getAttribute("data-example-read"));
        if (!ex) return;
        const tabs = ex.files.map((f) => ({
          label: f.label,
          load: () => window.WebPlanExamples.fetchExampleDoc(ex.slug, f.path),
        }));
        openMarkdownModal(`Contoh ${ex.name} (Tier ${ex.tier})`, "Memuat dokumen asli dari folder `examples/`...", tabs, null);
        try {
          const firstContent = await tabs[0].load();
          const bodyEl = $("#modal-body-content");
          if (bodyEl) bodyEl.innerHTML = renderSimpleMarkdown(firstContent);
        } catch (err) {
          const bodyEl = $("#modal-body-content");
          if (bodyEl) {
            bodyEl.innerHTML = `<div class="alert-banner">Tidak bisa memuat <code>examples/${ex.slug}/README.md</code> lewat protokol <code>file://</code>. Jalankan lewat GitHub Pages atau <code>python -m http.server 8000</code>, atau buka langsung folder <code>examples/${ex.slug}/</code> di repository.</div>`;
          }
        }
      });
    });

    grid.querySelectorAll("[data-example-remix]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ex = window.WebPlanExamples.getExampleBySlug(btn.getAttribute("data-example-remix"));
        if (!ex || !ex.starterPreset) return;
        state = {
          ...DEFAULT_STATE,
          ...ex.starterPreset,
          tierOverride: "",
          activeView: "wizard",
          step: 2,
        };
        syncFormInputsFromState();
        renderVisualStyles();
        renderScore();
        switchView("wizard");
        goToStep(2);
        showToast(`Inspirasi "${ex.name}" dimuat — silakan sesuaikan dengan idemu!`);
      });
    });
  }

  function bindEvents() {
    // Top navigation tabs
    $$(".nav-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        switchView(tab.getAttribute("data-view"));
      });
    });

    const brandHome = $("#brand-home-link");
    if (brandHome) {
      brandHome.addEventListener("click", (e) => {
        e.preventDefault();
        switchView("wizard");
      });
    }

    const galleryShortcut = $("#btn-open-gallery-shortcut");
    if (galleryShortcut) galleryShortcut.addEventListener("click", () => switchView("gallery"));
    const themeToggle = $("#btn-theme-toggle");
    if (themeToggle) {
      themeToggle.addEventListener("click", () => {
        const cur = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
        applyTheme(cur === "dark" ? "light" : "dark");
      });
    }
    const backWiz = $("#btn-back-to-wizard");
    if (backWiz) backWiz.addEventListener("click", () => switchView("wizard"));
    const guideWiz = $("#btn-guide-to-wizard");
    if (guideWiz) guideWiz.addEventListener("click", () => switchView("wizard"));

    // Stepper clicks
    $$("#step-list .step-btn").forEach((btn) => {
      btn.addEventListener("click", () => goToStep(Number(btn.getAttribute("data-step"))));
    });
    const prevBtn = $("#btn-prev-step");
    const nextBtn = $("#btn-next-step");
    if (prevBtn) prevBtn.addEventListener("click", () => goToStep(state.step - 1));
    if (nextBtn) nextBtn.addEventListener("click", () => goToStep(state.step + 1));

    // Step 1 quiz pills
    $$("[data-quiz-field]").forEach((group) => {
      const field = group.getAttribute("data-quiz-field");
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.addEventListener("click", () => {
          state[field] = btn.getAttribute("data-value");
          if (field !== "needsApiIntegration") {
            state.tierOverride = "";
          }
          syncFormInputsFromState();
          saveDraft();
          renderScore();
        });
      });
    });

    // Tier override buttons
    $$("[data-tier-override]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.tierOverride = btn.getAttribute("data-tier-override");
        syncTierAndUI();
        saveDraft();
        renderScore();
      });
    });

    const fastCheck = $("#fast-mode-checkbox");
    if (fastCheck) {
      fastCheck.addEventListener("change", () => {
        state.fastMode = fastCheck.checked;
        saveDraft();
      });
    }

    // Single-choice pills
    $$("[data-single-field]").forEach((group) => {
      const field = group.getAttribute("data-single-field");
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.addEventListener("click", () => {
          state[field] = btn.getAttribute("data-value");
          syncFormInputsFromState();
          saveDraft();
          renderScore();
        });
      });
    });

    // Multi-choice pills
    $$("[data-multi-field]").forEach((group) => {
      const field = group.getAttribute("data-multi-field");
      group.querySelectorAll(".choice-pill").forEach((btn) => {
        btn.addEventListener("click", () => {
          const val = btn.getAttribute("data-value");
          const current = Array.isArray(state[field]) ? [...state[field]] : [];
          const idx = current.indexOf(val);
          if (idx >= 0) {
            current.splice(idx, 1);
          } else {
            current.push(val);
          }
          state[field] = current;
          syncFormInputsFromState();
          saveDraft();
          renderScore();
        });
      });
    });

    // Text inputs & textareas
    const textBindings = [
      ["#project-name", "projectName"],
      ["#project-idea", "idea"],
      ["#project-audience", "audience"],
      ["#primary-cta", "primaryCta"],
      ["#must-features", "mustFeatures"],
      ["#not-now", "notNow"],
      ["#editable-content", "editableContent"],
      ["#success-metric", "successMetric"],
      ["#visual-reference", "visualReference"],
      ["#visual-avoid", "visualAvoid"],
    ];
    for (const [sel, key] of textBindings) {
      const el = $(sel);
      if (!el) continue;
      el.addEventListener("input", () => {
        state[key] = el.value;
        saveDraft();
        renderScore();
        renderPrivacyGuard();
      });
    }

    // Privacy Guard auto-redact button
    const autoRedactBtn = $("#btn-auto-redact");
    if (autoRedactBtn) {
      autoRedactBtn.addEventListener("click", () => {
        if (!window.WebPlanPrivacy) return;
        state = window.WebPlanPrivacy.redactState(state);
        syncFormInputsFromState();
        saveDraft();
        renderScore();
        if (state.step === 5) renderOutputs();
        showToast("Data sensitif diganti otomatis dengan placeholder aman.");
      });
    }

    // Step 3 custom section addition
    const addSecBtn = $("#btn-add-section");
    const addSecInput = $("#custom-section-input");
    const handleAddCustomSection = () => {
      if (!addSecInput) return;
      const val = addSecInput.value.trim();
      if (!val) return;
      const current = Array.isArray(state.pages) ? [...state.pages] : [];
      if (!current.includes(val)) {
        current.push(val);
        state.pages = current;
      }
      addSecInput.value = "";
      syncFormInputsFromState();
      saveDraft();
      renderVisualStyles();
      renderScore();
      showToast(`Seksi "${val}" ditambahkan ke urutan halaman.`);
    };
    if (addSecBtn) addSecBtn.addEventListener("click", handleAddCustomSection);
    if (addSecInput) {
      addSecInput.addEventListener("keydown", (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          handleAddCustomSection();
        }
      });
    }

    // Glossary modal controls
    const openGlossaryBtn = $("#btn-open-glossary");
    const closeGlossaryBtn = $("#btn-glossary-close");
    const glossaryModal = $("#glossary-modal");
    const glossarySearch = $("#glossary-search-input");
    if (openGlossaryBtn) openGlossaryBtn.addEventListener("click", openGlossaryModal);
    if (closeGlossaryBtn) closeGlossaryBtn.addEventListener("click", closeGlossaryModal);
    if (glossaryModal) {
      glossaryModal.addEventListener("click", (e) => {
        if (e.target === glossaryModal) closeGlossaryModal();
      });
    }
    if (glossarySearch) {
      glossarySearch.addEventListener("input", () => renderGlossaryList(glossarySearch.value));
    }

    // Share link, JSON export/import, and Print PDF controls
    const shareBtn = $("#btn-share-link");
    const sidebarShareBtn = $("#btn-sidebar-share");
    if (shareBtn) shareBtn.addEventListener("click", copyShareLink);
    if (sidebarShareBtn) sidebarShareBtn.addEventListener("click", copyShareLink);

    const printBtn = $("#btn-print-summary");
    if (printBtn) {
      printBtn.addEventListener("click", () => {
        renderPrintSummary();
        window.print();
      });
    }

    const exportJsonBtn = $("#btn-export-json");
    if (exportJsonBtn) {
      exportJsonBtn.addEventListener("click", () => {
        const slug = window.WebPlanTemplates.slugifyProjectName(state.projectName);
        triggerDownload(`${slug}-draft.json`, JSON.stringify(state, null, 2), "application/json;charset=utf-8");
        showToast(`Draft ${slug}-draft.json berhasil diekspor.`);
      });
    }

    const importJsonBtn = $("#btn-import-json");
    const importInput = $("#import-draft-input");
    if (importJsonBtn && importInput) {
      importJsonBtn.addEventListener("click", () => importInput.click());
      importInput.addEventListener("change", async () => {
        const file = importInput.files && importInput.files[0];
        if (!file) return;
        try {
          const text = await file.text();
          const imported = sanitizeImportedState(JSON.parse(text));
          if (!imported) throw new Error("Format draft tidak valid");
          state = imported;
          syncFormInputsFromState();
          renderVisualStyles();
          renderScore();
          if (state.step === 5) renderOutputs();
          saveDraft();
          showToast(`Draft dari "${file.name}" berhasil dimuat!`);
        } catch (_err) {
          showToast("Gagal membaca file JSON. Pastikan file berasal dari ekspor Web Plan Wizard.");
        } finally {
          importInput.value = "";
        }
      });
    }

    // "Belum tahu, minta rekomendasi AI" buttons
    $$("[data-ai-fill]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const key = btn.getAttribute("data-ai-fill");
        const text = btn.getAttribute("data-ai-text");
        state[key] = text;
        syncFormInputsFromState();
        saveDraft();
        renderScore();
        showToast("Opsi 'Minta rekomendasi AI' terisi — AI akan membantumu di tahap wawancara.");
      });
    });

    // Output controls (Step 5)
    const copyBtn = $("#btn-copy-prompt");
    if (copyBtn) {
      copyBtn.addEventListener("click", async () => {
        const text = ($("#generated-prompt") || {}).textContent || "";
        try {
          await navigator.clipboard.writeText(text);
          showToast("Prompt berhasil disalin! Tempel ke chat AI favoritmu.");
        } catch (_err) {
          const ta = document.createElement("textarea");
          ta.value = text;
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          ta.remove();
          showToast("Prompt berhasil disalin!");
        }
      });
    }

    const dlPromptBtn = $("#btn-download-prompt-md");
    if (dlPromptBtn) {
      dlPromptBtn.addEventListener("click", () => {
        const text = ($("#generated-prompt") || {}).textContent || "";
        const slug = window.WebPlanTemplates.slugifyProjectName(state.projectName);
        triggerDownload(`${slug}-prompt-mulai.md`, text, "text/markdown;charset=utf-8");
        showToast("Mengunduh file prompt (.md)");
      });
    }

    const incSkipped = $("#include-skipped-checkbox");
    if (incSkipped) {
      incSkipped.addEventListener("change", () => {
        state.includeSkippedInZip = incSkipped.checked;
        saveDraft();
        renderOutputs();
      });
    }

    const refreshBtn = $("#btn-refresh-templates");
    if (refreshBtn) {
      refreshBtn.addEventListener("click", () => {
        renderOutputs();
        showToast("Template dimuat ulang dari 02-project-template/");
      });
    }

    const zipBtn = $("#btn-download-zip");
    if (zipBtn) {
      zipBtn.addEventListener("click", async () => {
        if (!lastGeneratedPackage) {
          await renderOutputs();
        }
        if (!lastGeneratedPackage || !window.WebPlanZip) {
          showToast("Tidak bisa membuat ZIP karena template belum termuat.");
          return;
        }
        const blob = window.WebPlanZip.buildZipBlob(
          lastGeneratedPackage.entries.map((e) => ({ path: e.path, content: e.content }))
        );
        triggerDownload(`${lastGeneratedPackage.folder}-web-plan.zip`, blob, "application/zip");
        showToast(`Paket ${lastGeneratedPackage.folder}-web-plan.zip berhasil diunduh!`);
      });
    }

    // Sidebar Demo & Reset controls
    const demoBtn = $("#btn-load-demo");
    if (demoBtn) {
      demoBtn.addEventListener("click", () => {
        const kopi = window.WebPlanExamples && window.WebPlanExamples.getExampleBySlug("kopi-senja");
        if (kopi && kopi.starterPreset) {
          state = {
            ...DEFAULT_STATE,
            ...kopi.starterPreset,
            projectName: "Cuci Sepatu Bersih",
            idea: "Landing page jasa cuci sepatu lokal sekitar kampus agar pelanggan mudah cek daftar layanan, estimasi waktu, lokasi drop-off, dan langsung pesan jemput lewat WhatsApp.",
            activeView: "wizard",
            step: state.step,
          };
          syncFormInputsFromState();
          renderVisualStyles();
          renderScore();
          if (state.step === 5) renderOutputs();
          saveDraft();
          showToast("Contoh demo 'Cuci Sepatu Bersih' dimuat.");
        }
      });
    }

    const resetBtn = $("#btn-reset-draft");
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        if (!window.confirm("Hapus semua isian draft di browser dan mulai dari awal?")) {
          return;
        }
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch (_err) {}
        state = { ...DEFAULT_STATE };
        syncFormInputsFromState();
        renderVisualStyles();
        renderScore();
        goToStep(1);
        showToast("Draft dibersihkan. Siap mulai proyek baru!");
      });
    }

    // Modal controls
    const closeBtn = $("#btn-modal-close");
    const backdrop = $("#doc-modal");
    const modalDlBtn = $("#btn-modal-download");
    if (closeBtn) closeBtn.addEventListener("click", closeModal);
    if (backdrop) {
      backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) closeModal();
      });
    }
    if (modalDlBtn) {
      modalDlBtn.addEventListener("click", () => {
        if (currentModalDownload) {
          triggerDownload(
            currentModalDownload.filename,
            currentModalDownload.content,
            "text/markdown;charset=utf-8"
          );
          showToast(`Mengunduh ${currentModalDownload.filename}`);
        }
      });
    }
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        if (backdrop && !backdrop.hidden) closeModal();
        const gModal = $("#glossary-modal");
        if (gModal && !gModal.hidden) closeGlossaryModal();
      }
    });
  }

  function init() {
    initTheme();
    syncFormInputsFromState();
    renderVisualStyles();
    renderGallery();
    renderScore();
    bindEvents();
    switchView(state.activeView || "wizard");
    goToStep(state.step || 1);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
