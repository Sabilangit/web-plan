# Web Plan — AI Website Planning Framework (Guided Edition)

Framework dokumentasi **khusus tahap perencanaan (*pre-coding planning*)** sebelum kamu menyerahkan proyek website atau web app ke **AI Coding Agent** (seperti Antigravity, Cursor, Claude Code, Codex, atau GitHub Copilot).

Dirancang ramah untuk **pemula maupun developer** agar AI tidak langsung asal coding, tidak mengarang fitur, dan tidak menghasilkan desain generik.

> **Fokus Repository Ini:** `Planning Only` — Kamu cukup bercerita dengan bahasa sehari-hari, AI membimbing lewat wawancara bertahap, lalu menghasilkan paket spesifikasi konsisten (`01`–`16`) + satu file master handoff (`17-coding-handoff.md`) yang siap diberikan ke AI Coding Agent.
>
> **Baru pertama kali mampir?** Baca **[TUTORIAL.md](TUTORIAL.md)** untuk panduan lengkap, atau **[PANDUAN-UNTUK-PEMULA.md](PANDUAN-UNTUK-PEMULA.md)** jika kamu belum terbiasa dengan istilah software.

---

## Mulai dalam 1 Menit

### Opsi A — Web Plan Studio (Antarmuka Browser Lokal — Paling Mudah untuk Pemula)
Web Plan kini menyediakan **Web Plan Studio**, antarmuka web lokal (`localhost`) dengan wawancara interaktif, deteksi AI agent otomatis (`Connect Mode` via MCP maupun `Launch Mode`), pratinjau dokumen per tahap, persetujuan eksplisit, dan pembuatan paket handoff terverifikasi langsung dari browser.

1. Siapkan Studio sekali saja:
   - Windows (PowerShell): `.\scripts\setup-studio.ps1`
   - macOS / Linux: `./scripts/setup-studio.sh`
2. Jalankan Studio:
   - Windows (PowerShell): `.\scripts\start-studio.ps1`
   - Atau langsung: `.\.venv\Scripts\python.exe -B -m web_plan_studio start`
3. Buka tautan `http://127.0.0.1:8765/?bootstrap=...` di browser, buat proyek baru, pilih AI agent, lalu jawab pertanyaan satu per satu.

> Baca panduan lengkap Studio di **[docs/STUDIO-GUIDE.md](docs/STUDIO-GUIDE.md)**, integrasi agent di **[docs/AGENT-INTEGRATION.md](docs/AGENT-INTEGRATION.md)**, model keamanan di **[docs/SECURITY-MODEL.md](docs/SECURITY-MODEL.md)**, setup developer di **[docs/DEVELOPER-SETUP.md](docs/DEVELOPER-SETUP.md)**, serta solusi kendala di **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)**.

### Opsi B — Langsung di AI IDE / Browser Statis (Tanpa Menjalankan Server)

Tidak perlu membaca semua folder atau mengerti istilah coding. Cukup ikuti **3 langkah** ini:

1. **Paling gampang:** Buka (double-click) file **[mulai.html](mulai.html)** di browser kamu untuk memilih jenis web dan langsung menyalin prompt otomatis — *atau* langsung copy-paste prompt di bawah.
2. *(Opsional)* Punya screenshot website yang kamu suka? Taruh gambarnya di folder **[references/](references/README.md)** (atau langsung upload ke chat AI).
3. **Paste prompt ke AI** (di Antigravity, Cursor, Claude Code, atau upload ZIP repo ini ke ChatGPT / Claude / Gemini Web) lalu jawab pertanyaan AI satu per satu seperti mengobrol biasa:

```markdown
Halo! Saya masih pemula dan ingin merencanakan website pakai framework Web Plan di repository ini.
Jalankan semuanya secara Auto-Pilot: tanya saya 1 pertanyaan mudah per giliran (dengan pilihan A/B/C + opsi "Belum tahu"), buatkan dokumen proyek di `projects/`, jalankan validasi otomatis, sampai jadi file final `17-coding-handoff.md`. Jangan menulis kode aplikasi dan hindari istilah teknis.

Ide awal saya: [ceritakan singkat, misal: website usaha laundry / toko kue / aplikasi catatan stok]
```

3. **Jawab pertanyaan AI satu per satu seperti mengobrol biasa.** Jika bingung, cukup jawab *"Belum tahu, pilihkan yang terbaik"*.

*(Untuk mode lengkap atau lihat contoh prompt lain, buka [03-quick-start/00-PROMPT-AUTOPILOT-PEMULA.md](03-quick-start/00-PROMPT-AUTOPILOT-PEMULA.md)).*

---

## Kenapa Butuh Perencanaan Sebelum AI Coding?

