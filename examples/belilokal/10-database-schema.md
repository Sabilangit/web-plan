# 10 — Database Schema (Struktur Data)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Data disimpan:** Akun pengguna (`CUSTOMER`, `STAFF`, `ADMIN`), kategori & katalog produk, foto produk, pesanan & item pesanan (snapshot harga saat dibeli), transaksi pembayaran, serta riwayat audit perubahan sensitif.
- **Aturan penting:** Jika harga produk berubah di kemudian hari, harga pada pesanan lama **tidak boleh ikut berubah**. Data pesanan dan audit log tidak boleh dihapus permanen.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram Relasi Entitas (ERD — Mermaid)
```mermaid
erDiagram
    USERS ||--o{ ORDERS : places
    USERS ||--o{ AUDIT_LOGS : performs
    CATEGORIES ||--o{ PRODUCTS : groups
    PRODUCTS ||--o{ PRODUCT_IMAGES : has
    PRODUCTS ||--o{ ORDER_ITEMS : referenced_in
    ORDERS ||--|{ ORDER_ITEMS : contains
    ORDERS ||--|| PAYMENTS : paid_by
```

### 2. Daftar Tabel & Field

#### Tabel: `users`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `name` | `varchar(80)` | `NOT NULL` | Nama lengkap |
| `email` | `varchar(255)` | `UNIQUE, NOT NULL` | Email login (lowercase) |
| `password_hash` | `text` | `NOT NULL` | Hash bcrypt |
| `role` | `enum(CUSTOMER, STAFF, ADMIN)` | `NOT NULL, DEFAULT CUSTOMER` | Hak akses RBAC |
| `is_active` | `boolean` | `NOT NULL, DEFAULT true` | Nonaktifkan akun Staff tanpa hapus riwayat |
| `created_at` | `timestamp` | `NOT NULL` | Waktu daftar |

#### Tabel: `password_reset_tokens`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `user_id` | `uuid` | `FK -> users.id (CASCADE)` | Pemilik akun |
| `token_hash` | `varchar(64)` | `UNIQUE, NOT NULL` | SHA-256 hash token (jangan simpan plaintext) |
| `expires_at` | `timestamp` | `NOT NULL` | Berlaku 30 menit |
| `used_at` | `timestamp` | `NULL` | Diisi saat dipakai (single-use) |

#### Tabel: `categories` & `products` & `product_images`
- **`categories`:** `id (uuid PK)`, `name (varchar 60)`, `slug (varchar 80 UNIQUE)`.
- **`products`:**
  | Kolom | Tipe | Constraint | Keterangan |
  |---|---|---|---|
  | `id` | `uuid` | `PK` | Identifier unik |
  | `category_id` | `uuid` | `FK -> categories.id` | Kategori |
  | `name` | `varchar(120)` | `NOT NULL` | Nama produk |
  | `slug` | `varchar(140)` | `UNIQUE, NOT NULL` | URL SEO-friendly |
  | `description` | `text` | `NOT NULL` | Deskripsi bahan & dimensi |
  | `price_idr` | `integer` | `NOT NULL, CHECK (price_idr > 0)` | Harga dalam Rupiah bulat |
  | `stock` | `integer` | `NOT NULL, CHECK (stock >= 0)` | Stok tersedia (anti minus di level DB) |
  | `is_active` | `boolean` | `NOT NULL, DEFAULT true` | Soft-hide tanpa merusak riwayat order |
  | `updated_at` | `timestamp` | `NOT NULL` | Terakhir diubah |
- **`product_images`:** `id (uuid PK)`, `product_id (FK CASCADE)`, `url (text)`, `sort_order (int)`.

