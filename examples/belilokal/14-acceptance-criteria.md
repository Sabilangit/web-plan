# 14 — Acceptance Criteria (Kriteria Penerimaan & Uji)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Prioritas kualitas:** Nol bug pembayaran, stok tidak pernah minus, Staff tidak bisa mengutak-atik harga/audit log, nyaman dipakai belanja lewat HP.
- **Penguji:** Pemilik toko + 2 staff gudang + simulasi transaksi Sandbox.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Skenario Uji Fungsional & Keamanan
| ID Uji | Fitur | Skenario (`Given / When / Then`) | Hasil Diharapkan |
|---|---|---|---|
| `AC-01` | `FEAT-01` | **Given** produk memiliki `stock = 0`, **When** pengunjung membuka `/products/[slug]`, **Then** tampil badge **"Habis"** dan tombol Tambah ke Keranjang nonaktif. | Tidak bisa masukkan item habis |
| `AC-02` | `FEAT-03` | **Given** client memodifikasi payload checkout dengan menyisipkan harga `price: 1`, **When** `POST /api/checkout` diproses, **Then** server mengabaikan harga client dan menagih sesuai `products.price_idr` di database. | Anti price-tampering lulus |
| `AC-03` | `FEAT-03` | **Given** produk tersisa `stock = 1`, **When** 2 `CUSTOMER` mengirim `POST /api/checkout` secara bersamaan, **Then** hanya 1 order yang berhasil (`201`) dan 1 lainnya mendapat `409 INSUFFICIENT_STOCK` dengan `stock` tetap `0`. | Anti overselling lulus |
| `AC-04` | `FEAT-04` | **Given** order berstatus `PENDING_PAYMENT`, **When** Midtrans mengirim webhook `settlement` dengan signature valid, **Then** status berubah ke `PAID`, `payments.paid_at` terisi, dan email konfirmasi terkirim. | Pelunasan otomatis berjalan |
| `AC-05` | `FEAT-04` | **Given** webhook `settlement` yang sama dikirim ulang (duplikat) atau dikirim dengan `signature_key` salah, **Then** duplikat mengembalikan `200` tanpa kirim email kedua, dan signature salah ditolak `401`. | Idempotency & verifikasi HMAC lulus |
| `AC-06` | `FEAT-04` | **Given** order `PENDING_PAYMENT` melewati `expires_at` (24 jam), **When** cron `/api/cron/expire-orders` atau webhook `expire` berjalan, **Then** status berubah ke `EXPIRED` dan stok produk dikembalikan. | Reservasi stok kembali akurat |
| `AC-07` | `FEAT-05` | **Given** `STAFF` login dan membuka `/ops/orders/[id]` berstatus `PACKING`, **When** mengisi kurir & nomor resi lalu submit, **Then** status berubah ke `SHIPPED`, tercatat di `audit_logs`, dan email resi terkirim ke `CUSTOMER`. | Alur pengiriman & audit lulus |
| `AC-08` | `FEAT-06` | **Given** `STAFF` mencoba memanggil `PATCH /api/admin/products/[id]` atau `GET /api/admin/audit-logs`, **When** request masuk ke server, **Then** server menolak dengan `HTTP 403`. | RBAC ketat di server lulus |
| `AC-09` | `FEAT-02` | **Given** IP yang sama mengirim 11 percobaan login salah dalam 15 menit, **When** percobaan ke-11 masuk, **Then** server menolak dengan `HTTP 429` dan header `Retry-After`. | Rate limiting bekerja |
| `AC-10` | `FEAT-06` | **Given** `ADMIN` mengubah harga produk dari `125000` ke `135000`, **When** membuka `/admin/audit-logs`, **Then** tampil baris baru berisi nama Admin, `PRODUCT_PRICE_UPDATED`, `before_json`, dan `after_json`, sedangkan harga pada order lama tetap `125000`. | Audit log & snapshot harga lulus |

### 2. Checklist Kualitas Global
- [ ] Tidak ada horizontal overflow pada `360px` (HP) maupun `1440px` (Desktop).
- [ ] Seluruh gambar produk memakai format optimal, rasio `4:5` konsisten, dan atribut `alt` terisi.
- [ ] Tidak ada secret atau nilai `.env` yang muncul di bundle frontend maupun log error publik.
