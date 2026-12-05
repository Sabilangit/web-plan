# GitHub Copilot Instructions

Repository ini adalah **Pre-Coding Website Planning Framework** — khusus untuk discovery, brainstorming, dan penyusunan dokumentasi spesifikasi sebelum tahap coding.

## Aturan Wajib
- **JANGAN menulis kode aplikasi di repository ini.**
- Baca [AGENTS.md](../AGENTS.md), [01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md](../01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md), [01-ai-operating-system/AI-INTERVIEW-METHOD.md](../01-ai-operating-system/AI-INTERVIEW-METHOD.md), [02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md](../02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md), dan seluruh file di `00-global-context/` sebelum memulai.
- Salin `02-project-template/` ke `projects/<nama-proyek>/` untuk proyek baru; jangan ubah master template.
- Gunakan bahasa Indonesia yang sederhana, ajukan 1 pertanyaan utama per giliran secara default (dengan 3–6 opsi konkret + *"Lainnya"*, *"Belum tahu"*, *"Minta rekomendasi AI"*), dan tunggu persetujuan eksplisit pengguna sebelum mengubah status dokumen menjadi `DISETUJUI`.
- Gunakan hanya 5 status baku: `BELUM DIISI` | `SEDANG DIBAHAS` | `MENUNGGU PERSETUJUAN` | `DISETUJUI` | `DILEWATI (TIDAK RELEVAN)`.
- Jangan pernah menulis API key, password, token, atau data pribadi nyata di file mana pun.

## Pemeriksaan Readiness dan Migrasi
- Sebelum menyatakan paket siap handoff, jalankan pemeriksaan read-only `python -B scripts/web-plan.py validate projects/<nama-proyek>`, `traceability`, dan `status`; jelaskan temuan yang belum selesai.
- Jangan mengubah status dokumen menjadi `DISETUJUI`, mencatat approval proyek, atau menyatakan `READY` atas nama pengguna.
- Jika pengguna secara eksplisit meminta folder handoff, tampilkan preview dengan `python -B scripts/web-plan.py handoff <project> <destination>`; jangan gunakan `--yes` atau membuat paket tanpa konfirmasi pengguna. Verifikasi paket dan sumber dengan `python -B scripts/web-plan.py verify-handoff <destination> --source <project>`. Ini tidak membuktikan perilaku AI Coding Agent eksternal.
- Gunakan [09-PROMPT-REVIEW-BERBUKTI.md](../03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md) untuk review advisory yang harus menyertakan bukti dan tidak mengedit dokumen.
- Untuk metadata schema v1, `migrate` hanya preview secara default. Jangan memakai `--apply` tanpa persetujuan eksplisit pengguna; migrasi menonaktifkan approval lama dan memerlukan approval baru.
