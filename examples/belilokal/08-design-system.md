# 08 — Design System (Token & Komponen UI)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Tema:** `[x]` Light mode bersih
- **Bentuk sudut:** `[x]` Campuran lembut (`6px` untuk input/button, `10px` untuk card/modal)
- **Tipografi:** `[x]` Serif editorial untuk judul storefront + Sans-serif bersih untuk harga, tombol, dan panel admin

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Color Tokens
| Token | Nilai Hex | Fungsi |
|---|---|---|
| `--bg-primary` | `#FAFAF9` | Latar utama storefront (Stone 50) |
| `--bg-surface` | `#FFFFFF` | Card produk, form checkout, tabel admin |
| `--text-primary` | `#1C1917` | Teks utama (Stone 900, kontras > 14:1) |
| `--text-muted` | `#57534E` | Kategori, keterangan ukuran, timestamp |
| `--border-default` | `#E7E5E4` | Garis pemisah & border tabel |
| `--brand-primary` | `#3F6212` | Primary CTA — Tambah Keranjang / Bayar (Olive 800, kontras > 6.5:1) |
| `--brand-hover` | `#365314` | Hover Primary CTA |
| `--accent-warm` | `#C2410C` | Badge "Stok Menipis" / highlight kategori |
| `--status-pending` | `#B45309` | Status `PENDING_PAYMENT` |
| `--status-paid` | `#0369A1` | Status `PAID` / `PACKING` |
| `--status-shipped` | `#15803D` | Status `SHIPPED` / `COMPLETED` |
| `--status-danger` | `#B91C1C` | Status `CANCELLED` / `EXPIRED` / error |

### 2. Typography Scale
- **Font Display (Storefront H1–H2):** `Instrument Serif`, `Georgia`, `serif`
- **Font UI & Body:** `Inter`, `system-ui`, `sans-serif`
- **Angka Harga:** wajib gunakan `font-variant-numeric: tabular-nums` agar daftar harga dan tabel omzet sejajar rapi.

### 3. Komponen E-Commerce Kunci & Aksesibilitas
- **Product Card:** Rasio gambar `4:5` (`object-cover`), nama produk maks 2 baris, harga tegas (`Rp ...`), tanpa tombol menumpuk di atas foto.
- **Sticky Checkout Summary (Mobile):** Di halaman `/cart` dan `/checkout`, total harga dan tombol aksi utama selalu mudah dijangkau ibu jari (`min-height: 48px`).
- **Aksesibilitas:** WCAG 2.2 AA — kontras >= `4.5:1`, semua ikon tombol (keranjang, hapus, tutup modal) wajib memiliki `aria-label`.
