# 12 — Security & Privacy Specification (Keamanan & Privasi)

- **Status:** `BELUM DIISI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `-`

> **PENTING:** Jangan pernah menuliskan password, API key, secret token, atau data pribadi nyata di dokumen ini. Cukup sebutkan **jenis datanya**.

---

## Bagian A — Input Pengguna

### 1. Jenis data pribadi / sensitif yang disimpan
- [ ] Tidak menyimpan data pribadi
- [ ] Nama dan email
- [ ] Nomor telepon
- [ ] Alamat fisik
- [ ] Data pembayaran *(wajib lewat payment gateway, jangan simpan nomor kartu sendiri)*
- [ ] Dokumen / foto unggahan pengguna
- [ ] Data anak / siswa / mahasiswa
- [ ] Data kesehatan / sensitif lainnya
- [ ] Belum tahu

### 2. Perlindungan yang diharapkan
- [ ] Login aman (password ter-hash, sesi terenkripsi)
- [ ] Pembatasan akses ketat per role & kepemilikan data
- [ ] Verifikasi email saat registrasi
- [ ] Pembatasan percobaan login (rate limiting)
- [ ] Validasi jenis & ukuran file unggahan
- [ ] Backup database berkala
- [ ] Riwayat aktivitas (audit log) untuk aksi penting
- [ ] Persetujuan kebijakan privasi
- [ ] Belum tahu, minta rekomendasi AI

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Matriks Hak Akses (Authorization Matrix)
| Resource / Aksi | Guest | Role 1 | Role 2 | Admin |
|---|---|---|---|---|
| Lihat data | Tidak | Hanya tim sendiri | Ya | Semua |
| Edit / Hapus | Tidak | Hanya milik sendiri | Ya | Semua |

### 2. Kontrol Keamanan Wajib (Untuk AI Coding Agent)
- **Authentication:** *(misal: cookie `HttpOnly`, `Secure`, `SameSite=Lax`; password hash bcrypt/argon2)*
- **Authorization:** Validasi role & kepemilikan data wajib dilakukan di **server-side** untuk setiap mutasi dan baca data privat (bukan hanya menyembunyikan tombol di UI).
- **Input Validation & Injection:** Validasi schema di server (misal Zod), gunakan parameterized query/ORM.
- **Upload File (jika ada):** Batasi ekstensi/MIME type, batas ukuran maksimal (misal 5MB), nama file acak.
- **Secrets Management:** Semua kunci rahasia wajib disimpan di environment variables (`.env` masuk `.gitignore`).

### 3. Risiko & Batasan
- Catat risiko keamanan utama proyek dan langkah mitigasinya.
- *Disclaimer:* Checklist ini adalah baseline untuk MVP dan tidak menggantikan security audit/pentest profesional untuk sistem finansial, medis, atau skala kritikal.
