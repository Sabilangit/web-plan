# Web Plan — Rencanakan Website dengan AI Sebelum Mulai Coding

Framework perencanaan website/web app **berbahasa Indonesia** untuk **pemula maupun developer** sebelum menyerahkan proyek ke AI Coding Agent (Antigravity, Cursor, Claude Code, Codex, atau GitHub Copilot).

> **Fokus Repository Ini:** `Planning Only` — Kamu cukup bercerita dengan bahasa sehari-hari, AI memandu lewat wawancara singkat, lalu menghasilkan spesifikasi konsisten dan satu file master **`17-coding-handoff.md`** yang siap diserahkan ke AI Coding Agent.

---

## Kenapa Pakai Web Plan?

- **AI tidak mengarang fitur:** Ruang lingkup versi pertama (`MUST`) dan yang ditunda (`NOT NOW`) terkunci sebelum satu baris kode pun ditulis.
- **Tampilan tidak generik:** Arah visual, token warna/tipografi, dan daftar `anti-patterns` dirumuskan jelas sejak awal.
- **Ramah pemula:** Tanpa istilah teknis yang membingungkan — selalu ada pilihan konkret + opsi *"Belum tahu, minta rekomendasi AI"*.
- **Cepat sesuai skala:** 3–4 pertanyaan sederhana otomatis memilihkan paket paling ringkas (`Lite`, `Standard`, atau `Full`), lengkap dengan **Mode Cepat (maks. 10 pertanyaan)** khusus landing page.

---

## Contoh Hasil Nyata

Lihat seperti apa dokumen akhir yang akan kamu dapatkan di folder `examples/`:

| Contoh Proyek | Tier | Cocok Untuk | Isi Paket yang Dihasilkan |
|---|---|---|---|
| **[Kedai Kopi Senja](examples/kopi-senja/README.md)** | `Lite` | Landing page / profil usaha | 8 dokumen inti: brief, persona, arah visual, daftar seksi, design system (`#FAF6F0`, `Fraunces`), kriteria uji, handoff |
| **[KelasKita](examples/kelaskita/README.md)** | `Standard` | Web app login & database | 16 dokumen wajib + `11-api-specification.md` (kondisional): PRD, user flow, ERD, keamanan role, roadmap, handoff |
| **[BeliLokal](examples/belilokal/README.md)** | `Full` | E-commerce / SaaS kompleks | 17 dokumen lengkap: multi-role, katalog, checkout, webhook pembayaran, keamanan RBAC, handoff |

<details>
<summary><strong>Cuplikan hasil nyata dari <code>examples/kopi-senja/17-coding-handoff.md</code></strong></summary>

```markdown
## 3. Ruang Lingkup Versi Pertama (Scope Lock)
### Wajib Dibangun (MUST)
- Single-page `/` berisi Topbar, Hero, Daftar Menu ber-tab (`Kopi`, `Non-Kopi`, `Camilan`),
  Cerita & Fasilitas, Lokasi + link Google Maps, CTA WhatsApp pesan otomatis, dan Footer.
### Sengaja Ditunda (NOT NOW — JANGAN DIBANGUN)
- Keranjang belanja & checkout online, login member, admin dashboard / CMS.

## 4. Arahan Visual & Anti-Patterns
- Konsep: Warm Editorial Roastery — Latar `#FAF6F0`, Teks `#231815`, Primary CTA `#9A3412`.
- Tipografi: Heading `Fraunces`, Body `Plus Jakarta Sans`.
- Anti-Patterns: Jangan pakai menu gambar JPG, jangan pakai gradient neon.
```

</details>

---

## Mulai dalam 3 Langkah

> **Paling gampang (tanpa instalasi, siap GitHub Pages):** Buka **[index.html](index.html)** *(atau jalankan `python -m http.server 8000` lalu buka `http://localhost:8000`)* untuk memakai **Web Plan Wizard** — form bertahap berbahasa sehari-hari dengan kuis tier otomatis, galeri 3 contoh nyata, live preview gaya visual, skor kelengkapan rencana, prompt siap salin, serta unduhan paket Markdown/ZIP langsung dari `02-project-template/`.

1. **Buka repo ini di AI favoritmu (atau mulai dari Web Plan Wizard di [index.html](index.html))**
   - **AI IDE** *(Antigravity, Cursor, Claude Code, Codex, Copilot)*: klik **Use this template** atau `git clone`, lalu buka foldernya.
   - **Chat Web** *(ChatGPT, Claude, Gemini)*: unduh repo ini sebagai **ZIP** (*Code → Download ZIP*) lalu unggah ke chat.
   - *(Opsional)* Punya screenshot desain yang disukai? Taruh di folder **[references/](references/README.md)** atau unggah langsung ke chat.

