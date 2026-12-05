# Prompt Penyusunan Paket Handoff untuk AI Coding Agent

Gunakan prompt ini setelah validasi dokumen selesai tanpa blocker, untuk mengunci spesifikasi dan menyusun `17-coding-handoff.md`. Jika memakai repository Web Plan, paket folder lokal terverifikasi juga dapat dibuat lewat CLI setelah approval pengguna.

---

```markdown
Semua dokumen perencanaan untuk proyek aktif (`projects/<nama-proyek>/`) sudah divalidasi. Lakukan **Planning Readiness Review** terakhir dan susun draf `projects/<nama-proyek>/17-coding-handoff.md`.

Tampilkan ringkasan akhir dengan bahasa sederhana yang mencakup:
1. Ringkasan produk, target pengguna, dan tier proyek.
2. Ruang lingkup versi pertama (fitur `MUST`) dan apa yang sengaja ditunda (`NOT NOW`).
3. Peta halaman (sitemap) dan alur utama pengguna.
4. Ringkasan arah visual, design tokens, dan anti-patterns yang wajib dipatuhi (tulis ulang poin anti-patterns & preferensi desain dari `00-global-context/` langsung ke dalam `17-coding-handoff.md` agar mandiri saat dipindah ke repo coding).
5. Tech stack yang dipilih beserta alasannya, struktur data inti, dan aturan keamanan.
6. Urutan fase implementasi (build order) untuk AI Coding Agent.
7. Kriteria penerimaan (acceptance criteria) agar hasil coding bisa langsung diuji.
8. Daftar keputusan kunci dari `15-decision-log.md` dan risiko yang tersisa.

Tandai dengan jelas jika masih ada bagian yang berstatus `[ASUMSI]`.

Terakhir, tanyakan kepada saya:
"Apakah Anda menyetujui paket perencanaan ini untuk dikunci menjadi status `DISETUJUI` dan siap diserahkan ke AI Coding Agent?"

Jangan menulis kode aplikasi di repository ini.

Jika pengguna menyetujui dan ingin paket folder, lakukan preflight read-only:
`python -B scripts/web-plan.py validate projects/<nama-proyek>`,
`python -B scripts/web-plan.py traceability projects/<nama-proyek>`, dan
`python -B scripts/web-plan.py status projects/<nama-proyek>`.
Jangan mencatat approval atau menjalankan `handoff` atas nama pengguna. Setelah approval proyek tercatat dan pengguna secara eksplisit meminta pembuatan folder, tampilkan preview `handoff`; buat paket hanya setelah konfirmasi yang diminta CLI. Setelah itu verifikasi dengan
`python -B scripts/web-plan.py verify-handoff <folder-handoff> --source projects/<nama-proyek>`.
Jelaskan bahwa keberhasilan pemeriksaan tidak membuktikan perilaku AI Coding Agent eksternal.
```
