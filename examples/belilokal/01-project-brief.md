# 01 — Project Brief (Formulir Ide Proyek)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna

### 1. Nama sementara & Tier proyek
- **Nama website/app:** BeliLokal
- **Tier Proyek:** `[x]` `Full` — E-commerce dengan pembayaran online, webhook, RBAC 3 role, dan integrasi eksternal

### 2. Ceritakan ide dalam bahasa sendiri
> "Saya ingin membuat toko online untuk brand kerajinan lokal (tas kanvas, keramik, dekorasi kayu). Sekarang pesanan masih lewat chat WhatsApp dan cek mutasi bank manual, jadi sering salah hitung stok dan telat kirim resi. Saya mau pembeli bisa belanja langsung, bayar otomatis lewat QRIS atau Virtual Account, tim gudang/CS bisa update resi tanpa akses ubah harga, dan saya bisa pantau stok, omzet, serta riwayat perubahan penting."

### 3. Website ini dibuat untuk apa?
- `[x]` Menjual produk atau jasa
- `[x]` Mengelola data dan administrasi (stok, pesanan, resi)

### 4. Masalah yang ingin diselesaikan
- `[x]` Proses masih manual (cek bukti transfer satu per satu)
- `[x]` Data tersebar di banyak tempat (stok di spreadsheet, pesanan di chat)
- `[x]` Risiko *overselling* saat produk stok terbatas dibeli bersamaan

### 5. Platform utama
- `[x]` Semua perangkat — Mobile-first untuk pembeli (`CUSTOMER`), Desktop-friendly untuk panel operasional (`STAFF` & `ADMIN`)

### 6. Target rilis & batasan proyek
- **Target rilis:** `[x]` Produk siap digunakan pengguna nyata (V1 E-Commerce single-store)
- **Target waktu:** 6–8 minggu
- **Anggaran layanan bulanan:** Free tier + bayar per transaksi payment gateway (tanpa biaya tetap besar di awal)
- **Tim:** 1 pemilik bisnis + AI Coding Agent (dibantu review teknis sebelum go-live pembayaran)
- **Di luar cakupan versi 1:** Multi-vendor marketplace (banyak penjual), sistem voucher/flash sale bertingkat, integrasi otomatis hitung ongkir semua kurir (V1 pakai tarif ongkir flat per zona), aplikasi mobile native

### 7. Ukuran keberhasilan
Pembeli dapat checkout dan menyelesaikan pembayaran QRIS/VA secara otomatis dalam < 3 menit, status pesanan berpindah ke `PAID` otomatis via webhook tanpa cek manual, dan nol kejadian stok minus dalam uji transaksi serentak.

---

## Bagian B — Output Spesifikasi (Diisi AI)

- **Ringkasan Eksekutif:** BeliLokal adalah platform e-commerce *direct-to-consumer* (single-store) untuk produk kerajinan lokal yang mengotomatiskan katalog, keranjang, checkout dengan proteksi stok atomik, pembayaran online (QRIS/VA via Midtrans), notifikasi email resi, serta panel operasional berbasis RBAC (`CUSTOMER`, `STAFF`, `ADMIN`) dengan audit log. `[DISETUJUI]`
- **Tier Proyek Disepakati:** `Full` — Membutuhkan transaksi finansial, integrasi webhook payment gateway, email transaksional, object storage, RBAC ketat, rate limiting, dan audit log. `[DISETUJUI]`
- **In-Scope (Versi 1):**
  - Katalog produk publik (pencarian, filter kategori, varian/stok real-time).
  - Autentikasi aman + RBAC 3 role (`CUSTOMER`, `STAFF`, `ADMIN`).
  - Keranjang belanja, checkout dengan ongkir flat per zona, dan pembayaran otomatis via Midtrans Snap (QRIS & VA).
  - Webhook pembayaran terverifikasi (signature + idempotency) dengan pemotongan stok atomik.
  - Panel Staff (proses pesanan, input nomor resi) dan Panel Admin (CRUD produk, upload foto ke R2, kelola akun Staff, ringkasan omzet, audit log).
  - Email transaksional otomatis saat pesanan lunas dan saat pesanan dikirim.
- **Out-of-Scope (Ditunda):** Multi-vendor, integrasi API cek ongkir live multi-kurir, voucher/loyalty point, ulasan produk bergambar.
