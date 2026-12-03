# 02 — Product Requirements (Kebutuhan Produk)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna

### 1. Jenis pengguna (Role)
| Jenis pengguna | Apa yang boleh dilakukan? | Data yang boleh dilihat? |
|---|---|---|
| Ketua Kelompok | Buat kelompok, lihat kode gabung, tambah/ubah/hapus tugas, bagi tugas ke anggota, update status, komentar | Semua tugas, progres, dan anggota di kelompok yang dibuatnya |
| Anggota | Gabung kelompok via kode, lihat daftar tugas, update status tugas miliknya, tambah komentar & link/file bukti | Semua tugas & progres di kelompok yang diikutinya |
| Dosen | Gabung kelompok via kode (mode pengamat), lihat progres & rekap kontribusi, beri catatan evaluasi pada tugas | Semua tugas, bukti, dan rekap kontribusi kelompok yang diikutinya (read-only untuk struktur tugas) |

### 2. Fitur yang dibutuhkan
- **Akun dan akses:** `[x]` Login email dan password, `[x]` Registrasi pengguna, `[x]` Beberapa jenis role/hak akses, `[x]` Undangan melalui kode/link.
- **Pengelolaan data:** `[x]` Tambah data, `[x]` Lihat detail data, `[x]` Ubah data, `[x]` Hapus data, `[x]` Cari dan filter, `[x]` Unggah tautan/dokumen bukti.
- **Komunikasi dan kolaborasi:** `[x]` Komentar pada tugas.
- **Dashboard dan laporan:** `[x]` Ringkasan angka/statistik progres, `[x]` Filter berdasarkan status/anggota.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Daftar Kebutuhan Fungsional & Prioritas
| ID | Nama Fitur | Role Terkait | Prioritas | Ringkasan Perilaku |
|---|---|---|---|---|
| `REQ-01` | Registrasi & Login Email | Semua | `MUST` | Daftar akun (nama, email, password, tipe akun: Mahasiswa / Dosen) dan login sesi aman |
| `REQ-02` | Buat & Gabung Kelompok | Ketua, Anggota, Dosen | `MUST` | Mahasiswa yang membuat kelompok otomatis menjadi `Ketua` di kelompok tersebut; anggota/dosen gabung dengan kode 6 karakter |
| `REQ-03` | Manajemen Tugas (CRUD) | Ketua | `MUST` | Ketua membuat, mengedit, menghapus tugas, menentukan penanggung jawab, deskripsi, dan tenggat |
| `REQ-04` | Update Status Tugas | Ketua, Anggota | `MUST` | Anggota mengubah status tugas yang ditugaskan kepadanya (`Belum` → `Dikerjakan` → `Selesai`) |
| `REQ-05` | Bukti Pengerjaan & Komentar | Semua | `MUST` | Anggota melampirkan link/file bukti & komentar progres; Dosen memberi catatan evaluasi |
| `REQ-06` | Ringkasan Progres & Rekap Kontribusi | Semua | `MUST` | Menampilkan persentase tugas selesai, tugas lewat tenggat, dan jumlah tugas selesai per anggota |
| `REQ-07` | Filter & Pencarian Tugas | Semua | `SHOULD` | Filter tugas berdasarkan status dan penanggung jawab |
| `REQ-08` | Ekspor Rekap ke CSV/PDF | Dosen, Ketua | `COULD` | Unduh ringkasan kontribusi kelompok |

### 2. Kebutuhan Non-Fungsional (NFR)
- **Performa:** Halaman dashboard kelompok terbuka < 2 detik pada jaringan 4G standar.
- **Responsivitas:** Nyaman digunakan di layar HP (`360px`) maupun laptop (`1280px–1440px`).
- **Bahasa & Zona Waktu:** Seluruh antarmuka berbahasa Indonesia, format tanggal `DD MMM YYYY` (WIB).

### 3. Fitur yang Sengaja Ditunda (`NOT NOW`)
- Chat real-time / WebSocket (mahasiswa sudah pakai WhatsApp untuk obrolan cepat).
- Notifikasi WhatsApp/Email otomatis (menghemat biaya & kompleksitas MVP).
- Upload file berukuran besar > 5MB (di MVP fokus pada link Google Drive/Docs/GitHub + unggah PDF/gambar <= 5MB).
