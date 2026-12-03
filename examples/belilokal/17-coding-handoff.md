# 17 — Coding Handoff Brief (Paket Siap Serah ke AI Coding Agent)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## 1. Instruksi untuk AI Coding Agent
1. Baca dokumen ini secara menyeluruh sebelum menulis file kode pertama.
2. Gunakan dokumen `01`–`16` di folder yang sama sebagai sumber kebenaran detail untuk skema DB, kontrak API/webhook, RBAC, dan skenario uji.
3. **Kerjakan bertahap sesuai Urutan Build (`Fase 0` → `Fase 4` di Bagian 7)** — jangan membangun semua fase sekaligus tanpa verifikasi.
4. **Dilarang menambah fitur di luar Scope Lock (`MUST`)** seperti voucher diskon, multi-vendor, atau cek ongkir API live.
5. **Keamanan transaksi adalah prioritas nomor satu:** harga wajib dihitung di server, stok wajib berkurang secara atomik, webhook Midtrans wajib lolos verifikasi HMAC-SHA512 + idempotency, dan RBAC wajib ditegakkan di setiap API route handler.

---

## 2. Ringkasan Proyek
- **Nama Proyek:** BeliLokal
- **Tier Proyek:** `Full`
- **Ringkasan:** E-commerce single-store produk kerajinan lokal dengan pembayaran online otomatis (Midtrans Snap QRIS/VA), proteksi stok atomik, email notifikasi resi (Resend), penyimpanan foto (Cloudflare R2), rate limiting (Upstash Redis), dan panel operasional RBAC (`CUSTOMER`, `STAFF`, `ADMIN`) + immutable audit log.
- **Target Pengguna:** Pembeli mobile-first (`CUSTOMER`), tim gudang/CS (`STAFF`), dan pemilik toko (`ADMIN`).

---

## 3. Ruang Lingkup Versi Pertama (Scope Lock)
### Wajib Dibangun (`MUST`)
- `FEAT-01`: Katalog produk publik (pencarian, filter kategori, detail produk, badge habis).
- `FEAT-02`: Autentikasi + reset password (token hash single-use 30 menit) + RBAC 3 role.
- `FEAT-03`: Keranjang & checkout atomik (ongkir flat 3 zona, kalkulasi harga server-side, reservasi stok).
- `FEAT-04`: Midtrans Snap + webhook terverifikasi HMAC-SHA512 & idempoten + cron expire 24 jam + halaman pesanan/invoice.
- `FEAT-05`: Panel operasional `/ops/orders` (`STAFF` & `ADMIN`) untuk proses `PACKING` → `SHIPPED` + input resi + email notifikasi.
- `FEAT-06`: Panel `/admin` (`ADMIN` saja) untuk CRUD produk + upload foto presigned R2, kelola akun `STAFF`, KPI omzet, dan `audit_logs`.

### Sengaja Ditunda (`NOT NOW` — JANGAN DIBANGUN)
- Multi-vendor marketplace, kode voucher/diskon, integrasi ongkir live multi-kurir, wishlist, ulasan produk bergambar.

---

## 4. Peta Halaman & Alur Inti
- **Storefront:** `/`, `/products`, `/products/[slug]`, `/cart`, `/checkout`, `/orders`, `/orders/[orderNumber]`.
- **Auth:** `/login`, `/register`, `/forgot-password`, `/reset-password`.
- **Operasional & Admin:** `/ops/orders`, `/ops/orders/[id]`, `/admin`, `/admin/products`, `/admin/staff`, `/admin/audit-logs`.
- **State Machine Pesanan:** `PENDING_PAYMENT` → `PAID` → `PACKING` → `SHIPPED` → `COMPLETED` (cabang: `EXPIRED` / `CANCELLED` mengembalikan stok; `REFUNDED` khusus `ADMIN`). Detail di `04-user-flow.md` & `07-page-specification.md`.

---

## 5. Arahan Visual, Design System & Anti-Patterns
- **Konsep:** *Artisan Gallery Store* — Latar `#FAFAF9`, Surface `#FFFFFF`, Teks `#1C1917`, Primary CTA Olive `#3F6212`, Aksen hangat `#C2410C` (`08-design-system.md`).
- **Tipografi:** Display `Instrument Serif` (storefront H1–H2), UI/Admin/Angka `Inter` dengan `tabular-nums`.
- **Anti-Patterns (Larangan Keras):** Tidak ada popup promo mengganggu, tidak ada countdown palsu, tidak ada gradient neon, rasio foto produk seragam `4:5`.

