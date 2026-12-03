# 09 — Technical Architecture (Arsitektur & Pemilihan Stack)

- **Status:** `BELUM DIISI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `-`

> Kamu tidak perlu memilih framework atau database sendiri. Ceritakan kebutuhan & batasan di Bagian A, lalu AI akan membandingkan opsi stack terbaik di Bagian B.

---

## Bagian A — Input Pengguna

### 1. Bentuk aplikasi
- [ ] Website informasi statis
- [ ] Web app dengan login & penyimpanan data
- [ ] Dashboard / sistem admin
- [ ] Marketplace / e-commerce
- [ ] Platform komunitas
- [ ] SaaS berlangganan
- [ ] Aplikasi internal organisasi
- [ ] Lainnya: ...

### 2. Kebutuhan online / offline
- [ ] Selalu online (standar web)
- [ ] Beberapa fitur tetap jalan saat offline
- [ ] Bisa dipasang di HP seperti aplikasi (PWA)
- [ ] Belum tahu

### 3. Perkiraan skala pengguna (6–12 bulan pertama)
- [ ] Pribadi / tim kecil (< 50 pengguna)
- [ ] Komunitas / kelas / organisasi (50–500 pengguna)
- [ ] Publik menengah (500–5.000 pengguna)
- [ ] Skala besar (> 5.000 pengguna)
- [ ] Belum tahu

### 4. Layanan eksternal / integrasi yang dibutuhkan
*(Daftar ini menjadi acuan tunggal untuk `11-api-specification.md` — tidak perlu diulang lagi di sana)*
- [ ] Tidak ada integrasi eksternal
- [ ] Email transaksional (verifikasi / notifikasi)
- [ ] Login Google / OAuth
- [ ] Penyimpanan file/gambar cloud
- [ ] Payment gateway
- [ ] WhatsApp / Telegram bot
- [ ] Google Maps / Peta
- [ ] AI API
- [ ] Google Drive / Sheets
- [ ] Lainnya: ...

### 5. Preferensi & batasan teknis (opsional)
- **Bahasa/framework yang sudah dikenal (jika ada):** ...
- **Hosting/domain yang sudah dimiliki:** ...
- **Batas anggaran layanan bulanan:** *(misal: gratis / free tier dulu, atau maks Rp ... / bulan)*

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Perbandingan Opsi Stack
| Aspek | Opsi A (Rekomendasi) | Opsi B (Alternatif) |
|---|---|---|
| Frontend & Styling | ... | ... |
| Backend & Auth | ... | ... |
| Database & Storage | ... | ... |
| Hosting & Estimasi Biaya | ... | ... |
| Kelebihan | ... | ... |
| Kekurangan / Risiko | ... | ... |

### 2. Arsitektur Disetujui (`[DISETUJUI]`)
- **Stack Final:** ...
- **Alasan Pemilihan:** ...
- **Diagram Arsitektur Singkat (Mermaid):**
```mermaid
flowchart LR
    Browser --> WebApp[Frontend + Backend] --> DB[(Database)]
```

### 3. Rencana Struktur Folder Kode (Untuk AI Coding Agent)
```text
src/
├── app/
├── components/
├── lib/
└── ...
```

### 4. Daftar Environment Variables (NAMA SAJA — JANGAN ISI NILAI RAHASIA!)
| Nama Variabel | Fungsi | Wajib? |
|---|---|---|
| `DATABASE_URL` | Koneksi database | Ya |
| `AUTH_SECRET` | Kunci enkripsi sesi | Ya |
