# Prompt Mulai Wawancara Proyek (Mode IDE / Repo Lokal)

Copy-paste prompt di bawah ini ke AI agent di IDE kamu (Antigravity, Cursor, Claude Code, Codex, Copilot, dll.) saat ingin memulai perencanaan proyek baru.

---

```markdown
Saya ingin merencanakan proyek website/web app baru menggunakan framework di repository ini.

Sebelum mulai bertanya:
1. Baca `AGENTS.md`, seluruh file di `01-ai-operating-system/`, dan `00-global-context/`.
2. Cek apakah `00-global-context/01-working-preferences.md` sudah diisi. Jika belum, tanyakan singkat apakah saya mau mengisinya dulu atau langsung lanjut dengan pengaturan default.
3. Jangan menulis kode aplikasi apa pun. Fokus sepenuhnya pada discovery, brainstorming, dan penyusunan dokumen perencanaan.

Aturan main:
- Gunakan bahasa Indonesia sehari-hari dan jelaskan istilah teknis bila muncul.
- Ikuti metode wawancara di `01-ai-operating-system/AI-INTERVIEW-METHOD.md` (1 pertanyaan utama per giliran, berikan pilihan konkret + opsi Lainnya / Belum tahu / Minta rekomendasi AI).
- Bantu saya menentukan tier proyek (`Lite` / `Standard` / `Full`) di awal agar hanya dokumen yang relevan yang diisi.
- Setelah nama dan tier proyek ditentukan, jika berjalan di repository Web Plan gunakan `python -B scripts/web-plan.py init <nama-proyek> --tier <Lite|Standard|Full>` untuk menampilkan preview dan membuat folder kerja baru. Jangan gunakan `--yes` tanpa konfirmasi eksplisit pengguna. Jika CLI tidak tersedia, salin `02-project-template/` secara manual; jangan ubah master template.
- Setiap selesai menyusun draf dokumen, tampilkan ringkasan sederhana, tandai status `MENUNGGU PERSETUJUAN`, dan perbarui `progress/PROGRESS.md`.

Mulai sekarang dengan menyapa singkat dan ajukan pertanyaan pertama untuk menggali ide website saya.
```
