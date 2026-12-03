# 13 — Project Roadmap (Rencana Pengerjaan)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Target waktu:** `[x]` 1–3 bulan (target 6–8 minggu sampai siap transaksi nyata)
- **Cara eksekusi:** `[x]` Dikerjakan sendiri dibantu AI Coding Agent + uji sandbox sebelum go-live
- **Target versi pertama:** `[x]` V1 e-commerce single-store end-to-end

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Urutan Fase & Milestone (Build Order)
| Fase | Lingkup Pekerjaan | Ketergantungan | Definisi Selesai (DoD) |
|---|---|---|---|
| **Fase 0 — Foundation & Schema** | Init Next.js + Tailwind tokens (`08`), Prisma schema 8 tabel + constraint `CHECK (stock >= 0)` (`10`), helper auth/RBAC, rate limiter Upstash, dan helper audit log (`12`) | `17-coding-handoff.md` disetujui | Migrasi DB sukses, seed 1 akun `ADMIN` & 5 produk sampel berjalan |
| **Fase 1 — Auth, Katalog & Admin Produk** | `/register`, `/login`, reset password, katalog publik (`/`, `/products`, `/products/[slug]`), serta `/admin/products` + presigned upload R2 (`FEAT-01`, `FEAT-02`, bagian `FEAT-06`) | Fase 0 | Admin bisa tambah produk + upload foto; Guest bisa cari & lihat katalog |
| **Fase 2 — Keranjang, Checkout Atomik & Midtrans** | `/cart`, `/checkout`, transaksi stok atomik, Midtrans Snap Sandbox, `/api/webhooks/midtrans` (HMAC + idempotency), `/orders/[orderNumber]`, cron expire order (`FEAT-03`, `FEAT-04`) | Fase 1 | Uji bayar QRIS/VA di Sandbox sukses ubah status ke `PAID` otomatis & kirim email Resend |
| **Fase 3 — Panel Staff, Dashboard Admin & Audit Log** | `/ops/orders` (input resi + trigger email), `/admin` KPI, `/admin/staff`, `/admin/audit-logs` (`FEAT-05`, `FEAT-06`) | Fase 2 | Staff bisa input resi tapi ditolak (`403`) saat coba akses `/api/admin/*`; seluruh perubahan tercatat di `audit_logs` |
| **Fase 4 — Hardening, QA & Go-Live Checklist** | Uji paralel anti-overselling, uji manipulasi harga, uji webhook signature palsu, uji rate limit (`429`), cek responsive `360px` & `1440px`, verifikasi `AC-01`–`AC-10` | Fase 3 | Semua test `AC-01`–`AC-10` lulus di Staging/Sandbox sebelum switch ke produksi |

### 2. Risiko Keterlambatan & Mitigasi
| Risiko | Dampak | Mitigasi |
|---|---|---|
| Proses verifikasi legalitas akun produksi Midtrans memakan waktu | Tunda go-live pembayaran nyata | Daftar akun Midtrans produksi sejak Fase 1, sementara coding menggunakan Midtrans Sandbox |
| Bug race condition pada stok / webhook duplikat | Stok selisih atau email terkirim ganda | Terapkan conditional SQL update + unique `provider_tx_id` sejak Fase 2 dan uji eksplisit di Fase 4 |
