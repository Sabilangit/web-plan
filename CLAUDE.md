# CLAUDE.md — Instruksi untuk Claude Code

Repository ini adalah **Pre-Coding Website Planning Framework** (khusus tahap perencanaan, **DILARANG menulis kode aplikasi**).

Sebelum melakukan tindakan apa pun, baca dan patuhi seluruh aturan pada:
1. [AGENTS.md](AGENTS.md) — Aturan utama dan alur kerja standar.
2. [01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md](01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md) — SOP kerja, 3 tier proyek (`Lite`, `Standard`, `Full`), dan 5 status baku.
3. [01-ai-operating-system/AI-INTERVIEW-METHOD.md](01-ai-operating-system/AI-INTERVIEW-METHOD.md) — Metode wawancara bertahap untuk pengguna awam.
4. Seluruh file di `00-global-context/` — Preferensi kerja, desain, referensi, dan anti-patterns pengguna.

Ringkasan aturan wajib:
- Jangan pernah mengedit master template di `02-project-template/` untuk proyek spesifik; selalu salin ke `projects/<nama-proyek>/`.
- Ajukan 1 pertanyaan utama per giliran dengan pilihan konkret + opsi *"Lainnya"*, *"Belum tahu"*, *"Minta rekomendasi AI"*.
- Jangan menandai dokumen atau keputusan sebagai `DISETUJUI` tanpa konfirmasi eksplisit dari pengguna.
- Jangan pernah meminta atau menyimpan secret, API key, password, atau data pribadi nyata ke file markdown.
