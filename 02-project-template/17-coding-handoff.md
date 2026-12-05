# 17 — Coding Handoff Brief (Paket Siap Serah ke AI Coding Agent)

- **Status:** `BELUM DIISI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `-`

> **Cara menggunakan dokumen ini di tahap coding:**
> Setelah seluruh dokumen perencanaan disetujui (`DISETUJUI`), berikan file ini beserta folder `projects/<nama-proyek>/` ke **AI Coding Agent** di repository pengembangan kamu. File ini adalah **pintu masuk utama (Single Entry Point)** agar AI Coding Agent tidak bingung membaca 16 dokumen terpisah dan tidak mengarang fitur di luar rencana.

---

## 1. Instruksi untuk AI Coding Agent
1. Baca dokumen ini secara menyeluruh sebelum membuat file kode pertama.
2. Gunakan dokumen bernomor `01`–`16` di folder yang sama sebagai referensi detail saat mengerjakan masing-masing bagian.
3. **Kerjakan bertahap sesuai Urutan Build (Bagian 7)** — jangan membangun semua fitur sekaligus tanpa verifikasi.
4. **Dilarang menambah fitur di luar daftar `MUST` (Bagian 3)** tanpa persetujuan pengguna.
5. Patuhi seluruh **Anti-Patterns (Bagian 5)** dan **Aturan Keamanan (Bagian 6)**.
6. Verifikasi setiap milestone terhadap **Acceptance Criteria (`14-acceptance-criteria.md`)** sebelum menyatakan selesai.
7. Gunakan stable IDs dan `.web-plan/traceability.json` untuk meninjau dampak perubahan. Jangan auto-renumber atau mengubah dokumen perencanaan.

---

## 2. Ringkasan Proyek
- **Nama Proyek:** ...
- **Tier Proyek:** `[Lite / Standard / Full]`
- **Ringkasan 1 Paragraf:** ...
- **Target Pengguna Utama:** ...
- **Platform Prioritas:** ...

---

## 3. Ruang Lingkup Versi Pertama (Scope Lock)
### Wajib Dibangun (`MUST`)
- `FEAT-01`: ...
- `FEAT-02`: ...

### Sengaja Ditunda (`NOT NOW` — JANGAN DIBANGUN)
- ...

---

## 4. Peta Halaman & Alur Inti
- **Sitemap Ringkas:** *(daftar route utama dari `07-page-specification.md`)*
- **Alur Kritis:** *(ringkasan happy path dari `04-user-flow.md`)*
- **Referensi Detail:** `04-user-flow.md`, `05-feature-specification.md`, `07-page-specification.md`.

---

## 5. Arahan Visual, Design System & Anti-Patterns
- **Konsep Visual Disetujui:** *(dari `06-visual-direction.md`)*
- **Token Warna & Tipografi Utama:** *(ringkasan dari `08-design-system.md`)*
- **Preferensi Desain & Larangan Keras (Anti-Patterns):** *(WAJIB salin/tulis ulang poin penting dari `00-global-context/02-design-preferences.md` & `00-global-context/04-anti-patterns.md` + khusus proyek di sini agar dokumen ini tetap mandiri saat dipindah ke repo coding)*
- **Aset Tersedia:** *(cek folder `assets/` dan `references/`)*

---

## 6. Arsitektur Teknis, Data & Keamanan
- **Tech Stack Disetujui:** *(dari `09-technical-architecture.md`)*
- **Struktur Folder Kode:** *(rujuk `09-technical-architecture.md`)*
- **Entitas Database Utama:** *(ringkasan dari `10-database-schema.md`, atau tulis "Statis / Tanpa Database" untuk tier Lite)*
- **Integrasi & API:** *(ringkasan dari `11-api-specification.md`)*
- **Aturan Keamanan Wajib:** *(ringkasan dari `12-security-specification.md`)*
- **Deployment & Seed Data:** *(target hosting, domain, serta kebutuhan data awal/seed jika ada)*
- **Environment Variables Dibutuhkan (nama saja):** ...

---

## 7. Urutan Implementasi (Build Order untuk AI Coding Agent)
1. **Fase 0 — Setup & Foundation:** ...
2. **Fase 1 — Core Flow:** ...
3. **Fase 2 — Fitur Utama:** ...
4. **Fase 3 — Polish, QA & Verifikasi `14-acceptance-criteria.md`:** ...

---

## 8. Daftar Keputusan Kunci & Asumsi Terbuka
- **Keputusan Terkunci:** *(ringkasan dari `15-decision-log.md`)*
- **Asumsi / Risiko yang Perlu Diwaspadai:** ...
- **Traceability:** *(rujuk graph `.web-plan/traceability.json`; periksa impact sebelum mengubah requirement atau fitur)*

---

## 9. Prompt Siap Pakai untuk AI Coding Agent
*(Copy-paste ke workspace repo coding kamu setelah menyalin folder proyek ini ke dalam folder `docs/planning/` di repo coding)*

```markdown
Baca `docs/planning/17-coding-handoff.md` terlebih dahulu sebagai panduan utama.
Sebelum menulis kode pertama, cek skill yang sudah aktif di environment kamu (terutama untuk Frontend/UI Design, Accessibility, Security, dan Browser Testing). Jika ada skill pendukung yang belum terpasang:
- Di Antigravity: sarankan plugin/skill Marketplace yang relevan agar bisa langsung saya tambahkan.
- Di Claude Code / Cursor / Windsurf / CLI lain: tawarkan perintah `npx skills add ...` (misal `anthropics/skills@frontend-design` atau dari `obra/superpowers`), lalu langsung jalankan pemasangannya begitu saya menyetujui.
Setelah skill siap, ikuti ruang lingkup `MUST`, design system, aturan keamanan, dan anti-patterns yang tertulis di `17-coding-handoff.md` serta dokumen pendukung `01`–`16`.
Mulai dari Fase 0 (Setup & Foundation) saja dulu. Jangan langsung loncat ke fase berikutnya sebelum Fase 0 berjalan dan terverifikasi.
```