- **Mencegah AI asal mengarang:** Fitur `MUST` dan `NOT NOW` terkunci sejak awal.
- **Tampilan tidak generik:** Ada preferensi desain global, arah visual, design tokens, dan daftar `anti-patterns`.
- **Tidak bikin pemula pusing:** Semua pertanyaan pakai bahasa sehari-hari, opsi checkbox, serta pilihan *"Belum tahu / Minta rekomendasi AI"*.
- **Fleksibel sesuai skala web:** Tersedia **3 Tier Proyek** (`Lite`, `Standard`, `Full`) biar bikin landing page nggak perlu isi skema database atau API.
- **Plug-and-play lintas AI IDE & Agent Skill:** Dilengkapi [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), [.cursor/rules/web-plan.mdc](.cursor/rules/web-plan.mdc), [.github/copilot-instructions.md](.github/copilot-instructions.md), serta Agent Skill siap pasang di [.agents/skills/web-plan/SKILL.md](.agents/skills/web-plan/SKILL.md).

---

## Alur Kerja

```mermaid
flowchart LR
    A[1. Isi Preferensi Global<br/>00-global-context] --> B[2. Pilih Tier & Wawancara<br/>Lite / Standard / Full]
    B --> C[3. AI Susun Dokumen<br/>projects/nama-proyek]
    C --> D[4. Validasi Konsistensi<br/>Cross-Check Dokumen]
    D --> E[5. Kunci 17-coding-handoff.md<br/>Salin ke Repo Coding]
```

---

## 3 Tier Proyek (Anti *Template Fatigue*)

Lihat detail matriks di [02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md](02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md).

| Tier | Cocok Untuk | Dokumen Wajib | Contoh Terisi |
|---|---|---|---|
| **Lite** | Landing page, company profile, portofolio, web statis | 8 dokumen inti (`01`, `03`, `06`, `07`, `08`, `14`, `15`, `17`) | [examples/kopi-senja/](examples/kopi-senja/README.md) |
| **Standard** | Web app dengan login & DB, dashboard, portal internal | 16 dokumen (`11-api-specification.md` opsional) | [examples/kelaskita/](examples/kelaskita/README.md) |
| **Full** | SaaS, e-commerce, marketplace, multi-role & integrasi kompleks | 17 dokumen lengkap | [examples/belilokal/](examples/belilokal/README.md) |

---

## Struktur Repository

```text
.
├── README.md                        # Ringkasan & pintu masuk repository
├── mulai.html                       # Halaman interaktif 1-file untuk pemula (double-click di browser)
├── TUTORIAL.md                      # Tutorial lengkap end-to-end (IDE, ZIP, simulasi chat, transisi ke repo coding)
├── PANDUAN-UNTUK-PEMULA.md          # Panduan konsep & istilah untuk pengguna non-teknis
├── AGENTS.md                        # Instruksi otomatis untuk Antigravity, Codex, dll.
├── CLAUDE.md                        # Instruksi otomatis untuk Claude Code
├── .cursor/rules/web-plan.mdc       # Cursor Rule modern (alwaysApply: true)
├── .github/copilot-instructions.md  # Instruksi otomatis untuk GitHub Copilot
├── .agents/skills/web-plan/SKILL.md # Agent Skill siap pasang (Antigravity, Codex, Claude, dll.)
├── 00-global-context/               # Preferensi kerja, selera desain & anti-patterns (isi sekali)
├── 01-ai-operating-system/          # Aturan main AI Planning Agent & metode wawancara
├── 02-project-template/             # Master template 17 dokumen + progress tracker
├── 03-quick-start/                  # Kumpulan prompt siap pakai (00–05) + glosarium (06)
├── references/                      # Tempat menaruh screenshot / gambar inspirasi desain
├── scripts/                         # Script helper inisialisasi proyek baru (PS1 & Bash)
├── projects/                        # Tempat menyimpan proyek perencanaan aktif kamu
└── examples/
    ├── kopi-senja/                  # Contoh proyek lengkap Tier Lite (8 dokumen aktif)
    ├── kelaskita/                   # Contoh proyek lengkap Tier Standard (17 dokumen aktif)
    └── belilokal/                   # Contoh proyek lengkap Tier Full (e-commerce + webhook + RBAC)
```

---

## Cara Mulai Cepat

> Untuk panduan rinci lengkap dengan simulasi percakapan dan cara memindahkan dokumen ke repo coding, baca **[TUTORIAL.md](TUTORIAL.md)**.

