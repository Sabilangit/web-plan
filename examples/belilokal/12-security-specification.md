# 12 — Security & Privacy Specification (Keamanan & Privasi)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

> **PENTING:** Tidak ada nomor kartu kredit atau kredensial bank yang disentuh atau disimpan oleh server BeliLokal — seluruh pemrosesan pembayaran didelegasikan ke **Midtrans Snap (PCI-DSS compliant)**.

---

## Bagian A — Input Pengguna
- **Data pribadi disimpan:** `[x]` Nama, email, nomor telepon, dan alamat pengiriman (hanya untuk pemenuhan pesanan).
- **Perlindungan wajib:** `[x]` Login aman, `[x]` RBAC ketat 3 role, `[x]` Rate limiting, `[x]` Verifikasi webhook pembayaran, `[x]` Anti manipulasi harga, `[x]` Audit log, `[x]` Validasi upload gambar.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Matriks Hak Akses (RBAC Authorization Matrix)
| Resource / Aksi | Guest | `CUSTOMER` | `STAFF` | `ADMIN` |
|---|---|---|---|---|
| Lihat katalog produk aktif | Ya | Ya | Ya | Ya |
| Checkout & bayar pesanan | Tidak (`401`) | Ya | Tidak (`403`) | Tidak (`403`) |
| Lihat pesanan milik sendiri | Tidak | Ya | Tidak | Ya |
| Lihat seluruh pesanan & alamat kirim | Tidak | Tidak (`403`) | Ya | Ya |
| Ubah status `PAID` → `PACKING` → `SHIPPED` + resi | Tidak | Tidak (`403`) | Ya | Ya |
| Tambah / ubah harga / ubah stok / nonaktifkan produk | Tidak | Tidak (`403`) | **Tidak (`403`)** | Ya |
| Kelola akun `STAFF` | Tidak | Tidak (`403`) | Tidak (`403`) | Ya |
| Lihat dashboard omzet & `audit_logs` | Tidak | Tidak (`403`) | Tidak (`403`) | Ya |
| Proses status `REFUNDED` | Tidak | Tidak (`403`) | Tidak (`403`) | Ya |

### 2. Kontrol Keamanan Wajib (Untuk AI Coding Agent)
- **Authentication & Session:** Hash password `bcryptjs` (cost >= 12). Cookie sesi wajib `HttpOnly`, `Secure`, `SameSite=Lax`. Saat akun `STAFF` dinonaktifkan (`is_active = false`), sesi langsung ditolak pada pengecekan server berikutnya.
- **Server-Side RBAC & Ownership Guard:** Setiap route `/api/ops/*` wajib memeriksa `role in ['STAFF', 'ADMIN']` dan `is_active === true`; setiap route `/api/admin/*` wajib memeriksa `role === 'ADMIN'`; setiap route `/api/orders/[orderNumber]` wajib memeriksa `order.user_id === session.userId`.
- **Anti Price-Tampering:** Harga satuan, subtotal, ongkir, dan grand total **wajib dihitung ulang di server** dari database.
- **Webhook Security:** `/api/webhooks/midtrans` wajib memverifikasi `signature_key` menggunakan `crypto.timingSafeEqual` terhadap hasil SHA-512 dan mengecek `gross_amount` cocok dengan `orders.grand_total_idr`.
- **Rate Limiting (Upstash Redis):** Wajib aktif di `/api/auth/login`, `/api/auth/register`, `/api/auth/forgot-password`, `/api/checkout`, dan `/api/webhooks/midtrans` (balas `HTTP 429` dengan header `Retry-After`).
- **Audit Trail Immutable:** Tabel `audit_logs` tidak boleh memiliki endpoint `UPDATE` atau `DELETE`.
- **Upload Safety:** Presigned URL R2 membatasi tipe MIME (`image/jpeg`, `image/png`, `image/webp`), ukuran <= 3MB, dan memakai key UUID acak (bukan nama file asli user).

### 3. Risiko & Batasan
- **Risiko tersisa:** Akun `ADMIN` tunggal yang bocor dapat mengubah harga produk. *Mitigasi:* Wajib gunakan password unik panjang (>= 14 karakter) dan aktifkan 2FA pada dashboard Midtrans/Vercel/Cloudflare.
- *Disclaimer:* Sebelum mengaktifkan `MIDTRANS_IS_PRODUCTION=true`, lakukan pengujian end-to-end penuh di Midtrans Sandbox dan review keamanan kode checkout + webhook.
