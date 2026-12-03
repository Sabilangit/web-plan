# 15 — Decision Log (Catatan Keputusan)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

| ID | Tanggal | Topik | Keputusan Final | Alasan Singkat | Dokumen Terdampak | Disetujui Oleh |
|---|---|---|---|---|---|---|
| `DEC-001` | 2026-12-03 | Tier & Scope Ongkir | Pilih Tier `Full`; V1 pakai ongkir flat 3 zona (tanpa integrasi API cek ongkir live) | Fokus menuntaskan pembayaran otomatis & stok akurat dulu tanpa menambah ketergantungan API kurir | `01-project-brief.md`, `05-feature-specification.md` | Pengguna |
| `DEC-002` | 2026-12-03 | Arah Visual | Opsi A — Artisan Gallery Store (`#FAFAF9` + Olive `#3F6212`) | Menonjolkan foto produk kerajinan & menaikkan rasa percaya pembeli | `06-visual-direction.md`, `08-design-system.md` | Pengguna |
| `DEC-003` | 2026-12-03 | Tech Stack & Integrasi | Next.js + Prisma + PostgreSQL + Midtrans Snap + Resend + Cloudflare R2 + Upstash Redis | Biaya tetap awal sangat rendah, kuat di transaksi ACID & rate limiting | `09-technical-architecture.md`, `11-api-specification.md` | Pengguna |
| `DEC-004` | 2026-12-03 | Strategi Stok | Reservasi stok saat checkout (`PENDING_PAYMENT`) dengan expiry 24 jam + rollback otomatis | Mencegah dua pembeli membayar item terakhir secara bersamaan | `04-user-flow.md`, `10-database-schema.md` | Pengguna |
