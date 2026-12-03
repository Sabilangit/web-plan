# 17 — Coding Handoff Brief (Paket Siap Serah ke AI Coding Agent)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## 1. Instruksi untuk AI Coding Agent
1. Baca dokumen ini secara menyeluruh sebelum menulis file kode pertama.
2. Rujuk dokumen `01`–`16` di folder yang sama untuk detail skema database, endpoint, validasi, dan token UI.
3. **Kerjakan bertahap sesuai Urutan Build (Bagian 7)** — selesaikan dan verifikasi tiap fase sebelum lanjut.
4. **Dilarang membangun fitur di luar daftar `MUST` (Bagian 3)**.
5. Semua pemeriksaan role (`LEADER`, `MEMBER`, `LECTURER`) wajib dijalankan di **server-side** (`12-security-specification.md`).

---

## 2. Ringkasan Proyek
- **Nama Proyek:** KelasKita
- **Tier Proyek:** `Standard`
- **Ringkasan:** Web app manajemen tugas kelompok kuliah agar Ketua bisa membagi tugas, Anggota bisa memperbarui status & melampirkan tautan bukti pengerjaan, dan Dosen bisa memantau rekap kontribusi secara transparan tanpa tenggelam di grup chat.
- **Target Pengguna:** Mahasiswa (Ketua & Anggota) dan Dosen Pengampu.
- **Platform Prioritas:** Mobile-friendly (`360px`) & Desktop (`1040px–1440px`).

---

## 3. Ruang Lingkup Versi Pertama (Scope Lock)
### Wajib Dibangun (`MUST`)
- `FEAT-01`: Registrasi & Login Email + Password (`STUDENT` / `LECTURER`) dengan cookie sesi aman.
- `FEAT-02`: Buat Kelompok (kode gabung 6 karakter unik) & Gabung Kelompok via kode.
- `FEAT-03`: CRUD Tugas oleh `LEADER` + ubah status (`TODO` / `IN_PROGRESS` / `DONE`) oleh `MEMBER` untuk tugas miliknya.
- `FEAT-04`: Komentar progres & tautan bukti (`http/https`) pada detail tugas; komentar `LECTURER` tampil dengan badge **"Catatan Dosen"**.
- `FEAT-05`: Progress bar persentase selesai, penanda tugas terlambat, dan tabel rekap kontribusi per anggota.

### Sengaja Ditunda (`NOT NOW` — JANGAN DIBANGUN)
- Live chat / WebSocket.
- Notifikasi WhatsApp atau email otomatis.
- Upload file biner ukuran besar (MVP hanya menerima URL bukti).
- Dark mode & ekspor PDF/CSV.

---

## 4. Peta Halaman & Alur Inti
- **Routes:** `/`, `/register`, `/login`, `/dashboard`, `/groups/[id]` (Tab Tugas + Tab Rekap), `/groups/[id]/tasks/[taskId]`.
- **Alur Kritis:** Daftar → Buat/Gabung kelompok lewat kode 6 karakter → Ketua bagi tugas → Anggota update status & tempel link bukti → Dosen cek tab Rekap & tulis evaluasi.
- **Detail:** Lihat `04-user-flow.md`, `05-feature-specification.md`, `07-page-specification.md`.

---

## 5. Arahan Visual, Design System & Anti-Patterns
- **Konsep:** *Clean Campus Workspace* — Light mode bersih, latar `#F8FAFC`, surface `#FFFFFF`, teks `#0F172A`, aksen utama Teal `#0F766E` (`--brand-primary`).
- **Tipografi:** Heading `Plus Jakarta Sans`, Body `Inter` (`15px`).
- **Anti-Patterns (Larangan Keras):**
  - Jangan pakai gradient warna-warni / tema ungu-neon generik.
  - Jangan menumpuk card di dalam card.
  - Jangan membuat form panjang; form tambah tugas maksimal 4 field.
  - Setiap aksi simpan/ubah/hapus wajib memberikan feedback toast.
- **Detail Token:** Lihat `08-design-system.md`.

---

## 6. Arsitektur Teknis, Data & Keamanan
- **Tech Stack:** Next.js (App Router) + TypeScript + Tailwind CSS + Prisma ORM + PostgreSQL + Zod + `bcryptjs`.
- **Entitas Database:** `users`, `groups`, `group_members` (unique `group_id, user_id`), `tasks`, `task_comments` (detail di `10-database-schema.md`).
- **API Endpoints:** 11 internal route handlers di `/api/auth/*` dan `/api/groups/*` (detail di `11-api-specification.md`).
- **Keamanan Wajib:** Session cookie `HttpOnly + SameSite=Lax`, verifikasi keanggotaan & role di setiap route handler, validasi URL `http://` atau `https://` pada `evidence_url`.
- **Environment Variables:** `DATABASE_URL`, `SESSION_SECRET`.

---

## 7. Urutan Implementasi (Build Order)
1. **Fase 0 — Foundation:** Init Next.js + Tailwind tokens (`08`), Prisma schema (`10`), helper auth & Zod validators (`12`), landing page `/`.
2. **Fase 1 — Auth & Kelompok:** `/register`, `/login`, `/dashboard`, buat kelompok & gabung via kode 6 karakter (`FEAT-01`, `FEAT-02`).
3. **Fase 2 — Tugas, Bukti & Rekap:** `/groups/[id]` (Tab Tugas + Tab Rekap) dan `/groups/[id]/tasks/[taskId]` (`FEAT-03`, `FEAT-04`, `FEAT-05`).
4. **Fase 3 — Polish & Verifikasi:** Uji seluruh skenario `AC-01`–`AC-07` di `14-acceptance-criteria.md`, cek responsive `360px` & `1440px`, verifikasi build produksi lulus.

---

## 8. Daftar Keputusan Kunci & Asumsi Terbuka
- **Keputusan Terkunci:** `DEC-001` (Tier Standard), `DEC-002` (MVP link bukti saja), `DEC-003` (Clean Campus Workspace Teal), `DEC-004` (Next.js + Postgres + Prisma).
- **Asumsi (`[ASUMSI]`):** Mahasiswa mayoritas mengupdate status dari HP; uji UAT kecil dengan 1 kelompok nyata dilakukan setelah Fase 3 selesai.

---

## 9. Prompt Siap Pakai untuk AI Coding Agent

```markdown
Baca `docs/planning/17-coding-handoff.md` terlebih dahulu sebagai panduan utama pembangunan aplikasi KelasKita.
Gunakan dokumen `01`–`16` di folder yang sama sebagai referensi detail untuk skema Prisma, API routes, token warna, dan acceptance criteria.
Mulai dari Fase 0 (Foundation) saja dulu. Setelah Fase 0 selesai dan terverifikasi berjalan tanpa error, laporkan hasilnya sebelum lanjut ke Fase 1.
```
