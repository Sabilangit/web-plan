# Tutorial Lengkap: Cara Menggunakan Web Plan Framework

Panduan ini menjelaskan **secara menyeluruh dari nol sampai siap coding**: bagaimana struktur repository ini bekerja, fungsi tiap dokumen, cara memakainya di AI IDE maupun Chat Web, contoh percakapan nyata, hingga cara menyerahkan hasil perencanaan ke AI Coding Agent.

---

## Daftar Isi
1. [Konsep Utama: Kenapa Memisahkan Repo Planning & Repo Coding?](#1-konsep-utama-kenapa-memisahkan-repo-planning--repo-coding)
2. [Penjelasan Lengkap Struktur Folder & 17 Dokumen](#2-penjelasan-lengkap-struktur-folder--17-dokumen)
3. [Tutorial Mode 1: Pakai di AI IDE (Antigravity, Cursor, Claude Code, Copilot)](#3-tutorial-mode-1-pakai-di-ai-ide-antigravity-cursor-claude-code-copilot)
4. [Tutorial Mode 2: Pakai di Chat Web via ZIP (ChatGPT, Claude, Gemini)](#4-tutorial-mode-2-pakai-di-chat-web-via-zip-chatgpt-claude-gemini)
5. [Simulasi Percakapan Nyata (User Awam vs AI)](#5-simulasi-percakapan-nyata-user-awam-vs-ai)
6. [Tahap Krusial: Cara Memindahkan Hasil Planning ke Repo Coding](#6-tahap-krusial-cara-memindahkan-hasil-planning-ke-repo-coding)
7. [Cara Mengubah Rencana di Tengah Jalan (Change Request)](#7-cara-mengubah-rencana-di-tengah-jalan-change-request)
8. [FAQ & Troubleshooting](#8-faq--troubleshooting)

---

## 1. Konsep Utama: Kenapa Memisahkan Repo Planning & Repo Coding?

Saat orang langsung menyuruh AI *"Buatin website toko online pakai Next.js"*, biasanya terjadi 3 masalah klasik:
1. AI langsung mengarang fitur, struktur data, dan alur yang tidak kamu minta.
2. Tampilan jadi generik (template AI penuh gradient ungu/biru dan card bertumpuk).
3. Di tengah coding, baru sadar ada role, halaman, atau aturan bisnis yang bertabrakan — akhirnya bongkar ulang dari awal.

Repository **Web Plan** memisahkan proses jadi **2 tahap tegas**:

```mermaid
flowchart LR
    subgraph R1["Tahap 1: Repo Web Plan (Planning Only)"]
        A[Ide Bahasa Sehari-hari] --> B[Wawancara Bertahap dengan AI]
        B --> C[Dokumen 01–16 + Validasi]
        C --> D[17-coding-handoff.md]
    end
    subgraph R2["Tahap 2: Repo Aplikasi Baru (Coding)"]
        D -->|Salin ke docs/planning/| E[AI Coding Agent]
        E --> F[Fase 0 -> Fase 1 -> Fase 2 -> Fase 3]
        F --> G[Website Siap Uji & Deploy]
    end
```

---

## 2. Penjelasan Lengkap Struktur Folder & 17 Dokumen

### A. Fungsi Setiap Folder Utama

| Folder / File | Fungsi | Kapan Diedit? |
|---|---|---|
| `AGENTS.md`, `CLAUDE.md`, `.cursor/rules/web-plan.mdc`, `.github/copilot-instructions.md` | Instruksi otomatis agar AI IDE tahu repo ini khusus **Planning Only (dilarang coding)** | Jarang (hanya jika mengubah aturan framework) |
| `.agents/skills/web-plan/SKILL.md` | Paket **Agent Skill** portabel agar framework ini bisa dipasang secara global di agent lain | Tidak perlu diedit pengguna biasa |
| `00-global-context/` | Preferensi pribadi kamu: gaya komunikasi, selera desain, panduan referensi, dan daftar hal yang dibenci (*anti-patterns*) | **Isi sekali saja** di awal, berlaku untuk semua proyek |
| `01-ai-operating-system/` | "Otak" dan SOP kerja AI Planning Agent (aturan wawancara, 3 tier, 5 status baku) | Tidak perlu diedit pengguna biasa |
| `02-project-template/` | Master template kosong berisi 17 dokumen + tracker progres | **Jangan diedit langsung!** Selalu salin ke `projects/<nama-proyek>/` |
| `03-quick-start/` | Kumpulan prompt siap copy-paste untuk setiap tahap + glosarium | Tinggal copy-paste sesuai tahap |
| `projects/` | Folder kerja tempat proyek perencanaan aktif kamu disimpan | Setiap bikin proyek baru |
| `examples/` | Contoh nyata lengkap untuk semua tier: [kopi-senja](examples/kopi-senja/README.md) (`Lite`), [kelaskita](examples/kelaskita/README.md) (`Standard`), & [belilokal](examples/belilokal/README.md) (`Full`) | Sebagai referensi bacaan |

### B. Penjelasan Fungsi & Ketergantungan Ke-17 Dokumen

Dokumen disusun berurutan dari **paling nonteknis (masalah & ide)** menuju **paling teknis (database, API, keamanan, build order)**:

1. **Fase Discovery — Memahami Masalah & Pengguna**
   - `01-project-brief.md` *(Wajib semua tier)* — Menentukan nama, tujuan, masalah nyata, batasan, target keberhasilan, dan **Tier Proyek (`Lite` / `Standard` / `Full`)**.
   - `03-user-personas.md` *(Wajib semua tier)* — Mengenal siapa pemakainya, perangkat utamanya (HP vs laptop), dan kesulitan mereka.

2. **Fase Produk — Menentukan Fitur & Alur**
   - `02-product-requirements.md` *(Standard & Full)* — Daftar role dan prioritas fitur (`MUST`, `SHOULD`, `COULD`, `NOT NOW`).
   - `04-user-flow.md` *(Standard & Full)* — Alur langkah pengguna (diagram Mermaid) dan skenario khusus (belum login, data kosong, salah input).
   - `05-feature-specification.md` *(Standard & Full)* — Detail aturan main, field input, validasi, dan UI states (`loading/empty/success/error`) untuk tiap fitur `MUST`.

3. **Fase Desain — Menentukan Tampilan & Halaman**
   - `06-visual-direction.md` *(Wajib semua tier)* — Eksplorasi 2–3 konsep visual khusus proyek ini (melengkapi `00-global-context/02-design-preferences.md`).
   - `07-page-specification.md` *(Wajib semua tier)* — Daftar halaman (sitemap/routes), pola navigasi, dan isi blok tiap halaman kunci.
   - `08-design-system.md` *(Wajib semua tier)* — Token warna hex, tipografi, spacing, standar komponen, dan aturan aksesibilitas WCAG.

4. **Fase Teknis & Keamanan — Menentukan Fondasi Sistem**
   - `09-technical-architecture.md` *(Standard & Full; opsional Lite)* — Perbandingan tech stack, struktur folder kode, dan daftar nama environment variables.
   - `10-database-schema.md` *(Standard & Full)* — Diagram ERD, tabel, tipe kolom, relasi, dan aturan kepemilikan data.
   - `11-api-specification.md` *(Full; kondisional pada Standard — catat keputusannya di `15-decision-log.md`)* — Kontrak endpoint internal, integrasi pihak ketiga, dan format error JSON.
   - `12-security-specification.md` *(Standard & Full)* — Matriks hak akses per role, autentikasi, validasi input, dan kontrol privasi.

5. **Fase Eksekusi, Kualitas & Handoff Final**
   - `13-project-roadmap.md` *(Standard & Full)* — Pembagian kerja bertahap (`Fase 0`–`Fase 3`) beserta definisi selesai (*Definition of Done*).
   - `14-acceptance-criteria.md` *(Wajib semua tier)* — Skenario uji `Given / When / Then` dan checklist kualitas sebelum rilis.
   - `15-decision-log.md` *(Wajib semua tier)* — Catatan permanen keputusan final agar AI tidak mengulang perdebatan lama.
   - `16-change-log.md` *(Standard & Full)* — Riwayat revisi bila ada perubahan setelah dokumen disetujui.
   - `17-coding-handoff.md` *(Wajib semua tier)* — **Master brief final** yang merangkum seluruh spesifikasi jadi 1 pintu masuk untuk AI Coding Agent.

---

## 3. Tutorial Mode 1: Pakai di AI IDE (Antigravity, Cursor, Claude Code, Copilot)

Ini adalah cara paling nyaman karena AI bisa membaca dan mengedit file proyek kamu secara langsung.

### Langkah 1 — Buat Salinan Repository
- Di GitHub, klik tombol **Use this template** (atau `git clone <url-repo-kamu>`).
- Buka folder hasil clone tersebut di AI IDE pilihan kamu.
- *Tips privasi:* Jika kamu merencanakan proyek rahasia/klien di repo fork publik, buka [.gitignore](.gitignore) dan hapus tanda `#` pada baris `projects/*` dan `!projects/README.md` agar folder proyek kamu tidak ikut ter-push.

### Langkah 2 — Isi Preferensi Global (Cukup Sekali Saja)
Kamu punya 2 cara untuk mengisi `00-global-context/`:
- **Cara cepat (dibantu AI):** Copy-paste prompt dari [03-quick-start/01-PROMPT-SETUP-PREFERENSI-GLOBAL.md](03-quick-start/01-PROMPT-SETUP-PREFERENSI-GLOBAL.md) ke chat AI, lalu jawab 5–6 pertanyaan singkat. AI akan mengisi file preferensi otomatis.
- **Cara manual:** Centang `[x]` langsung di `00-global-context/01-working-preferences.md`, `02-design-preferences.md`, dan `04-anti-patterns.md`.

### Langkah 3 — Mulai Wawancara Proyek Baru
1. **Cara termudah (1 prompt dari awal sampai selesai):** Copy-paste prompt terpadu dari [03-quick-start/00-MULAI-DI-SINI.md](03-quick-start/00-MULAI-DI-SINI.md) ke chat AI — prompt ini otomatis menjalankan kuis 3–4 pertanyaan penentu tier, menawarkan **Mode Cepat (maks. 10 pertanyaan)** untuk landing page (`Lite`), lalu mengarahkan wawancara, validasi, sampai handoff. *(Jika ingin mengontrol tiap tahap secara manual, tetap bisa memakai `02`, `03`, dan `04` satu per satu.)*
2. AI akan menanyakan ide awal dan membantu menentukan **nama folder** + **Tier Proyek** (`Lite` / `Standard` / `Full`).
3. AI akan menyalin `02-project-template/` ke `projects/<nama-proyek>/` lalu mewawancarai kamu **1 pertanyaan utama per giliran**.
4. Kamu cukup jawab dengan bahasa sehari-hari. Kalau bingung, jawab saja `"Belum tahu"` atau `"Minta rekomendasi AI"`.
5. Setiap kali draf satu dokumen selesai, AI akan memberikan ringkasan sederhana. Periksa dulu — kalau sudah cocok, balas `"Setuju"` supaya AI mengubah statusnya menjadi `DISETUJUI` dan mencatatnya di `progress/PROGRESS.md` serta `15-decision-log.md`.

### Langkah 4 — Validasi Silang Dokumen
Setelah seluruh dokumen wajib sesuai tier berstatus `DISETUJUI`:
- Copy-paste prompt dari [03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md](03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md).
- AI akan mengecek apakah ada kontradiksi (misalnya fitur di `02` tapi tidak punya halaman di `07`, atau role di `05` beda dengan `12`).
- Selesaikan semua blocker yang ditemukan AI sampai bersih.

### Langkah 5 — Susun Paket Handoff Final
- Copy-paste prompt dari [03-quick-start/04-PROMPT-HANDOFF-CODING.md](03-quick-start/04-PROMPT-HANDOFF-CODING.md).
- Review ringkasan akhir dan berikan persetujuan eksplisit agar `projects/<nama-proyek>/17-coding-handoff.md` dikunci dengan status `DISETUJUI`.

---

## 4. Tutorial Mode 2: Pakai di Chat Web via ZIP (ChatGPT, Claude, Gemini)

Cocok kalau kamu belum memakai AI IDE dan ingin berdiskusi lewat browser:
1. Di halaman GitHub repository ini, klik **Code → Download ZIP**.
2. Buka ChatGPT / Claude / Gemini Web (pastikan fitur file/code execution aktif agar bisa membaca ZIP).
3. Upload file ZIP tersebut, lalu copy-paste prompt dari [03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md](03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md).
4. Jalani wawancara sampai selesai. Di akhir sesi, AI akan mengemas folder proyek yang sudah lengkap menjadi file ZIP baru untuk kamu unduh.

---

## 5. Simulasi Percakapan Nyata (User Awam vs AI)

Berikut gambaran singkat seperti apa rasanya memakai framework ini:

> **User:** *(paste `02-PROMPT-WAWANCARA-PROYEK.md`)*
>
> **AI:** Halo! Sebelum mulai, cerita singkat dulu yuk: website apa yang ingin kamu buat dan masalah apa yang ingin diselesaikan?
>
> **User:** Gue punya kedai kopi kecil namanya Kopi Senja. Pengen punya website biar orang bisa lihat menu, tahu alamat & jam buka, terus bisa langsung klik pesan lewat WhatsApp.
>
> **AI:** Keren, sangat jelas! Karena fokusnya menampilkan informasi kedai, menu, lokasi, dan tombol WhatsApp tanpa login atau database transaksi, ini paling cocok pakai **Tier `Lite`** (cukup 8 dokumen inti saja, dokumen database/API/security kita lewati biar cepat).
>
> Apakah kamu setuju kita pakai nama proyek `kopi-senja` dengan **Tier `Lite`**?
>
> **User:** Setuju, gas!
>
> **AI:** Siap! Saya sudah buat folder `projects/kopi-senja/` dan menyimpan draf awal `01-project-brief.md`.
> Pertanyaan berikutnya: **Siapa pengunjung yang paling sering membuka website Kopi Senja nanti?**
> - A. Warga sekitar / pekerja kantoran yang cari tempat nongkrong lewat HP
> - B. Pelanggan tetap yang ingin cek menu & pesan cepat lewat WhatsApp
> - C. Wisatawan / orang baru yang menemukan kedai dari Google Maps / Instagram
> - D. Gabungan A, B, dan C
> - E. Lainnya / Belum tahu

Kamu bisa melihat hasil akhir lengkap dari percakapan di atas di [examples/kopi-senja/](examples/kopi-senja/README.md) (`Lite`), aplikasi manajemen tugas di [examples/kelaskita/](examples/kelaskita/README.md) (`Standard`), serta e-commerce penuh dengan payment gateway & RBAC di [examples/belilokal/](examples/belilokal/README.md) (`Full`).

---

## 6. Tahap Krusial: Cara Memindahkan Hasil Planning ke Repo Coding

Setelah `projects/<nama-proyek>/17-coding-handoff.md` berstatus `DISETUJUI`, saatnya pindah ke tahap coding!

### Langkah 1 — Buat Repository Coding Baru (Terpisah)
Jangan menulis kode aplikasi di dalam repo **Web Plan**. Buat folder/repo baru untuk aplikasi kamu, misalnya `kelaskita-app/` atau `kopi-senja-web/`.

### Langkah 2 — Salin Paket Perencanaan ke Repo Coding
Salin seluruh isi folder `projects/<nama-proyek>/` ke dalam `docs/planning/` di repo coding baru kamu:

```text
kopi-senja-web/                  <-- Repo coding baru kamu
├── docs/
│   └── planning/                <-- Hasil salinan dari Web Plan
│       ├── 01-project-brief.md
│       ├── ...
│       ├── 17-coding-handoff.md <-- Pintu masuk utama AI Coding Agent
│       └── assets/              <-- Logo / foto / referensi
└── (kode aplikasi akan dibuat AI di sini)
```

### Langkah 3 — Jalankan Prompt Handoff ke AI Coding Agent
Buka repo coding baru kamu di AI IDE, lalu copy-paste prompt yang sudah otomatis disiapkan di **Bagian 9** file `17-coding-handoff.md`:

```markdown
Baca `docs/planning/17-coding-handoff.md` terlebih dahulu sebagai panduan utama.
Ikuti ruang lingkup `MUST`, design system, aturan keamanan, dan anti-patterns yang tertulis di sana serta dokumen pendukung `01`–`16`.
Mulai dari Fase 0 (Setup & Foundation) saja dulu. Jangan langsung loncat ke fase berikutnya sebelum Fase 0 berjalan dan terverifikasi.
```

### Langkah 4 — Kawal Coding Secara Bertahap
- Setiap selesai 1 fase (`Fase 0`, `Fase 1`, dst.), coba jalankan dan cek hasilnya di browser.
- Di fase terakhir, minta AI Coding Agent menguji semua skenario di `docs/planning/14-acceptance-criteria.md` sebelum deploy.

---

## 7. Cara Mengubah Rencana di Tengah Jalan (Change Request)

Ide boleh berubah kapan saja—baik saat masih merencanakan maupun setelah masuk tahap coding. Agar dokumen tidak saling bertabrakan:
1. Jangan asal menyuruh AI menambah fitur baru di luar rencana.
2. Gunakan prompt di [03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md](03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md).
3. AI akan memetakan dokumen mana saja yang terdampak, memperbarui `16-change-log.md` dan `15-decision-log.md`, lalu menyinkronkan `17-coding-handoff.md`.

---

## 8. FAQ & Troubleshooting

**Q: Bagaimana kalau AI malah langsung mulai menulis kode di repo Web Plan ini?**
A: Hentikan dan ingatkan: *"Baca ulang `AGENTS.md` dan `01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md`. Kita sedang di mode PLANNING ONLY, jangan menulis kode aplikasi."*

**Q: Saya benar-benar tidak paham istilah seperti ERD, API, atau token warna. Apakah tetap bisa pakai ini?**
A: Bisa banget. Kamu cukup mengisi bagian **Input Pengguna** lewat obrolan biasa. Semua bagian teknis di **Output Spesifikasi (Diisi AI)** disusun oleh AI. Cek juga [03-quick-start/06-GLOSARIUM-SINGKAT.md](03-quick-start/06-GLOSARIUM-SINGKAT.md) kapan pun kamu menemukan istilah baru.

**Q: Saya punya beberapa ide website. Apakah harus clone repo ini berkali-kali?**
A: Tidak perlu! Cukup simpan di folder terpisah dalam `projects/`, misalnya `projects/kopi-senja/`, `projects/toko-baju/`, `projects/portofolio/`. Preferensi global di `00-global-context/` otomatis terpakai untuk semua proyek.

**Q: Apakah saya boleh menaruh API key atau password database di `09-technical-architecture.md`?**
A: **TIDAK BOLEH.** Tulis nama variabelnya saja (misal `DATABASE_URL`). Nilai rahasianya hanya boleh dimasukkan ke file `.env` lokal di repo coding kamu yang masuk `.gitignore`.

---

## 9. Mode Web Plan Studio (Antarmuka Browser Lokal)

Jika kamu ingin pengalaman wawancara penuh melalui browser tanpa perlu menyalin prompt berulang kali:
1. **Paling mudah (1x double-click — otomatis setup jika pertama kali):**
   - **Windows:** klik dua kali [Buka-Web-Plan-Studio.bat](Buka-Web-Plan-Studio.bat)
   - **macOS / Linux:** klik dua kali [Buka-Web-Plan-Studio.command](Buka-Web-Plan-Studio.command) atau jalankan `./scripts/start-studio.sh`
2. *(Alternatif terminal)* Jalankan `.\scripts\setup-studio.ps1` lalu `.\scripts\start-studio.ps1` (Windows) atau `./scripts/setup-studio.sh` lalu `./scripts/start-studio.sh` (macOS/Linux).
3. Buka tautan `http://127.0.0.1:8765/?bootstrap=...` di browser, buat proyek, pilih **Mode Mandiri** atau hubungkan AI agent (**Connect** / **Launch**), jawab pertanyaan di Ruang Wawancara, tinjau dokumen, lalu buat paket handoff terverifikasi.

Panduan lengkap tersedia di [docs/STUDIO-GUIDE.md](docs/STUDIO-GUIDE.md) dan [docs/AGENT-INTEGRATION.md](docs/AGENT-INTEGRATION.md).
