# 12 — Security & Privacy Specification (Keamanan & Privasi)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Data pribadi disimpan:** `[x]` Nama dan email (mahasiswa & dosen). Tidak menyimpan NIM, nomor telepon, atau data pembayaran.
- **Perlindungan diharapkan:** `[x]` Login aman, `[x]` Pembatasan akses ketat per role & kelompok, `[x]` Validasi link bukti.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Matriks Hak Akses (Authorization Matrix)
| Resource / Aksi | Guest | `MEMBER` | `LEADER` | `LECTURER` |
|---|---|---|---|---|
| Buat kelompok baru | Tidak | Ya (jadi Ketua) | Ya | Tidak |
| Lihat tugas & rekap kelompok sendiri | Tidak | Ya | Ya | Ya |
| Lihat kelompok lain (bukan anggota) | Tidak | Tidak (`403`) | Tidak (`403`) | Tidak (`403`) |
| Tambah / edit detail / hapus tugas | Tidak | Tidak (`403`) | Ya | Tidak (`403`) |
| Ubah status tugas milik sendiri | Tidak | Ya | Ya | Tidak (`403`) |
| Ubah status tugas anggota lain | Tidak | Tidak (`403`) | Ya | Tidak (`403`) |
| Tulis komentar & bukti / evaluasi | Tidak | Ya | Ya | Ya (badge Dosen) |

### 2. Kontrol Keamanan Wajib
- **Password & Sesi:** Hash password dengan `bcryptjs` (cost >= 10). Token sesi disimpan di cookie `HttpOnly`, `Secure` (di produksi), `SameSite=Lax`.
- **Server-Side Authorization:** Semua cek `group_members.role` dan `task.assignee_id` dilakukan di API Route Handler, tidak pernah mengandalkan penyembunyian tombol di frontend saja.
- **Proteksi XSS pada Link Bukti:** `evidence_url` wajib divalidasi hanya menerima skema `http://` atau `https://` (tolak `javascript:` dan `data:`).
- **Validasi Input:** Semua request body divalidasi dengan Zod sebelum menyentuh Prisma ORM.
