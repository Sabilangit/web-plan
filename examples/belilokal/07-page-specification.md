# 07 — Page Specification (Sitemap & Daftar Halaman)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Storefront:** Home, Katalog Produk, Detail Produk, Keranjang, Checkout, Daftar Pesanan, Detail & Invoice Pesanan, Akun.
- **Panel Operasional:** Login, `/ops/orders` (Staff & Admin), `/admin` (ringkasan omzet), `/admin/products`, `/admin/staff`, `/admin/audit-logs`.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Sitemap & Matriks Route
| Route | Nama Halaman | Akses / Role | Tujuan Utama | Fitur Terkait |
|---|---|---|---|---|
| `/` | Home Storefront | Publik | Hero koleksi unggulan, kategori utama, 8 produk pilihan | `FEAT-01` |
| `/products` | Katalog Produk | Publik | Pencarian, filter kategori, urutan harga/terbaru | `FEAT-01` |
| `/products/[slug]` | Detail Produk | Publik | Galeri foto, deskripsi bahan/ukuran, stok, tombol Tambah ke Keranjang | `FEAT-01` |
| `/cart` | Keranjang | Publik / `CUSTOMER` | Ubah jumlah, hapus item, cek estimasi subtotal, tombol Checkout | `FEAT-03` |
| `/checkout` | Checkout | `CUSTOMER` | Form alamat, pilih zona ongkir, ringkasan biaya final, tombol Bayar Midtrans | `FEAT-03`, `FEAT-04` |
| `/orders` & `/orders/[orderNumber]` | Pesanan & Invoice | `CUSTOMER` (pemilik) | Lacak status, nomor resi, tombol lanjutkan bayar (jika `PENDING_PAYMENT`), cetak invoice | `FEAT-04` |
| `/login`, `/register`, `/forgot-password`, `/reset-password` | Halaman Akun | Guest | Autentikasi & pemulihan akun | `FEAT-02` |
| `/ops/orders` & `/ops/orders/[id]` | Panel Pesanan | `STAFF`, `ADMIN` | Filter status pesanan, cetak label alamat, ubah ke `PACKING`/`SHIPPED` + input resi | `FEAT-05` |
| `/admin` | Dashboard Admin | `ADMIN` | KPI omzet bulan ini, jumlah pesanan `PAID`, produk stok menipis (`<= 3`) | `FEAT-06` |
| `/admin/products` | Kelola Produk | `ADMIN` | Tambah/edit/nonaktifkan produk, upload foto R2, atur stok & harga | `FEAT-06` |
| `/admin/staff` | Kelola Akun Staff | `ADMIN` | Buat & nonaktifkan akun `STAFF` | `FEAT-02`, `FEAT-06` |
| `/admin/audit-logs` | Audit Log | `ADMIN` | Riwayat kronologis perubahan harga, stok, status pesanan & role | `FEAT-06` |

### 2. Struktur Navigasi
- **Storefront:** Topbar minimalis (Wordmark `BeliLokal`, `Katalog`, ikon Pencarian, ikon Keranjang + badge angka, menu Akun/Masuk).
- **Panel Ops/Admin:** Sidebar kiri tetap di desktop (collapsible drawer di mobile). Menu yang tampil otomatis disaring sesuai role (`STAFF` hanya melihat `Pesanan` & `Cek Stok`).