#### Tabel: `orders` & `order_items`
- **`orders`:**
  | Kolom | Tipe | Constraint | Keterangan |
  |---|---|---|---|
  | `id` | `uuid` | `PK` | Identifier unik |
  | `order_number` | `varchar(24)` | `UNIQUE, NOT NULL` | Format `BL-YYYYMMDD-XXXX` |
  | `user_id` | `uuid` | `FK -> users.id` | Pembeli (`CUSTOMER`) |
  | `status` | `enum(PENDING_PAYMENT, PAID, PACKING, SHIPPED, COMPLETED, EXPIRED, CANCELLED, REFUNDED)` | `NOT NULL` | State machine pesanan |
  | `subtotal_idr` | `integer` | `NOT NULL` | Total item |
  | `shipping_cost_idr` | `integer` | `NOT NULL` | Ongkir flat zona |
  | `grand_total_idr` | `integer` | `NOT NULL` | Total tagihan final |
  | `shipping_zone` | `enum(JABODETABEK, JAWA_BALI, LUAR_JAWA)` | `NOT NULL` | Zona pengiriman |
  | `shipping_address_json` | `jsonb` | `NOT NULL` | Snapshot nama, telepon, alamat, kota, kode pos |
  | `courier_name` | `varchar(40)` | `NULL` | Diisi Staff saat `SHIPPED` |
  | `tracking_number` | `varchar(80)` | `NULL` | Nomor resi pengiriman |
  | `expires_at` | `timestamp` | `NOT NULL` | Batas bayar 24 jam |
  | `created_at` | `timestamp` | `NOT NULL` | Waktu checkout |
- **`order_items`:** `id (uuid PK)`, `order_id (FK CASCADE)`, `product_id (FK)`, `product_name_snapshot (varchar 120)`, `unit_price_idr (integer)`, `qty (integer, CHECK > 0)`.

#### Tabel: `payments`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `order_id` | `uuid` | `UNIQUE, FK -> orders.id` | 1 order = 1 record pembayaran aktif |
| `provider` | `varchar(30)` | `NOT NULL, DEFAULT 'MIDTRANS'` | Gateway |
| `snap_token` | `text` | `NULL` | Token Snap untuk lanjutkan bayar |
| `provider_tx_id` | `varchar(120)` | `UNIQUE, NULL` | Transaction ID Midtrans (idempotency) |
| `payment_type` | `varchar(40)` | `NULL` | `qris`, `bank_transfer`, dll. |
| `transaction_status` | `varchar(40)` | `NOT NULL` | Status terakhir dari webhook |
| `paid_at` | `timestamp` | `NULL` | Waktu pelunasan terverifikasi |
| `raw_webhook_json` | `jsonb` | `NULL` | Payload webhook terakhir (tanpa secret) |

#### Tabel: `audit_logs` (Immutable — Append-Only)
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `actor_id` | `uuid` | `FK -> users.id, NULL` | User pelaku (`NULL` jika aksi sistem/webhook) |
| `action` | `varchar(60)` | `NOT NULL` | Contoh: `PRODUCT_PRICE_UPDATED`, `ORDER_SHIPPED`, `STAFF_DEACTIVATED` |
| `entity_type` | `varchar(40)` | `NOT NULL` | `product`, `order`, `user` |
| `entity_id` | `uuid` | `NOT NULL` | ID entitas terdampak |
| `before_json` | `jsonb` | `NULL` | Nilai sebelum perubahan |
| `after_json` | `jsonb` | `NULL` | Nilai sesudah perubahan |
| `created_at` | `timestamp` | `NOT NULL` | Waktu kejadian |

### 3. Transaksi Atomik & Index Wajib
- **Pengurangan Stok Atomik:** Saat checkout, jalankan di dalam `prisma.$transaction`:
  `UPDATE products SET stock = stock - $qty WHERE id = $productId AND is_active = true AND stock >= $qty` — jika baris terpengaruh `0`, segera rollback seluruh transaksi.
- **Index Wajib:** `products(is_active, category_id)`, `orders(user_id, created_at DESC)`, `orders(status, expires_at)`, `audit_logs(created_at DESC, entity_type)`.
