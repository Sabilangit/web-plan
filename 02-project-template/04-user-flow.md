# 04 — User Flow (Alur Pengguna)

- **Status:** `BELUM DIISI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `-`

---

## Bagian A — Input Pengguna

### 1. Aktivitas utama pengguna
Ceritakan langkah utama dari awal sampai selesai.
Contoh: *pengunjung mencari produk, membuka detail, lalu menghubungi penjual.*

Jawaban: ...

### 2. Model akses & login
- [ ] Tidak perlu login — semua fitur terbuka
- [ ] Login hanya untuk fitur tertentu
- [ ] Semua pengguna wajib login sejak awal
- [ ] Pengunjung bisa melihat, tetapi wajib login untuk membuat/mengubah data
- [ ] Belum tahu, minta rekomendasi AI

### 3. Alur kunci yang dibutuhkan
- [ ] Registrasi / login / logout
- [ ] Membuat atau mengirim data baru
- [ ] Mencari, memfilter, dan melihat detail data
- [ ] Mengedit / menghapus data
- [ ] Mengunggah file / gambar
- [ ] Membayar / memesan
- [ ] Mengirim komentar / pesan
- [ ] Melihat dashboard / laporan
- [ ] Lainnya: ...

### 4. Kondisi khusus yang perlu ditangani
Ceritakan apa yang diinginkan jika:
- Pengguna belum login: ...
- Data masih kosong: ...
- Internet terputus / server error: ...
- Pengguna tidak punya izin akses: ...
- Pengguna salah mengisi form: ...

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram Alur Utama (Mermaid)
```mermaid
flowchart LR
    A[Mulai] --> B[Langkah Utama] --> C[Selesai]
```

### 2. Daftar Alur Langkah-demi-Langkah
Untuk setiap alur utama (`FLOW-01`, `FLOW-02`, dst.):
- **ID & Nama Alur:** `FLOW-01 — ...`
- **Fitur Terkait IDs:** `FEAT-01`
- **Halaman Terkait IDs:** `PAGE-01`
- **Aktor:** ...
- **Prasyarat:** ...
- **Langkah Sukses (Happy Path):**
  1. ...
- **Alternatif / Gagal (Error Path):**
  - ...

### 3. Matriks Kondisi Khusus (Edge Cases)
| Kondisi | Perilaku Sistem yang Diharapkan | Pesan / UI ke Pengguna |
|---|---|---|
| Belum login | Redirect ke `/login` + simpan URL asal | *"Silakan masuk untuk melanjutkan."* |
| Data kosong | Tampilkan empty state + tombol aksi utama | ... |
| Tidak punya izin | Blokir aksi (HTTP 403) | ... |
| Input tidak valid | Pertahankan input + sorot field error | ... |
