# 04 — User Flow (Alur Pengguna)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Model akses:** `[x]` Pengunjung bisa melihat katalog & mengisi keranjang tanpa login, tetapi wajib login sebelum checkout dan membayar.
- **Alur kunci:** Belanja → Checkout → Bayar Midtrans → Webhook update status `PAID` & kirim email → Staff proses packing & input resi → Email resi terkirim → Selesai.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram State Machine Pesanan & Pembayaran (Mermaid)
```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT: Checkout dibuat (stok di-reserve)
    PENDING_PAYMENT --> PAID: Webhook Midtrans (settlement/capture)
    PENDING_PAYMENT --> EXPIRED: Lewat 24 jam (stok dikembalikan)
    PENDING_PAYMENT --> CANCELLED: Dibatalkan customer/admin (stok dikembalikan)
    PAID --> PACKING: Staff mulai kemas
    PACKING --> SHIPPED: Staff input kurir + nomor resi (email terkirim)
    SHIPPED --> COMPLETED: Customer konfirmasi / otomatis +7 hari
    PAID --> REFUNDED: Admin proses refund manual (catat audit log)
```

### 2. Daftar Alur Kritis
- **`FLOW-01` — Belanja & Checkout Atomik (`CUSTOMER`):**
  1. Pengunjung memilih produk, memasukkan ke keranjang, lalu klik **Checkout**.
  2. Jika belum login, diarahkan ke `/login?next=/checkout` (isi keranjang lokal otomatis disinkronkan ke akun).
  3. Customer mengisi alamat pengiriman dan memilih zona ongkir (`Jabodetabek`, `Jawa-Bali`, `Luar Jawa`).
  4. Server menghitung subtotal + ongkir dari harga asli di database, melakukan penguncian & pemotongan stok atomik, membuat order berstatus `PENDING_PAYMENT`, lalu meminta token transaksi Midtrans Snap.
  5. Customer membayar lewat popup/halaman Midtrans (QRIS/VA).
- **`FLOW-02` — Konfirmasi Pembayaran via Webhook (Sistem):**
  1. Midtrans mengirim HTTP POST ke `/api/webhooks/midtrans`.
  2. Server memverifikasi `signature_key` (SHA-512), mengecek idempotency (jika order sudah `PAID`, balas `200 OK` tanpa proses ulang), lalu mengubah status order menjadi `PAID` dan memicu pengiriman email konfirmasi via Resend.
- **`FLOW-03` — Pemenuhan & Resi (`STAFF`):**
  1. Staff membuka `/ops/orders` terfilter `PAID`, mengubah status ke `PACKING`, lalu setelah dikirim memasukkan nama kurir & nomor resi.
  2. Status berubah ke `SHIPPED`, tercatat di `audit_logs`, dan email berisi nomor resi otomatis dikirim ke customer.

### 3. Matriks Kondisi Khusus (Edge Cases)
| Kondisi | Perilaku Sistem yang Diharapkan | Pesan / UI ke Pengguna |
|---|---|---|
| Stok habis tepat saat customer klik Bayar | Transaksi DB rollback; order tidak dibuat | *"Maaf, stok [Nama Produk] baru saja habis. Silakan sesuaikan jumlah di keranjang."* |
| Webhook Midtrans terkirim 2 kali (retry) | Cek idempotency pada `payments.provider_tx_id` & status order; abaikan duplikat, balas `200` | Tidak ada perubahan ganda atau email dobel |
| Customer tidak membayar dalam 24 jam | Webhook `expire` / cron job ubah status `EXPIRED` & kembalikan stok secara atomik | Status pesanan tampil *"Kedaluwarsa"* |
| Layanan email Resend sedang error saat webhook masuk | Status `PAID` tetap tersimpan sukses; error email dicatat untuk retry | Pembayaran tetap aman, tidak menggagalkan webhook |