---

## 6. Arsitektur Teknis, Data, API & Keamanan
- **Tech Stack:** Next.js (App Router) + TypeScript + Tailwind CSS + Prisma ORM + PostgreSQL + Zod + `bcryptjs` + Midtrans Snap + Resend + Cloudflare R2 + Upstash Redis (`09-technical-architecture.md`).
- **Entitas Database (8 tabel):** `users`, `password_reset_tokens`, `categories`, `products` (`CHECK stock >= 0`), `product_images`, `orders`, `order_items` (snapshot harga), `payments` (`UNIQUE provider_tx_id`), `audit_logs` (immutable) (`10-database-schema.md`).
- **Kontrak API & Webhook:** 15 grup endpoint + 4 integrasi eksternal (`11-api-specification.md`).
- **Keamanan Wajib:** RBAC server-side (`STAFF` dilarang `403` ke `/api/admin/*`), verifikasi HMAC-SHA512 `timingSafeEqual` di webhook Midtrans, rate limiting Upstash (`429`), presigned R2 max 3MB `jpeg/png/webp` (`12-security-specification.md`).
- **Environment Variables (nama saja):** `DATABASE_URL`, `DIRECT_URL`, `SESSION_SECRET`, `MIDTRANS_SERVER_KEY`, `MIDTRANS_CLIENT_KEY`, `MIDTRANS_IS_PRODUCTION`, `RESEND_API_KEY`, `EMAIL_FROM`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_PUBLIC_URL`, `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN`, `CRON_SECRET`.

---

## 7. Urutan Implementasi (Build Order)
1. **Fase 0 — Foundation & Schema:** Init Next.js, token UI (`08`), Prisma schema & migrasi (`10`), auth/RBAC/audit/ratelimit helpers (`12`), seed data awal.
2. **Fase 1 — Auth, Katalog & Admin Produk:** Autentikasi + reset password, katalog publik, CRUD produk + upload foto R2 (`FEAT-01`, `FEAT-02`, sebagian `FEAT-06`).
3. **Fase 2 — Checkout Atomik, Midtrans & Webhook:** Keranjang, checkout server-side pricing + stok atomik, Midtrans Snap Sandbox, webhook HMAC + idempotency, email konfirmasi, cron expiry (`FEAT-03`, `FEAT-04`).
4. **Fase 3 — Panel Staff, Dashboard Admin & Audit Log:** `/ops/orders` + input resi + email resi, `/admin` KPI, kelola `STAFF`, `/admin/audit-logs` (`FEAT-05`, `FEAT-06`).
5. **Fase 4 — Hardening & QA:** Verifikasi seluruh `AC-01`–`AC-10` di `14-acceptance-criteria.md` (termasuk uji paralel anti-overselling, anti price-tampering, signature palsu, dan rate limiting `429`).

---

## 8. Daftar Keputusan Kunci & Risiko
- **Keputusan Terkunci:** `DEC-001` (Tier Full + ongkir flat V1), `DEC-002` (Artisan Gallery Store), `DEC-003` (Next.js + Postgres + Midtrans + Resend + R2 + Upstash), `DEC-004` (Reservasi stok 24 jam).
- **Risiko Utama:** Pastikan seluruh uji pembayaran dijalankan di Midtrans Sandbox dulu sebelum mengubah `MIDTRANS_IS_PRODUCTION=true`.

---

## 9. Prompt Siap Pakai untuk AI Coding Agent

```markdown
Baca `docs/planning/17-coding-handoff.md` terlebih dahulu sebagai panduan utama pembangunan e-commerce BeliLokal (Tier Full).
Gunakan dokumen `01`–`16` di folder yang sama sebagai referensi detail untuk Prisma schema, state machine order, kontrak webhook Midtrans, RBAC, rate limiting, dan skenario `AC-01`–`AC-10`.
Mulai dari Fase 0 (Foundation & Schema) saja dulu. Jangan lanjut ke Fase 1 sebelum migrasi database, seed data, dan helper keamanan dasar terverifikasi berjalan tanpa error.
```
