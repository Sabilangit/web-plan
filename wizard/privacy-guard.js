/**
 * Client-side Privacy & Secret Guard (100% local, zero network).
 * Detects accidental API keys, passwords, private keys, real phone numbers,
 * personal emails, or 16-digit ID/card numbers before copying or exporting.
 */
(function (global) {
  "use strict";

  const FIELD_META = [
    { key: "projectName", label: "Nama Proyek", step: 2, fieldId: "project-name" },
    { key: "idea", label: "Ide Utama", step: 2, fieldId: "project-idea" },
    { key: "audience", label: "Target Pengunjung", step: 2, fieldId: "project-audience" },
    { key: "primaryCta", label: "Aksi Utama (CTA)", step: 2, fieldId: "primary-cta" },
    { key: "mustFeatures", label: "Fitur Wajib (MUST)", step: 3, fieldId: "must-features" },
    { key: "notNow", label: "Sengaja Ditunda (NOT NOW)", step: 3, fieldId: "not-now" },
    { key: "editableContent", label: "Konten Sering Diubah", step: 3, fieldId: "editable-content" },
    { key: "successMetric", label: "Ukuran Keberhasilan", step: 3, fieldId: "success-metric" },
    { key: "visualReference", label: "Referensi Visual", step: 4, fieldId: "visual-reference" },
    { key: "visualAvoid", label: "Anti-Patterns Visual", step: 4, fieldId: "visual-avoid" },
  ];

  const RULES = [
    {
      id: "api-key",
      severity: "high",
      label: "Pola API key / token rahasia",
      advice: "Hapus nilai token aslinya — tulis nama variabel saja (mis. OPENAI_API_KEY).",
      placeholder: "[API_KEY_PLACEHOLDER]",
      regex: /\b(?:sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16})\b/g,
    },
    {
      id: "private-key",
      severity: "high",
      label: "Blok Private Key",
      advice: "Jangan pernah menempelkan private key ke dokumen perencanaan.",
      placeholder: "[PRIVATE_KEY_REDACTED]",
      regex: /-----BEGIN [A-Z ]*PRIVATE KEY-----/g,
    },
    {
      id: "password-assign",
      severity: "high",
      label: "Pola password / secret tertulis langsung",
      advice: "Ganti nilai asli dengan nama variabel lingkungan (mis. DB_PASSWORD).",
      placeholder: "$1=[SECRET_PLACEHOLDER]",
      regex: /\b([Pp][Aa][Ss][Ss][Ww][Oo][Rr][Dd]|[Pp][Aa][Ss][Ss][Ww][Dd]|[Pp][Ww][Dd]|[Aa][Pp][Ii][_-]?[Kk][Ee][Yy]|[Ss][Ee][Cc][Rr][Ee][Tt]|[Tt][Oo][Kk][Ee][Nn])\s*[:=]\s*(?!\[?[A-Z][A-Z0-9_]{2,}\]?\b)(?:"[^"\n]{4,}"|'[^'\n]{4,}'|[^\s,;]{5,})/g,
    },
    {
      id: "phone-number",
      severity: "medium",
      label: "Nomor HP / WhatsApp nyata",
      advice: "Gunakan placeholder seperti 08xx-xxxx-xxxx agar nomor pribadi tidak tersebar.",
      placeholder: "08xx-xxxx-xxxx",
      regex: /(?<!\d)(?:\+62|62|0)8[1-9](?:[\s.-]?\d){7,11}(?!\d)/g,
    },
    {
      id: "email-address",
      severity: "medium",
      label: "Alamat email pribadi",
      advice: "Gunakan email contoh seperti nama@contoh-domain.id di tahap perencanaan.",
      placeholder: "nama@contoh-domain.id",
      regex: /\b[A-Za-z0-9._%+-]+@(?!example\.com\b|contoh\.id\b|contoh-domain\.id\b|domain\.com\b|domain\.id\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/gi,
    },
    {
      id: "nik-or-card",
      severity: "high",
      label: "Deretan 16 digit (mirip NIK / nomor kartu)",
      advice: "Jangan tulis NIK atau nomor kartu nyata di dalam rencana.",
      placeholder: "[NOMOR_IDENTITAS_REDACTED]",
      regex: /\b(?:\d{4}[\s-]?){3}\d{4}\b/g,
    },
  ];

  function scanText(text) {
    const str = String(text || "");
    if (!str.trim()) return [];
    const hits = [];
    for (const rule of RULES) {
      rule.regex.lastIndex = 0;
      const matches = str.match(rule.regex);
      if (matches && matches.length > 0) {
        hits.push({
          ruleId: rule.id,
          severity: rule.severity,
          label: rule.label,
          advice: rule.advice,
          matchCount: matches.length,
        });
      }
    }
    return hits;
  }

  function scanState(state) {
    const findings = [];
    for (const meta of FIELD_META) {
      const value = state && state[meta.key];
      const hits = scanText(value);
      for (const hit of hits) {
        findings.push({
          ...hit,
          fieldKey: meta.key,
          fieldLabel: meta.label,
          step: meta.step,
          fieldId: meta.fieldId,
        });
      }
    }
    const hasHighRisk = findings.some((f) => f.severity === "high");
    return {
      findings,
      hasHighRisk,
      count: findings.length,
    };
  }

  function redactText(text) {
    let out = String(text || "");
    for (const rule of RULES) {
      rule.regex.lastIndex = 0;
      out = out.replace(rule.regex, rule.placeholder);
    }
    return out;
  }

  function redactState(state) {
    const next = { ...state };
    for (const meta of FIELD_META) {
      if (typeof next[meta.key] === "string" && next[meta.key]) {
        next[meta.key] = redactText(next[meta.key]);
      }
    }
    return next;
  }

  global.WebPlanPrivacy = {
    RULES,
    scanText,
    scanState,
    redactText,
    redactState,
  };
})(typeof window !== "undefined" ? window : globalThis);
