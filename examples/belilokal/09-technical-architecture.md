# 09 — Technical Architecture (Arsitektur & Pemilihan Stack)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Bentuk aplikasi:** `[x]` Marketplace/e-commerce (single-store)
- **Skala 6–12 bulan:** `[x]` Publik menengah (500–5.000 pengunjung/bulan, 100–500 transaksi/bulan)
- **Integrasi eksternal:** `[x]` Payment gateway (Midtrans Snap), `[x]` Email transaksional (Resend), `[x]` Penyimpanan gambar cloud (Cloudflare R2)
- **Batas anggaran:** Free tier untuk infrastruktur awal + biaya MDR standar Midtrans per transaksi sukses.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Perbandingan Opsi Stack
| Aspek | Opsi A — Next.js Fullstack + PostgreSQL + R2 (Rekomendasi) | Opsi B — Laravel Monolith + MySQL + S3 |
|---|---|---|
| Frontend & Backend | Next.js (App Router) + TypeScript + Tailwind CSS | Laravel + Blade/Inertia |
| Database & ORM | PostgreSQL (Neon/Supabase) + Prisma ORM (`$transaction`) | MySQL + Eloquent |
| Storage & Email | Cloudflare R2 (gratis 10GB, nol biaya egress) + Resend | AWS S3 + Mailgun |
| Rate Limiting | Upstash Redis (free tier) + `@upstash/ratelimit` | Laravel Cache/Redis |
| Hosting | Vercel (free/pro) | VPS terkelola (butuh maintenance server) |
| Kelebihan | Serverless, SEO storefront SSR bagus, kuat untuk AI Coding Agent, biaya awal sangat rendah | Ekosistem mature, admin panel cepat (Filament) |
| Kekurangan | Perlu perhatian khusus pada cold start & koneksi DB pooling | Perlu konfigurasi & maintenance VPS sendiri |

### 2. Arsitektur Disetujui (`[DISETUJUI]`)
- **Stack Final:** Next.js (App Router) + TypeScript + Tailwind CSS + Prisma ORM + PostgreSQL (Neon/Supabase dengan connection pooling) + Upstash Redis (rate limiting) + Midtrans Snap + Resend + Cloudflare R2 (`DEC-003`).

```mermaid
flowchart LR
    User[Browser Customer / Staff / Admin] --> Next[Next.js App + API Route Handlers]
    Next --> Redis[(Upstash Redis<br/>Rate Limit)]
    Next --> DB[(PostgreSQL<br/>Prisma Transactional)]
    Next --> R2[(Cloudflare R2<br/>Foto Produk)]
    Next --> Midtrans[Midtrans Snap API]
    Midtrans -->|Webhook HMAC-SHA512| Next
    Next --> Resend[Resend Email API]
```

### 3. Rencana Struktur Folder Kode
```text
src/
├── app/
│   ├── (store)/                  # Storefront publik & checkout
│   ├── (auth)/                   # Login, register, reset password
│   ├── ops/orders/               # Panel Staff & Admin
│   ├── admin/                    # Panel khusus Admin (products, staff, audit-logs)
│   └── api/
│       ├── auth/
│       ├── products/
│       ├── checkout/
│       ├── webhooks/midtrans/
│       ├── ops/
│       └── admin/
├── components/
└── lib/
    ├── auth.ts                   # Session cookie + RBAC guard
    ├── audit.ts                  # Helper pencatatan audit_logs
    ├── db.ts                     # Prisma client singleton
    ├── email.ts                  # Resend wrapper + retry
    ├── midtrans.ts               # Snap client + HMAC signature verifier
    ├── r2.ts                     # Presigned upload URL helper
    ├── ratelimit.ts              # Upstash rate limiter
    └── validators.ts             # Zod schemas
```

### 4. Daftar Environment Variables (NAMA SAJA — JANGAN ISI NILAI RAHASIA!)
| Nama Variabel | Fungsi | Wajib? |
|---|---|---|
| `DATABASE_URL` | Connection string PostgreSQL (pooled) | Ya |
| `DIRECT_URL` | Connection string PostgreSQL untuk migrasi Prisma | Ya |
| `SESSION_SECRET` | Secret signing cookie sesi (min 32 karakter acak) | Ya |
| `MIDTRANS_SERVER_KEY` | Kunci server Midtrans (API & verifikasi webhook) | Ya |
| `MIDTRANS_CLIENT_KEY` | Kunci publik Midtrans Snap frontend | Ya |
| `MIDTRANS_IS_PRODUCTION` | `false` untuk sandbox, `true` untuk produksi | Ya |
| `RESEND_API_KEY` | API key email transaksional Resend | Ya |
| `EMAIL_FROM` | Alamat pengirim resmi (misal `pesanan@domainkamu.id`) | Ya |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_PUBLIC_URL` | Konfigurasi penyimpanan foto Cloudflare R2 | Ya |
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | Rate limiting endpoint kritis | Ya |
| `CRON_SECRET` | Secret otorisasi job kadaluarsa pesanan otomatis | Ya |
