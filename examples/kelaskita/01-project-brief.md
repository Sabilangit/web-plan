# 01 — Project Brief (Formulir Ide Proyek)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna

### 1. Nama sementara & Tier proyek
- **Nama website/app:** KelasKita
- **Perkiraan Tier Proyek:**
  - [x] `Standard` — Web app dengan login & database / dashboard / alat kerja

### 2. Ceritakan ide dalam bahasa sendiri
> "Gue mau website buat mengatur tugas kelompok kuliah. Ketua bisa bagi tugas, anggota bisa update progres, dosen bisa lihat hasilnya tanpa harus nanya-nanya di grup WhatsApp."

### 3. Website ini dibuat untuk apa? (pilih maksimal 3)
- [x] Mengelola pekerjaan/tugas
- [x] Belajar atau mengajar

### 4. Masalah apa yang ingin diselesaikan?
- [x] Proses masih manual
- [x] Data tersebar di banyak tempat
- [x] Sulit berkomunikasi/berkolaborasi

Ceritakan contoh kejadian nyata: Pembagian tugas sering tenggelam di chat WhatsApp, anggota lupa deadline, dan dosen tidak tahu siapa saja anggota yang benar-benar berkontribusi.

### 5. Siapa yang akan menggunakan?
- [x] Siswa/mahasiswa
- [x] Guru/dosen/pengelola
- [x] Beberapa kelompok sekaligus

### 6. Platform utama
- [x] Semua perangkat (prioritas utama: HP untuk cek/update cepat, desktop untuk ketua/dosen memantau rekap)

### 7. Target rilis versi pertama
- [x] MVP: versi awal dengan fitur inti saja

### 8. Batasan proyek
- **Target waktu:** 3 minggu (selesai sebelum UTS)
- **Anggaran layanan/hosting:** Gratis / free tier dulu
- **Tim yang terlibat:** 1 orang dibantu AI Coding Agent
- **Hal yang wajib dipertahankan:** Super mudah dipakai mahasiswa tanpa tutorial panjang
- **Hal yang sengaja DI LUAR CAKUPAN versi pertama:** Chat real-time, notifikasi WhatsApp otomatis, integrasi Google Classroom, sistem penilaian otomatis

### 9. Ukuran keberhasilan
1 kelompok mahasiswa (5 orang) dan 1 dosen bisa membuat kelompok, membagi minimal 5 tugas, mengupdate progres sampai selesai, dan dosen melihat rekap kontribusi dalam < 5 menit tanpa bertanya cara pakai.

### 10. Hal yang belum diketahui
Stack teknologi yang murah/gratis dan cara paling simpel supaya anggota bisa masuk ke kelompok yang benar.

---

## Bagian B — Output Spesifikasi (Diisi AI)

- **Ringkasan Eksekutif:** KelasKita adalah web app manajemen tugas kelompok kuliah ringan yang memusatkan pembagian tugas, pembaruan status progres, bukti pengerjaan, dan pemantauan kontribusi anggota dalam satu ruang kerja untuk Ketua Kelompok, Anggota, dan Dosen. `[DISETUJUI]`
- **Problem Statement:** Pembagian tugas kelompok melalui aplikasi chat membuat daftar tugas cepat tenggelam, status pengerjaan tidak transparan, dan dosen kesulitan memverifikasi kontribusi tiap mahasiswa. `[FAKTA]`
- **Tier Proyek Disepakati:** `Standard` — Membutuhkan autentikasi, 3 role dengan izin berbeda, dan database relasional, tanpa pembayaran atau integrasi pihak ketiga kompleks. `[DISETUJUI]`
- **In-Scope (Versi 1 / MVP):**
  - Autentikasi email + password dengan pemilihan peran (`Mahasiswa` / `Dosen`).
  - Pembuatan kelompok & gabung kelompok via kode undangan 6 karakter.
  - Pembagian tugas (judul, penanggung jawab, tenggat, status `Belum` / `Dikerjakan` / `Selesai`).
  - Komentar progres & lampiran link/file bukti pengerjaan.
  - Ringkasan progres kelompok & rekap kontribusi per anggota.
- **Out-of-Scope (Ditunda ke Versi Berikutnya):**
  - Live chat antar anggota, notifikasi email/WhatsApp otomatis, penilaian nilai angka, integrasi LMS kampus.
- **Metrik Keberhasilan Terukur:**
  - Waktu onboarding dari daftar hingga gabung kelompok < 2 menit.
  - 100% tugas kelompok memiliki penanggung jawab, tenggat, dan status terkini.
