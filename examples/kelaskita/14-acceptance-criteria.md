# 14 — Acceptance Criteria (Kriteria Penerimaan & Uji)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Prioritas kualitas:** Semua fitur `MUST` jalan lancar, nyaman dipakai di HP, izin akses sesuai role, tampilan bersih & jelas.
- **Penguji:** Diri sendiri + uji coba ke 1 kelompok teman kuliah (5 orang).

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Skenario Uji Fungsional
| ID Uji | Fitur | Skenario (`Given / When / Then`) | Hasil Diharapkan |
|---|---|---|---|
| `AC-01` | `FEAT-01` | **Given** pengunjung di `/register`, **When** mengisi data valid dengan tipe `Mahasiswa` dan submit, **Then** akun tersimpan, sesi aktif, dan diarahkan ke `/dashboard`. | Login sukses tanpa error |
| `AC-02` | `FEAT-02` | **Given** Ketua membuat kelompok baru, **When** Anggota memasukkan kode 6 karakter di `/dashboard`, **Then** Anggota langsung masuk ke `/groups/[id]` dengan role `MEMBER`. | Anggota melihat daftar tugas kelompok |
| `AC-03` | `FEAT-02` | **Given** pengguna memasukkan kode acak yang tidak terdaftar, **When** klik Gabung, **Then** tampil pesan error ramah dan input tidak terhapus. | Tidak crash, error jelas |
| `AC-04` | `FEAT-03` | **Given** Ketua membuat tugas dan menugaskan ke Nadia, **When** Nadia mengubah status menjadi `Selesai`, **Then** progress bar kelompok dan rekap kontribusi Nadia langsung bertambah. | Persentase akurat |
| `AC-05` | `FEAT-03` | **Given** Anggota mencoba memanggil endpoint `DELETE` atau mengubah status tugas anggota lain, **When** request dikirim ke server, **Then** server menolak dengan `HTTP 403`. | Hak akses terjaga di server |
| `AC-06` | `FEAT-04` | **Given** Dosen bergabung ke kelompok, **When** membuka detail tugas dan menulis komentar evaluasi, **Then** komentar tampil dengan badge **"Catatan Dosen"** dan Dosen tidak melihat tombol tambah/hapus tugas. | Read-only tugas + evaluasi berjalan |
| `AC-07` | `FEAT-04` | **Given** Anggota memasukkan link `javascript:alert(1)` pada kolom bukti, **When** submit komentar, **Then** server menolak dengan `HTTP 400` dan pesan validasi URL. | Proteksi XSS berjalan |

### 2. Checklist Kualitas Global
- [ ] Tidak ada horizontal overflow pada lebar `360px` (HP) maupun `1440px` (Desktop).
- [ ] Seluruh halaman menampilkan loading skeleton, empty state, dan pesan error ramah.
- [ ] Tidak ada tombol Primary ganda dalam satu panel aksi.