2. **Salin 1 prompt dari [03-quick-start/00-MULAI-DI-SINI.md](03-quick-start/00-MULAI-DI-SINI.md)** *(atau langsung pakai versi ringkas di bawah)*:

```markdown
Halo! Saya ingin merencanakan website pakai framework Web Plan di repository ini.
Baca AGENTS.md, 01-ai-operating-system/, 00-global-context/, dan 02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md.
Jalankan alur lengkap dari wawancara, validasi, sampai 17-coding-handoff.md tanpa menulis kode aplikasi:
1. Mulai dengan 3–4 pertanyaan sederhana untuk merekomendasikan Tier (Lite / Standard / Full).
2. Jika cocok untuk landing page / profil usaha (Lite), tawarkan Mode Cepat (maks. 10 pertanyaan total).
3. Ajukan 1 pertanyaan mudah per giliran dengan pilihan A/B/C + opsi "Belum tahu / Minta rekomendasi AI".
4. Minta persetujuan eksplisit saya sebelum menandai dokumen DISETUJUI, lalu lanjutkan validasi silang sampai 17-coding-handoff.md siap pakai.

Ide awal saya: [tulis 1–2 kalimat singkat di sini]
```

3. **Jawab pertanyaan AI satu per satu sampai `17-coding-handoff.md` jadi**
   - Jika bingung, cukup balas *"Belum tahu, pilihkan yang paling aman dan sederhana"*.
   - Setelah selesai, salin folder proyekmu (terutama `17-coding-handoff.md`) ke repo coding baru dan serahkan ke AI Coding Agent.

---

## Rekomendasi Tier Otomatis (3–4 Pertanyaan Sederhana)

AI otomatis menanyakan 4 hal sederhana ini di awal agar kamu tidak mengisi dokumen yang tidak perlu:

