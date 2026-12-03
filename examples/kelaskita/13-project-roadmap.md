# 13 — Project Roadmap (Rencana Pengerjaan)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Target waktu:** `[x]` 2–4 minggu (target 3 minggu sebelum UTS)
- **Cara eksekusi:** `[x]` Dikerjakan sendiri dengan bantuan AI Coding Agent
- **Target versi pertama:** `[x]` MVP dengan fitur `MUST` berfungsi end-to-end

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Urutan Fase & Milestone (Build Order)
| Fase | Lingkup Pekerjaan | Ketergantungan | Definisi Selesai (DoD) |
|---|---|---|---|
| **Fase 0 — Foundation** | Init Next.js + Tailwind + Prisma + schema DB (`10`), token warna & font (`08`), helper auth (`12`) | `17-coding-handoff.md` disetujui | Migrasi DB sukses, landing page `/` tampil sesuai design system |
| **Fase 1 — Auth & Kelompok** | Halaman `/register`, `/login`, `/dashboard`, fitur buat kelompok & gabung via kode 6 karakter (`FEAT-01`, `FEAT-02`) | Fase 0 | Mahasiswa & Dosen bisa daftar, login, buat/gabung kelompok |
| **Fase 2 — Tugas, Bukti & Rekap** | Halaman `/groups/[id]` (Tab Tugas + Tab Rekap) dan `/groups/[id]/tasks/[taskId]` (`FEAT-03`, `FEAT-04`, `FEAT-05`) | Fase 1 | Ketua bagi tugas, Anggota update status + bukti, Dosen lihat rekap & beri catatan |
| **Fase 3 — Polish, QA & Deploy** | Cek responsive mobile `360px`, semua empty/error state, uji seluruh skenario `14-acceptance-criteria.md`, deploy ke Vercel | Fase 2 | Seluruh `AC-01`–`AC-07` lulus, aplikasi live di URL produksi |

### 2. Risiko Keterlambatan & Mitigasi
| Risiko | Dampak | Mitigasi |
|---|---|---|
| Scope creep (ingin tambah chat/notif di tengah jalan) | Lewat deadline UTS | Kunci ketat daftar `NOT NOW` di `17-coding-handoff.md` |
| Bug izin akses antar role (`LEADER`/`MEMBER`/`LECTURER`) | Data bocor atau salah hapus | Tulis checklist uji role (`AC-05`, `AC-06`) dan verifikasi server-side sejak Fase 2 |
