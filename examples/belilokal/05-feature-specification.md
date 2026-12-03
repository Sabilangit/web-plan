# 05 — Feature Specification (Spesifikasi Detail Fitur)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
Seluruh fitur inti V1 dirinci menjadi 6 modul (`FEAT-01` sampai `FEAT-06`) yang saling terhubung dengan RBAC dan transaksi pembayaran.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### `FEAT-01` — Katalog & Detail Produk
- **Prioritas:** `MUST` | **Referensi:** `REQ-01` | **Role:** Publik
- **Halaman:** `/`, `/products`, `/products/[slug]`
- **Aturan:** Hanya produk dengan `is_active = true` yang tampil di katalog publik. Produk dengan `stock = 0` tetap tampil dengan badge **"Habis"** dan tombol keranjang dinonaktifkan.

### `FEAT-02` — Autentikasi, Reset Password & RBAC
- **Prioritas:** `MUST` | **Referensi:** `REQ-02` | **Role:** Semua
- **Halaman:** `/register`, `/login`, `/forgot-password`, `/reset-password`
- **Business Rules:** Registrasi publik selalu membuat akun dengan role `CUSTOMER`. Akun `STAFF` hanya dapat dibuat oleh `ADMIN` melalui `/admin/staff`. Token reset password berlaku 30 menit dan satu kali pakai.

### `FEAT-03` — Keranjang & Checkout Atomik
- **Prioritas:** `MUST` | **Referensi:** `REQ-03` | **Role:** `CUSTOMER`
- **Halaman:** `/cart`, `/checkout`
- **Input Alamat:**
  | Field | Tipe | Wajib? | Aturan Validasi |
  |---|---|---|---|
  | `recipient_name` | `text` | Ya | 2–80 karakter |
  | `phone` | `text` | Ya | Format nomor Indonesia (`08...` / `+62...`, 10–15 digit) |
  | `address_line` | `textarea` | Ya | 10–300 karakter |
  | `city` | `text` | Ya | 2–80 karakter |
  | `postal_code` | `text` | Ya | 5 digit angka |
  | `shipping_zone` | `enum` | Ya | `JABODETABEK` (Rp 15.000), `JAWA_BALI` (Rp 25.000), `LUAR_JAWA` (Rp 45.000) |
- **Aturan Anti-Tampering:** Client hanya mengirim `{ items: [{ productId, qty }], shippingAddress, shippingZone }`. Server mengabaikan harga apa pun dari client dan menghitung `subtotal`, `shipping_cost`, serta `grand_total` langsung dari tabel `products`.

### `FEAT-04` — Pembayaran Midtrans Snap & Webhook Idempoten
- **Prioritas:** `MUST` | **Referensi:** `REQ-04`, `REQ-05` | **Role:** `CUSTOMER`, Sistem
- **Halaman:** `/orders`, `/orders/[orderNumber]`
- **Aturan:**
  - `order_number` memakai format unik mudah dibaca: `BL-YYYYMMDD-XXXX`.
  - Pemotongan stok terjadi saat order dibuat (`PENDING_PAYMENT`) dengan kondisi `WHERE stock >= qty` di dalam DB transaction; stok dikembalikan otomatis jika status berubah ke `EXPIRED` atau `CANCELLED`.
  - Webhook wajib lolos cek `SHA-512(order_id + status_code + gross_amount + MIDTRANS_SERVER_KEY) === signature_key`.

### `FEAT-05` — Panel Pemenuhan Pesanan (`STAFF` & `ADMIN`)
- **Prioritas:** `MUST` | **Referensi:** `REQ-06` | **Role:** `STAFF`, `ADMIN`
- **Halaman:** `/ops/orders`, `/ops/orders/[id]`
- **Aturan:** Transisi status harus valid sesuai state machine (`PAID` → `PACKING` → `SHIPPED`). Untuk pindah ke `SHIPPED`, wajib mengisi `courier_name` (JNE / J&T / SiCepat / AnterAja / Paxel) dan `tracking_number` (min 6 karakter). Setiap perubahan status tercatat otomatis di `audit_logs`.

### `FEAT-06` — Panel Admin: Produk, Upload Foto R2, Staff & Audit Log
- **Prioritas:** `MUST` | **Referensi:** `REQ-07`, `REQ-08` | **Role:** `ADMIN`
- **Halaman:** `/admin`, `/admin/products`, `/admin/staff`, `/admin/audit-logs`
- **Aturan:** Upload foto menggunakan presigned URL ke Cloudflare R2 (hanya `image/jpeg`, `image/png`, `image/webp`, maks 3MB, maks 4 foto/produk). Setiap ubah harga, ubah stok manual, nonaktifkan produk, atau ubah status akun `STAFF` wajib menulis baris ke `audit_logs` berisi `actor_id`, `action`, `before_json`, dan `after_json`.
