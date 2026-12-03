# 02 — Product Requirements (Kebutuhan Produk)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna

### 1. Jenis pengguna (Role)
| Jenis pengguna | Apa yang boleh dilakukan? | Data yang boleh dilihat? |
|---|---|---|
| Guest (Pengunjung) | Lihat katalog, detail produk, cari & filter kategori, tambah ke keranjang sementara | Katalog produk publik (produk berstatus aktif) |
| `CUSTOMER` | Semua aksi Guest + checkout, bayar online, lihat riwayat & status pesanan, lacak nomor resi | Data profil & pesanan miliknya sendiri saja |
| `STAFF` (Gudang/CS) | Lihat pesanan masuk, ubah status (`PAID` → `PACKING` → `SHIPPED`), input kurir & nomor resi | Daftar pesanan, alamat pengiriman, stok produk (tidak bisa ubah harga/hapus produk atau buka laporan omzet/audit log) |
| `ADMIN` (Pemilik) | Akses penuh: kelola produk/harga/stok/foto, kelola akun `STAFF`, lihat laporan penjualan & `audit_logs`, proses pembatalan/refund manual | Seluruh data toko |

### 2. Fitur yang dibutuhkan
- **Akun & akses:** `[x]` Login email+password, `[x]` Registrasi `CUSTOMER`, `[x]` Reset password, `[x]` RBAC 3 role.
- **Transaksi & pembayaran:** `[x]` Keranjang, `[x]` Checkout, `[x]` Pembayaran online (Midtrans Snap QRIS/VA), `[x]` Invoice ringkas, `[x]` Status pesanan & resi.
- **Operasional & laporan:** `[x]` Manajemen katalog & stok, `[x]` Upload foto produk, `[x]` Ringkasan omzet/pesanan, `[x]` Audit log aksi sensitif, `[x]` Email notifikasi status pesanan.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Daftar Kebutuhan Fungsional & Prioritas
| ID | Nama Fitur | Role Terkait | Prioritas | Ringkasan Perilaku |
|---|---|---|---|---|
| `REQ-01` | Katalog & Pencarian Produk | Guest, Semua | `MUST` | Daftar produk aktif, filter kategori, cari nama, tampilkan stok & harga `Rp` |
| `REQ-02` | Autentikasi & RBAC | Semua | `MUST` | Register/login `CUSTOMER`, login `STAFF`/`ADMIN`, reset password via email, proteksi sesi |
| `REQ-03` | Keranjang & Checkout | `CUSTOMER` | `MUST` | Tambah/ubah qty (maksimal stok tersedia), isi alamat & pilih zona ongkir flat, hitung total di server |
| `REQ-04` | Pembayaran Online & Webhook | `CUSTOMER`, Sistem | `MUST` | Buat transaksi Midtrans Snap, verifikasi webhook signature + idempotency, potong stok atomik, kadaluarsa otomatis 24 jam |
| `REQ-05` | Pelacakan Pesanan & Invoice | `CUSTOMER` | `MUST` | Lihat riwayat pesanan, status real-time, nomor resi, dan halaman ringkasan invoice cetak |
| `REQ-06` | Panel Pemenuhan Pesanan | `STAFF`, `ADMIN` | `MUST` | Filter pesanan `PAID`/`PACKING`, cetak label pengiriman, input nama kurir + nomor resi → trigger email ke pembeli |
| `REQ-07` | Manajemen Katalog & Foto | `ADMIN` | `MUST` | Tambah/ubah/nonaktifkan produk, atur harga & stok, upload maks 4 foto per produk ke R2 |
| `REQ-08` | Dashboard Omzet, Staff & Audit Log | `ADMIN` | `MUST` | Ringkasan omzet bulanan, tambah/nonaktifkan akun `STAFF`, lihat log perubahan harga/stok/status |
| `REQ-09` | Wishlist Produk | `CUSTOMER` | `SHOULD` | Simpan produk favorit untuk dibeli nanti |
| `REQ-10` | Kode Voucher Diskon | `ADMIN`, `CUSTOMER` | `NOT NOW` | Ditunda ke V2 |

### 2. Kebutuhan Non-Fungsional (NFR)
- **Konsistensi Transaksi:** Stok tidak boleh bernilai negatif dalam kondisi 2 transaksi paralel pada item terakhir.
- **Performa:** Halaman katalog & detail produk terbuka < 2 detik di jaringan 4G (gambar teroptimasi WebP).
- **Mata Uang & Format:** IDR (`Rp 125.000`, integer tanpa koma desimal untuk mencegah error floating-point).