### Opsi 1 — Pakai di AI IDE (Direkomendasikan)
Cocok untuk **Antigravity, Cursor, Claude Code, Codex, Windsurf, atau GitHub Copilot**:
1. Klik **Use this template** (atau `git clone` repository ini) dan buka foldernya di AI IDE kamu.
2. *(Opsional, cukup sekali)* Isi preferensi global dibantu AI lewat [03-quick-start/01-PROMPT-SETUP-PREFERENSI-GLOBAL.md](03-quick-start/01-PROMPT-SETUP-PREFERENSI-GLOBAL.md) (atau centang manual di `00-global-context/`).
3. *(Opsional)* Buat folder proyek baru lewat script `.\scripts\new-project.ps1 -Name nama-proyek -Tier Standard` (Windows) atau `./scripts/new-project.sh nama-proyek Standard` (macOS/Linux), atau biarkan AI menyalinnya otomatis saat wawancara.
4. Mulai proyek baru dengan copy-paste [03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md](03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md).
5. Setelah dokumen wajib selesai, jalankan [03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md](03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md) untuk audit konsistensi.
   Untuk review advisory yang menunjuk bukti, gunakan [03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md](03-quick-start/09-PROMPT-REVIEW-BERBUKTI.md).
6. Kunci spesifikasi dengan [03-quick-start/04-PROMPT-HANDOFF-CODING.md](03-quick-start/04-PROMPT-HANDOFF-CODING.md) untuk membuat `17-coding-handoff.md`.
7. Setelah pengguna menyetujui dokumen dan approval proyek tercatat, buat paket folder handoff terverifikasi dengan perintah di bawah. Periksa paket tersebut sebelum menyerahkannya ke AI Coding Agent.

### Paket Handoff Folder (Opsional)

CLI menyediakan preflight dan salinan folder lokal. Perintah ini tidak mengedit proyek sumber, Git index, remote, atau aturan ignore. Handoff hanya dapat dibuat jika readiness `READY` dan approval masih `CURRENT`; pengguna harus mengonfirmasi operasi tersebut.

```powershell
python -B scripts/web-plan.py validate projects/nama-proyek
python -B scripts/web-plan.py traceability projects/nama-proyek
python -B scripts/web-plan.py status projects/nama-proyek
python -B scripts/web-plan.py handoff projects/nama-proyek ..\nama-proyek-handoff
python -B scripts/web-plan.py verify-handoff ..\nama-proyek-handoff --source projects/nama-proyek
```

Paket memuat dokumen tier yang disetujui, tracker progress, file `assets/`, traceability graph jika tersedia, README, dan manifest SHA-256. `.web-plan.json`, identitas approval, Git, cache, report, backup, dan `references/` tidak disalin. Pemeriksaan hash memastikan isi paket cocok dengan manifest; opsi `--source` juga memeriksa fingerprint dan readiness sumber saat ini. Pemeriksaan ini tidak membuktikan perilaku AI Coding Agent eksternal.

Manifest SHA-256 bukan tanda tangan digital: ia mendeteksi perubahan yang tidak cocok dengan manifest, tetapi tidak membuktikan siapa yang membuat atau mengubah paket.

### Opsi 2 — Pakai di ChatGPT / Claude / Gemini Web (Mode ZIP)
1. Unduh repository ini sebagai **ZIP** (*Code → Download ZIP*).
2. Upload ZIP ke chat AI dan copy-paste prompt dari [03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md](03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md).

### Opsi 3 — Pasang Sebagai Agent Skill Global (Direkomendasikan untuk Pemakaian Berulang)
Jika ingin memakai metode perencanaan **Web Plan** di workspace mana pun tanpa harus clone ulang repository:
- Jalankan script installer satu perintah:
  - Windows (PowerShell): `.\scripts\install-skill.ps1 -Target antigravity` *(opsi: `antigravity`, `claude`, `cursor`, `all`)*
  - macOS / Linux: `./scripts/install-skill.sh antigravity`
- Atau salin manual folder [.agents/skills/web-plan/](.agents/skills/web-plan/SKILL.md) ke direktori global skills agent kamu.
- Untuk daftar **skill peningkat kualitas coding** yang sebaiknya disiapkan sebelum mulai ngoding, baca [03-quick-start/07-PERSIAPAN-SKILL-CODING.md](03-quick-start/07-PERSIAPAN-SKILL-CODING.md).

### Jika Ide Berubah di Tengah Jalan
Gunakan [03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md](03-quick-start/05-PROMPT-REVISI-PERUBAHAN.md) agar AI menganalisis dampak ke seluruh dokumen, mencatat di `16-change-log.md`, dan menyinkronkan ulang `17-coding-handoff.md`.

---

## Standar Status Dokumen

`BELUM DIISI` → `SEDANG DIBAHAS` → `MENUNGGU PERSETUJUAN` → `DISETUJUI` *(atau `DILEWATI (TIDAK RELEVAN)` untuk dokumen di luar tier proyek)*.

## Aturan Keamanan
- **Jangan pernah** menuliskan password, API key, secret token, atau data pribadi nyata di file mana pun di repository ini.
- Gunakan placeholder nama variabel saja (misal `DATABASE_URL`, `SESSION_SECRET`).

## Kontribusi & Lisensi
Ingin menambah studi kasus domain lain atau menyempurnakan template? Baca [CONTRIBUTING.md](CONTRIBUTING.md).
Dirilis dengan lisensi [MIT](LICENSE).
