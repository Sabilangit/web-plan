/**
 * Single-source-of-truth Glossary Loader.
 * Fetches ./03-quick-start/06-GLOSARIUM-SINGKAT.md directly at runtime —
 * never duplicates glossary definitions inside JavaScript.
 */
(function (global) {
  "use strict";

  const GLOSSARY_PATH = "./03-quick-start/06-GLOSARIUM-SINGKAT.md";
  let cachedEntries = null;

  function parseGlossaryMarkdown(markdown) {
    const entries = [];
    const lines = String(markdown || "").split(/\r?\n/);

    for (const rawLine of lines) {
      const line = rawLine.trim();
      // Matches: - **Term:** Definition
      const bulletMatch = line.match(/^-\s+\*\*([^*]+?):?\*\*:?\s*(.+)$/);
      if (bulletMatch) {
        entries.push({
          term: bulletMatch[1].replace(/:$/, "").trim(),
          definition: bulletMatch[2].trim(),
        });
        continue;
      }

      // Also supports markdown tables: | Term | Definition |
      const tableMatch = line.match(/^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|/);
      if (
        tableMatch &&
        !/^[-:]+$/.test(tableMatch[1].trim()) &&
        !/^(istilah|term)$/i.test(tableMatch[1].trim())
      ) {
        entries.push({
          term: tableMatch[1].replace(/\*\*/g, "").trim(),
          definition: tableMatch[2].trim(),
        });
      }
    }

    return entries;
  }

  async function loadGlossary() {
    if (cachedEntries) return cachedEntries;
    const res = await fetch(GLOSSARY_PATH, { cache: "no-cache" });
    if (!res.ok) {
      throw new Error(`Gagal memuat glosarium (HTTP ${res.status})`);
    }
    const md = await res.text();
    cachedEntries = parseGlossaryMarkdown(md);
    return cachedEntries;
  }

  function filterEntries(entries, query) {
    const q = String(query || "").trim().toLowerCase();
    if (!q) return entries;
    return entries.filter(
      (item) =>
        item.term.toLowerCase().includes(q) ||
        item.definition.toLowerCase().includes(q)
    );
  }

  global.WebPlanGlossary = {
    GLOSSARY_PATH,
    parseGlossaryMarkdown,
    loadGlossary,
    filterEntries,
  };
})(typeof window !== "undefined" ? window : globalThis);
