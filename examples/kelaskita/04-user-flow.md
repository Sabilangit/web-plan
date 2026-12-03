# 04 — User Flow (Alur Pengguna)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Model akses:** `[x]` Semua pengguna wajib login sejak awal (kecuali halaman landing publik).
- **Aktivitas utama:** Daftar → buat/gabung kelompok → bagi tugas → anggota update progres & kirim bukti → dosen pantau rekap & beri catatan.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram Alur Utama (Mermaid)
```mermaid
flowchart LR
    A[Landing / Login] --> B[Dashboard Daftar Kelompok]
    B -->|Ketua| C[Buat Kelompok -> Dapat Kode 6 Karakter]
    B -->|Anggota / Dosen| D[Input Kode 6 Karakter -> Gabung]
    C --> E[Ruang Kelompok]
    D --> E
    E -->|Ketua| F[Buat & Assign Tugas]
    E -->|Anggota| G[Update Status & Kirim Bukti]
    E -->|Dosen| H[Lihat Rekap & Tulis Catatan Evaluasi]
```

### 2. Daftar Alur Langkah-demi-Langkah
- **`FLOW-01` — Onboarding & Gabung Kelompok:**
  1. Pengguna membuka `/register`, mengisi nama, email, password, dan memilih tipe akun (`Mahasiswa` atau `Dosen`).
  2. Setelah daftar sukses, otomatis diarahkan ke `/dashboard`.
  3. Mahasiswa bisa klik **Buat Kelompok** (menjadi Ketua) atau **Gabung Kelompok** dengan kode 6 karakter (menjadi Anggota). Dosen klik **Gabung Kelompok** dengan kode yang sama (otomatis masuk sebagai Pengamat/Dosen).
- **`FLOW-02` — Pembagian & Penyelesaian Tugas:**
  1. Ketua membuka ruang kelompok `/groups/[id]`, klik **Tambah Tugas**, isi judul, deskripsi singkat, penanggung jawab, dan tenggat.
  2. Anggota membuka detail tugas, mengubah status dari `Belum` ke `Dikerjakan`, lalu ke `Selesai` sambil menempelkan link/file bukti dan catatan progres.
  3. Persentase progres kelompok dan tabel kontribusi otomatis diperbarui.

### 3. Matriks Kondisi Khusus (Edge Cases)
| Kondisi | Perilaku Sistem yang Diharapkan | Pesan / UI ke Pengguna |
|---|---|---|
| Belum login saat buka `/groups/[id]` | Redirect ke `/login?next=/groups/[id]` | *"Silakan masuk terlebih dahulu untuk membuka kelompok."* |
| Kode undangan salah / tidak ditemukan | Tampilkan error inline tanpa hapus teks input | *"Kode kelompok tidak ditemukan. Periksa kembali kode dari ketua kelompok."* |
| Kelompok belum punya tugas | Tampilkan empty state | Untuk Ketua: tombol **"Buat Tugas Pertama"**. Untuk Anggota/Dosen: *"Belum ada tugas yang dibagikan."* |
| Anggota mencoba hapus tugas atau edit tugas orang lain | Server tolak (`HTTP 403`) & tombol tidak ditampilkan | *"Anda tidak memiliki izin untuk mengubah tugas ini."* |