| Pertanyaan Sederhana | Jika "Tidak" | Jika "Ya" |
|---|---|---|
| 1. Apakah pengunjung perlu **login / akun**? | Cenderung `Lite` | `Standard` atau `Full` |
| 2. Apakah web perlu **menyimpan & mengolah data dinamis**? | Cenderung `Lite` | `Standard` atau `Full` |
| 3. Apakah ada **pembayaran online, multi-role kompleks, atau integrasi API penting**? | `Standard` *(jika #1/#2 Ya)* | **`Full`** |
| 4. Apakah ini **landing page / profil usaha / portofolio** yang mau cepat selesai? | `Lite` Normal | **`Lite` — Mode Cepat (≤10 pertanyaan)** |

| Tier | Dokumen Wajib | Contoh |
|---|---|---|
| **Lite** *(+ Mode Cepat ≤10 pertanyaan)* | 8 dokumen inti (`01`, `03`, `06`, `07`, `08`, `14`, `15`, `17`) | [kopi-senja](examples/kopi-senja/README.md) |
| **Standard** | 16 dokumen (`11-api-specification.md` kondisional — catat di `15-decision-log.md`) | [kelaskita](examples/kelaskita/README.md) |
| **Full** | 17 dokumen lengkap (`01`–`17`) | [belilokal](examples/belilokal/README.md) |

Lihat matriks lengkapnya di [02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md](02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md).

---

## Cara Pakai Lain & Panduan Lanjutan

- **Web Plan Wizard Statis (Siap GitHub Pages — tanpa backend/login/API key):** Buka **[index.html](index.html)** (atau **[mulai.html](mulai.html)** yang otomatis mengarah ke sana) untuk kuis tier, form bertahap, galeri 3 contoh, preview gaya visual, skor kelengkapan, dan unduh Markdown/ZIP.
- **Antarmuka Browser Lokal (Web Plan Studio):** Klik dua kali **[Buka-Web-Plan-Studio.bat](Buka-Web-Plan-Studio.bat)** (Windows) atau **[Buka-Web-Plan-Studio.command](Buka-Web-Plan-Studio.command)** (macOS/Linux) untuk wawancara visual dengan AI agent, pratinjau dokumen/Mermaid, galeri contoh, dan ekspor ZIP terverifikasi. Panduan lengkap: [docs/STUDIO-GUIDE.md](docs/STUDIO-GUIDE.md).
- **Panduan Belajar & Kamus:** [PANDUAN-UNTUK-PEMULA.md](PANDUAN-UNTUK-PEMULA.md) • [TUTORIAL.md](TUTORIAL.md) • [03-quick-start/06-GLOSARIUM-SINGKAT.md](03-quick-start/06-GLOSARIUM-SINGKAT.md).
- **Pasang sebagai Agent Skill Global:** Jalankan `.\scripts\install-skill.ps1 -Target antigravity` (Windows) atau `./scripts/install-skill.sh antigravity` (macOS/Linux) — mendukung `antigravity`, `claude`, `cursor`, `all`. Lihat juga [03-quick-start/07-PERSIAPAN-SKILL-CODING.md](03-quick-start/07-PERSIAPAN-SKILL-CODING.md).
- **Revisi Rencana di Tengah Jalan:** Gunakan [03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md](03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md).

<details>
<summary><strong>CLI Validator, Readiness & Paket Handoff Terverifikasi (Untuk Pengguna Lanjutan)</strong></summary>

CLI menyediakan pemeriksaan read-only dan pembuatan paket handoff lokal dengan manifest SHA-256 (membutuhkan readiness `READY`, approval `CURRENT`, dan konfirmasi eksplisit pengguna; manifest bukan tanda tangan digital dan tidak membuktikan perilaku AI Coding Agent eksternal):

```powershell
python -B scripts/web-plan.py init nama-proyek --tier Lite
python -B scripts/web-plan.py validate projects/nama-proyek
python -B scripts/web-plan.py traceability projects/nama-proyek
python -B scripts/web-plan.py status projects/nama-proyek
python -B scripts/web-plan.py handoff projects/nama-proyek ..\nama-proyek-handoff
python -B scripts/web-plan.py verify-handoff ..\nama-proyek-handoff --source projects/nama-proyek
```

Baca panduan lengkap CLI di [03-quick-start/08-PANDUAN-VALIDATOR.md](03-quick-start/08-PANDUAN-VALIDATOR.md) dan prompt review berbukti di [03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md](03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md).

</details>

<details>
<summary><strong>Struktur Repository Lengkap</strong></summary>

```text
.
├── README.md                        # Ringkasan & 3 langkah mulai
├── index.html & wizard/             # Web Plan Wizard statis (siap GitHub Pages, tanpa backend/API key)
├── mulai.html                       # Pengalihan kompatibilitas ke Web Plan Wizard (index.html)
├── Buka-Web-Plan-Studio.bat/.command# Launcher 1-klik Web Plan Studio (Windows/macOS/Linux)
├── PANDUAN-UNTUK-PEMULA.md          # Penjelasan ramah non-teknis
├── TUTORIAL.md                      # Tutorial end-to-end (IDE, ZIP, Studio, transisi ke coding)
├── AGENTS.md / CLAUDE.md            # Instruksi otomatis untuk AI IDE (juga .cursor/ & .github/)
├── .agents/skills/web-plan/SKILL.md # Agent Skill siap pasang lintas workspace
├── 00-global-context/               # Preferensi kerja, selera desain & anti-patterns (isi sekali)
├── 01-ai-operating-system/          # Aturan kerja AI, metode wawancara, kuis tier & Mode Cepat
├── 02-project-template/             # Master template 17 dokumen + progress tracker (single source of truth)
├── 03-quick-start/                  # Prompt mulai di sini (00-MULAI-DI-SINI.md), prompt tahap 00–09 & glosarium
├── examples/                        # 3 contoh lengkap: kopi-senja (Lite), kelaskita (Standard), belilokal (Full)
├── projects/                        # Folder proyek perencanaan aktif kamu
├── references/                      # Screenshot / gambar inspirasi desain
├── scripts/                         # CLI web-plan.py, validator, installer skill & script Studio
├── web_plan_studio/ & studio-ui/    # Aplikasi browser lokal Web Plan Studio
├── docs/ & schemas/ & tests/        # Dokumentasi Studio/keamanan, schema metadata & test otomatis
```

</details>

---

## Standar Status & Aturan Keamanan

- **5 Status Baku:** `BELUM DIISI` → `SEDANG DIBAHAS` → `MENUNGGU PERSETUJUAN` → `DISETUJUI` *(atau `DILEWATI (TIDAK RELEVAN)`)*.
- **Tanpa Rahasia:** Jangan pernah menuliskan password, API key, secret token, atau data pribadi nyata di file mana pun. Gunakan nama variabel placeholder saja (misal `DATABASE_URL`).
- **Kontribusi & Lisensi:** Baca [CONTRIBUTING.md](CONTRIBUTING.md) • Lisensi [MIT](LICENSE).
