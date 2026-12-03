# 11 — API & Integration Specification (Kontrak API & Integrasi)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Opsional (`Standard`), Wajib (`Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Alur otomatis diharapkan:**
  1. Setelah pembeli menyelesaikan bayar QRIS/VA di Midtrans, status pesanan otomatis jadi `PAID` dan email konfirmasi terkirim.
  2. Setelah Staff memasukkan kurir & nomor resi, status otomatis jadi `SHIPPED` dan email resi terkirim.
  3. Jika pesanan tidak dibayar lewat 24 jam, status otomatis jadi `EXPIRED` dan stok kembali tersedia.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Daftar Endpoint Internal (Next.js Route Handlers)
| Method & Path | Fungsi | Auth / Role | Rate Limit | Request Singkat | Response Sukses | Error Umum |
|---|---|---|---|---|---|---|
| `POST /api/auth/register` | Daftar Customer baru | Publik | 5 req/15m per IP | `{ name, email, password }` | `201 { user }` | `409` email ada, `429` |
| `POST /api/auth/login` | Login semua role | Publik | 10 req/15m per IP+email | `{ email, password }` | `200 { user }` | `401`, `429` |
| `POST /api/auth/forgot-password` | Kirim link reset password | Publik | 3 req/15m per IP | `{ email }` | `200 { ok: true }` *(selalu 200 anti user-enumeration)* | `429` |
| `POST /api/auth/reset-password` | Set password baru | Publik (token) | 5 req/15m per IP | `{ token, newPassword }` | `200 { ok: true }` | `400` token kadaluarsa |
| `GET /api/products` | Katalog produk aktif | Publik | - | `?q=&category=&sort=&page=` | `200 { items, total }` | - |
| `POST /api/checkout` | Buat order atomik + token Snap | `CUSTOMER` | 10 req/10m per user | `{ items: [{ productId, qty }], shippingAddress, shippingZone, idempotencyKey }` | `201 { orderNumber, snapToken }` | `409` stok kurang, `429` |
| `GET /api/orders` & `GET /api/orders/[orderNumber]` | Riwayat & detail pesanan | `CUSTOMER` (pemilik) | - | - | `200 { order }` | `403` bukan pemilik |
| `POST /api/webhooks/midtrans` | Terima notifikasi Midtrans | Signature HMAC-SHA512 | 60 req/m per IP | Payload standar Midtrans | `200 { received: true }` | `401` signature tidak valid |
| `POST /api/cron/expire-orders` | Kadaluarsakan order > 24 jam | Header `Bearer CRON_SECRET` | - | - | `200 { expiredCount }` | `401` |
| `GET /api/ops/orders` | Daftar pesanan operasional | `STAFF`, `ADMIN` | - | `?status=&q=` | `200 { orders }` | `403` |
| `PATCH /api/ops/orders/[id]/status` | Update ke `PACKING` / `SHIPPED` + resi | `STAFF`, `ADMIN` | - | `{ status, courierName?, trackingNumber? }` | `200 { order }` | `400` transisi tidak valid, `403` |
| `POST /api/admin/products` & `PATCH /api/admin/products/[id]` | Kelola produk, harga & stok | `ADMIN` | - | `{ name, categoryId, priceIdr, stock, isActive, images }` | `200/201 { product }` | `403` (Staff ditolak!) |
| `POST /api/admin/uploads/presign` | Buat URL upload R2 | `ADMIN` | 20 req/10m per admin | `{ contentType, sizeBytes }` | `200 { uploadUrl, publicUrl }` | `400` file > 3MB / bukan gambar |
| `POST /api/admin/staff` & `PATCH /api/admin/staff/[id]` | Buat / nonaktifkan Staff | `ADMIN` | - | `{ name, email, password? / isActive? }` | `200/201 { staff }` | `403` |
| `GET /api/admin/audit-logs` | Lihat log perubahan | `ADMIN` | - | `?entityType=&page=` | `200 { logs, total }` | `403` |

### 2. Kontrak Integrasi Pihak Ketiga
| Layanan | Tujuan | Cara Trigger | Verifikasi & Idempotency | Fallback / Jika Gagal |
|---|---|---|---|---|
| **Midtrans Snap API** | Buat transaksi pembayaran QRIS & VA | `POST /api/checkout` (server-side) | `order_number` unik + header `Idempotency-Key` | Rollback reservasi stok, tampilkan pesan *"Gagal terhubung ke layanan pembayaran, silakan coba lagi."* |
| **Midtrans Webhook** | Konfirmasi pembayaran `settlement`/`expire`/`cancel` | Push otomatis dari Midtrans ke `/api/webhooks/midtrans` | Wajib verifikasi `SHA-512(order_id + status_code + gross_amount + MIDTRANS_SERVER_KEY)` + cek status order belum final | Jika DB error balas `500` agar Midtrans retry otomatis; jika duplikat balas `200` tanpa efek samping |
| **Resend Email API** | Kirim email reset password, order lunas (`PAID`), & nomor resi (`SHIPPED`) | Setelah event DB sukses | Kirim asinkron/terisolasi agar tidak memblokir webhook | Retry 2x; jika tetap gagal, catat error log tanpa me-rollback status pesanan |
| **Cloudflare R2** | Penyimpanan foto produk | Direct upload browser via presigned PUT URL (berlaku 5 menit) | Server validasi `contentType` (`jpeg/png/webp`) & `sizeBytes <= 3MB`, nama objek UUID acak | Tampilkan error upload & izinkan retry per file |

### 3. Standar Format Error API
```json
{
  "error": {
    "code": "INSUFFICIENT_STOCK",
    "message": "Stok Tas Kanvas Senja tersisa 1 buah.",
    "details": { "productId": "...", "available": 1 }
  }
}
```
