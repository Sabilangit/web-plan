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

## Pemeriksaan Readiness dan Migrasi
- Sebelum menyatakan paket siap handoff, jalankan pemeriksaan read-only `python -B scripts/web-plan.py validate projects/<nama-proyek>`, `traceability`, dan `status`; jelaskan temuan yang belum selesai.
- Jangan mengubah status dokumen menjadi `DISETUJUI`, mencatat approval proyek, atau menyatakan `READY` atas nama pengguna.
- Jika pengguna secara eksplisit meminta folder handoff, tampilkan preview dengan `python -B scripts/web-plan.py handoff <project> <destination>`; jangan gunakan `--yes` atau membuat paket tanpa konfirmasi pengguna. Verifikasi paket dan sumber dengan `python -B scripts/web-plan.py verify-handoff <destination> --source <project>`. Ini tidak membuktikan perilaku AI Coding Agent eksternal.
- Gunakan [09-PROMPT-REVIEW-BERBUKTI.md](03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md) untuk review advisory yang harus menyertakan bukti dan tidak mengedit dokumen.
- Untuk metadata schema v1, `migrate` hanya preview secara default. Jangan memakai `--apply` tanpa persetujuan eksplisit pengguna; migrasi menonaktifkan approval lama dan memerlukan approval baru.
