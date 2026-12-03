# Web Plan — AI Website Planning Framework (Guided Edition)

Framework dokumentasi **khusus tahap perencanaan (*pre-coding planning*)** sebelum kamu menyerahkan proyek website atau web app ke **AI Coding Agent** (seperti Antigravity, Cursor, Claude Code, Codex, atau GitHub Copilot).

Dirancang ramah untuk **pemula maupun developer** agar AI tidak langsung asal coding, tidak mengarang fitur, dan tidak menghasilkan desain generik.

> **Fokus Repository Ini:** `Planning Only` — Kamu cukup bercerita dengan bahasa sehari-hari, AI membimbing lewat wawancara bertahap, lalu menghasilkan paket spesifikasi konsisten (`01`–`16`) + satu file master handoff (`17-coding-handoff.md`) yang siap diberikan ke AI Coding Agent.
>
> **Baru pertama kali mampir?** Baca **[TUTORIAL.md](TUTORIAL.md)** untuk panduan lengkap dari nol sampai cara pindah ke repo coding, atau **[PANDUAN-UNTUK-PEMULA.md](PANDUAN-UNTUK-PEMULA.md)** jika kamu belum terbiasa dengan istilah software.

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
3. Mulai proyek baru dengan copy-paste [03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md](03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md).
4. Setelah dokumen wajib selesai, jalankan [03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md](03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md) untuk audit konsistensi.
5. Kunci spesifikasi dengan [03-quick-start/04-PROMPT-HANDOFF-CODING.md](03-quick-start/04-PROMPT-HANDOFF-CODING.md) untuk membuat `17-coding-handoff.md`.
6. Salin `projects/<nama-proyek>/` ke `docs/planning/` di repo coding baru kamu, lalu pakai prompt siap pakai di bagian akhir `17-coding-handoff.md`.

### Opsi 2 — Pakai di ChatGPT / Claude / Gemini Web (Mode ZIP)
1. Unduh repository ini sebagai **ZIP** (*Code → Download ZIP*).
2. Upload ZIP ke chat AI dan copy-paste prompt dari [03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md](03-quick-start/00-PROMPT-MODE-CHAT-ZIP.md).

### Opsi 3 — Pasang Sebagai Agent Skill Global
Jika ingin memakai metode perencanaan **Web Plan** di workspace mana pun tanpa harus clone ulang repository:
- Salin folder [.agents/skills/web-plan/](.agents/skills/web-plan/SKILL.md) ke direktori global skills agent kamu (misal `~/.gemini/config/skills/web-plan/`, `~/.claude/skills/web-plan/`, atau `~/.cursor/skills/web-plan/`).
- Atau aktifkan otomatis di workspace ini karena Antigravity & agent yang mendukung standar `.agents/skills/` langsung mengenalinya.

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
