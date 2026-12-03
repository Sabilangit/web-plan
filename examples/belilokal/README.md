# Contoh Proyek Terisi: BeliLokal (Tier `Full` — Fiktif)

Folder ini adalah **contoh nyata studi kasus Tier `Full`** untuk web app **e-commerce produk kerajinan & kreatif lokal** dengan **seluruh 17 dokumen terisi lengkap**.

Studi kasus ini dirancang khusus untuk memperlihatkan kekuatan dokumen teknis tingkat lanjut:
- **RBAC 3 Role (`CUSTOMER`, `STAFF`, `ADMIN`)** dengan pemisahan hak akses ketat.
- **Transaksi & Stok Atomik** untuk mencegah *overselling* dan manipulasi harga (*price tampering*).
- **Payment Gateway & Webhook** (Midtrans Snap — QRIS & Virtual Account) lengkap dengan verifikasi signature dan *idempotency*.
- **Rate Limiting, Audit Log, & Email Transaksional** di [11-api-specification.md](11-api-specification.md) dan [12-security-specification.md](12-security-specification.md).

## Ide Awal Pengguna (Bahasa Sehari-hari)
> *"Saya ingin membangun toko online produk kerajinan lokal (tas kanvas, keramik, dekorasi kayu). Pembeli bisa pilih produk, masukkan keranjang, bayar otomatis pakai QRIS/VA tanpa kirim bukti transfer manual, lalu dapat email update resi. Tim gudang bisa proses pengiriman tanpa bisa mengubah harga, dan saya sebagai pemilik bisa atur katalog serta melihat riwayat perubahan penting."*

## Perbandingan 3 Contoh di Repository Ini
- **Tier `Lite` (8 dokumen aktif):** [examples/kopi-senja/](../kopi-senja/README.md) — Landing page statis + CTA WhatsApp.
- **Tier `Standard` (16–17 dokumen):** [examples/kelaskita/](../kelaskita/README.md) — Web app manajemen tugas tanpa pembayaran.
- **Tier `Full` (17 dokumen penuh + integrasi kompleks):** Folder ini (**BeliLokal**). Mulai dari [17-coding-handoff.md](17-coding-handoff.md) untuk melihat paket final siap serah ke AI Coding Agent.
