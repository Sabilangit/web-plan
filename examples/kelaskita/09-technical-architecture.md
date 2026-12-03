# 09 — Technical Architecture (Arsitektur & Pemilihan Stack)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Bentuk aplikasi:** `[x]` Web app dengan login & penyimpanan data
- **Online/offline:** `[x]` Selalu online
- **Skala 6–12 bulan:** `[x]` Komunitas / kelas (50–500 pengguna)
- **Integrasi eksternal:** `[x]` Tidak ada integrasi eksternal pada MVP
- **Batas anggaran:** Gratis / free tier

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Perbandingan Opsi Stack
| Aspek | Opsi A — Next.js Fullstack + Postgres (Rekomendasi) | Opsi B — React SPA + Express + MySQL |
|---|---|---|
| Frontend & Backend | Next.js (App Router) + TypeScript + Tailwind CSS | Vite React + Express terpisah |
| Database & ORM | PostgreSQL (Neon/Supabase free tier) + Prisma ORM | MySQL + Prisma |
| Auth | Session cookie `HttpOnly` + `bcryptjs` | JWT manual |
| Hosting | Vercel (free tier) | 2 layanan terpisah (frontend + backend) |
| Kelebihan | 1 repo, deployment 1 klik, ramah AI Coding Agent | Pemisahan FE/BE eksplisit |
| Kekurangan | Terikat konvensi App Router | Lebih banyak boilerplate & setup CORS |

### 2. Arsitektur Disetujui (`[DISETUJUI]`)
- **Stack Final:** Next.js (App Router) + TypeScript + Tailwind CSS + Prisma ORM + PostgreSQL (Neon/Supabase) + Zod untuk validasi (`DEC-004`).
- **Diagram Arsitektur:**
```mermaid
flowchart LR
    Browser[Browser HP / Laptop] --> NextApp[Next.js App Router + Route Handlers]
    NextApp --> Prisma[Prisma ORM]
    Prisma --> Postgres[(PostgreSQL)]
```

### 3. Rencana Struktur Folder Kode
```text
src/
├── app/
│   ├── (auth)/login/page.tsx
│   ├── (auth)/register/page.tsx
│   ├── dashboard/page.tsx
│   ├── groups/[id]/page.tsx
│   ├── groups/[id]/tasks/[taskId]/page.tsx
│   └── api/
├── components/
│   ├── ui/
│   └── groups/
└── lib/
    ├── auth.ts
    ├── db.ts
    └── validators.ts
```

### 4. Daftar Environment Variables (NAMA SAJA)
| Nama Variabel | Fungsi | Wajib? |
|---|---|---|
| `DATABASE_URL` | Connection string PostgreSQL | Ya |
| `SESSION_SECRET` | Secret signing cookie sesi (min 32 karakter acak) | Ya |
