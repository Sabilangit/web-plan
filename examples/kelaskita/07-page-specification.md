# 07 — Page Specification (Sitemap & Daftar Halaman)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Halaman publik:** `[x]` Landing / Home
- **Halaman akun:** `[x]` Login, `[x]` Registrasi
- **Halaman aplikasi:** `[x]` Dashboard daftar kelompok, `[x]` Ruang kelompok (daftar tugas + rekap kontribusi), `[x]` Detail tugas (status + komentar + bukti)
- **Halaman status:** `[x]` 404, `[x]` 403
- **Navigasi:** `[x]` Navbar atas sederhana + Tab di dalam ruang kelompok

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Sitemap & Matriks Route
| Route | Nama Halaman | Akses / Role | Tujuan Utama | Fitur Terkait |
|---|---|---|---|---|
| `/` | Landing Page | Publik | Menjelaskan manfaat KelasKita + CTA Mulai / Masuk | - |
| `/register` | Registrasi | Guest | Buat akun Mahasiswa / Dosen | `FEAT-01` |
| `/login` | Login | Guest | Masuk ke akun | `FEAT-01` |
| `/dashboard` | Daftar Kelompok | Login (Semua) | Lihat kelompok diikuti, tombol Buat / Gabung Kelompok | `FEAT-02` |
| `/groups/[id]` | Ruang Kelompok | Anggota Kelompok | Tab **Daftar Tugas** & Tab **Rekap Kontribusi**, bar progres | `FEAT-02`, `FEAT-03`, `FEAT-05` |
| `/groups/[id]/tasks/[taskId]` | Detail Tugas | Anggota Kelompok | Lihat detail, ubah status, tambah komentar & link bukti | `FEAT-03`, `FEAT-04` |

### 2. Struktur Navigasi
- **Desktop & Mobile:** Topbar ringkas berisi logo `KelasKita` (link ke `/dashboard`), nama pengguna + badge peran (`Mahasiswa` / `Dosen`), dan tombol **Keluar**. Di dalam `/groups/[id]`, gunakan 2 tab: **Tugas** dan **Rekap Kontribusi** (plus tombol salin kode gabung untuk Ketua).

### 3. Blueprint Halaman Kunci

#### Ruang Kelompok — `Route: /groups/[id]`
- **Blok atas ke bawah:**
  1. Header kelompok: nama kelompok, mata kuliah, badge kode undangan + tombol salin (Ketua), dan 3 angka ringkas (Total Tugas, Selesai, Terlambat) + progress bar.
  2. Tab switcher: `Daftar Tugas` | `Rekap Kontribusi`.
  3. Filter cepat (di Tab Tugas): `Semua` | `Tugas Saya` | `Belum` | `Dikerjakan` | `Selesai`.
  4. Daftar tugas berbentuk baris/list rapi (judul, nama penanggung jawab, tenggat, badge status).
- **Primary CTA:** `+ Tambah Tugas` (hanya tampil untuk `LEADER`).
- **Perilaku HP (`< 768px`):** Header menumpuk vertikal, daftar tugas berubah menjadi kartu baris satu kolom dengan area tap >= 44px.
