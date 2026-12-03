# 03 — User Personas (Profil Pengguna)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Pengguna utama:** Pembeli produk kerajinan lokal (usia 22–40 tahun, dominan HP), Staff gudang/CS (laptop/tablet), Pemilik toko (laptop & HP).
- **Sumber bukti:** `[x]` Pengalaman operasional toko saat ini (`[FAKTA]`) + `[x]` Dugaan alur checkout baru (`[ASUMSI]`).

---

## Bagian B — Output Spesifikasi (Diisi AI)

### Matriks Persona
| Persona | Role | Perangkat Utama | Tujuan Utama | Pain Points | Implikasi ke UX/UI | Sumber |
|---|---|---|---|---|---|---|
| **Sinta (27 th)** | `CUSTOMER` | HP (Instagram/TikTok link) | Melihat foto detail kerajinan, cek ongkir jelas di awal, bayar QRIS tanpa drama | Sering batal beli kalau form alamat terlalu ribet atau total biaya baru muncul di akhir | Ringkasan harga + ongkir transparan sebelum bayar; checkout 1 halaman ringkas; tombol QRIS menonjol | `[FAKTA]` |
| **Bayu (23 th)** | `STAFF` | Laptop gudang | Memproses pesanan lunas (`PAID`), cetak alamat, input resi dengan cepat tanpa salah klik | Takut tidak sengaja mengubah harga produk atau menghapus data penting | Sidebar Staff hanya menampilkan menu **Pesanan** & **Cek Stok (read-only)**; aksi input resi 1 modal cepat | `[FAKTA]` |
| **Bu Ratna (38 th)** | `ADMIN` | Laptop & HP | Mengelola produk baru, memantau omzet bulanan, memastikan semua perubahan harga/stok terlacak | Pernah ada selisih stok tanpa tahu siapa yang mengubah | Dashboard KPI ringkas + menu **Audit Log** yang mencatat setiap perubahan sensitif beserta nama aktor | `[FAKTA]` |
