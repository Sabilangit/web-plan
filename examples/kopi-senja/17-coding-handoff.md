# 17 — Coding Handoff Brief (Paket Siap Serah ke AI Coding Agent)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## 1. Instruksi untuk AI Coding Agent
1. Proyek ini adalah **Tier `Lite` (website statis tanpa backend & tanpa database)**. Jangan menambahkan sistem login, database, atau keranjang belanja.
2. Patuhi seluruh token warna, font, dan anti-patterns di `06-visual-direction.md` dan `08-design-system.md`.
3. Kerjakan sesuai urutan build di Bagian 6 dan verifikasi semua `AC-01`–`AC-04` di `14-acceptance-criteria.md`.

---

## 2. Ringkasan Proyek
- **Nama Proyek:** Kedai Kopi Senja
- **Tier Proyek:** `Lite`
- **Ringkasan:** Landing page mobile-first untuk kedai kopi lokal yang menampilkan menu & harga dengan tab kategori, cerita kedai, lokasi + jam buka, dan tombol pesan langsung via WhatsApp.
- **Target Pengguna:** Pengunjung HP dari Instagram & Google Maps.

---

## 3. Ruang Lingkup Versi Pertama (Scope Lock)
### Wajib Dibangun (`MUST`)
- Single-page `/` berisi Topbar, Hero, Daftar Menu ber-tab (`Kopi`, `Non-Kopi`, `Camilan` — data disimpan di file JSON/TS lokal agar mudah diedit pemilik), Cerita & Fasilitas, Lokasi + link Google Maps, CTA WhatsApp dengan pesan otomatis, dan Footer.
- Halaman `/404` sederhana.
- Meta SEO & Open Graph dasar untuk preview link di WhatsApp/Instagram.

### Sengaja Ditunda (`NOT NOW` — JANGAN DIBANGUN)
- Keranjang belanja & checkout online.
- Login member / poin loyalty.
- Admin dashboard / CMS.

---

## 4. Arahan Visual & Anti-Patterns
- **Konsep:** *Warm Editorial Roastery* — Latar `#FAF6F0`, Surface `#FFFFFF`, Teks `#231815`, Primary CTA `#9A3412` (`08-design-system.md`).
- **Tipografi:** Heading `Fraunces` (serif), Body `Plus Jakarta Sans` (sans-serif).
- **Anti-Patterns:** Jangan pakai menu berbentuk gambar JPG, jangan pakai gradient neon, jangan menumpuk card berlebihan.

---

## 5. Arahan Teknis Ringkas
- **Stack Disarankan:** Astro atau HTML + Tailwind CSS + Vanilla JS (static build, nol biaya hosting di Vercel / Netlify / Cloudflare Pages).
- **Data Menu:** Pisahkan di 1 file data terstruktur (misal `src/data/menu.json`) supaya pemilik kedai mudah mengganti harga kapan saja.
- **Konfigurasi Kontak:** Simpan nomor WhatsApp & URL Google Maps di 1 file konfigurasi (`src/data/site.json`) dengan placeholder jelas sebelum diisi nomor asli.

---

## 6. Urutan Implementasi (Build Order)
1. **Fase 0 — Setup & Design Tokens:** Init proyek statis, pasang font `Fraunces` & `Plus Jakarta Sans`, set variabel warna (`08-design-system.md`), dan buat `src/data/menu.json` + `src/data/site.json`.
2. **Fase 1 — Halaman Utama & Interaksi Tab Menu:** Bangun semua section sesuai `07-page-specification.md` (Hero, Menu ber-tab, Cerita, Lokasi, Footer, tombol WA).
3. **Fase 2 — Polish, SEO & Verifikasi:** Tambah halaman `/404`, meta tags, cek responsive `360px` & `1440px`, dan verifikasi `AC-01`–`AC-04` di `14-acceptance-criteria.md`.

---

## 7. Prompt Siap Pakai untuk AI Coding Agent

```markdown
Baca `docs/planning/17-coding-handoff.md` terlebih dahulu sebagai panduan utama pembangunan landing page Kedai Kopi Senja (Tier Lite).
Gunakan `06-visual-direction.md`, `07-page-specification.md`, `08-design-system.md`, dan `14-acceptance-criteria.md` sebagai referensi detail.
Mulai dari Fase 0 (Setup, Design Tokens & File Data Menu) saja dulu, lalu konfirmasi sebelum lanjut ke Fase 1.
```
