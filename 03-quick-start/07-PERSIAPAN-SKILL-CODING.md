# 07 — Persiapan Skill Sebelum Perencanaan & Coding

Agar hasil perencanaan maupun kode yang ditulis AI **jauh lebih rapi, aman, dan tidak terlihat generik**, ada dua kelompok *Agent Skill* yang sebaiknya disiapkan lebih dulu.

---

## 1. Skill Tahap Perencanaan (Wajib — Sudah Ada di Repo Ini)

- **Nama Skill:** `web-plan` ([.agents/skills/web-plan/SKILL.md](../.agents/skills/web-plan/SKILL.md))
- **Fungsinya:** Menjaga AI tetap fokus melakukan *discovery*, wawancara bertahap untuk pemula, validasi silang dokumen, dan menyusun `17-coding-handoff.md` tanpa langsung asal menulis kode.
- **Cara Pasang:**
  - Jika kamu membuka folder repository **Web Plan** langsung, skill ini **otomatis aktif**.
  - Jika ingin skill ini aktif di **semua proyek** (tanpa harus membuka repo ini), mulai dengan preview:
    - Windows (PowerShell): `.\scripts\install-skill.ps1 -Target antigravity`
    - macOS / Linux: `bash ./scripts/install-skill.sh antigravity`
  - Untuk menerapkan perubahan, tambahkan `-Apply` (PowerShell) atau `--apply` (macOS/Linux), lalu ketik frasa konfirmasi yang ditampilkan. Installer membuat backup sebelum mengganti file yang dikelolanya. File kustom dan file yang berubah di luar manifest dibiarkan utuh; konflik menghentikan pemasangan.

---

## 2. Skill Tahap Coding (Sangat Disarankan Sebelum Mulai Ngoding)

Saat nanti kamu pindah ke repository aplikasi untuk mulai tahap coding, pastikan **AI Coding Agent** kamu memiliki skill pendukung berikut (terutama jika menggunakan Antigravity / IDE yang mendukung Agent Skills & Marketplace):

| Fokus Peningkatan | Contoh Skill yang Dicari / Dipasang | Manfaat Nyata untuk Hasil Website |
|---|---|---|
| **Tampilan & Anti-AI-Slop** | `frontend-ui-engineering`, `design-taste-frontend`, `ui-styling`, `ui-ux-pro-max` | Menghindari desain generik, menjaga layout rapi di HP & desktop, dan konsisten dengan `08-design-system.md`. |
| **Aksesibilitas (a11y)** | `accessibility-engineering` | Memastikan kontras teks terbaca jelas, label form benar, dan tombol bisa diakses lewat keyboard. |
| **Cek Tampilan di Browser** | `browser-testing-with-devtools` | Memastikan AI membuka dan menguji halaman di browser nyata (cek error console & layout), bukan sekadar menebak. |
| **Keamanan & Kualitas Kode** | `security-and-hardening`, `test-driven-development`, `code-review-and-quality` | Wajib untuk Tier `Standard`/`Full`: mencegah celah keamanan dasar, validasi server-side, dan memastikan fitur inti teruji. |

> **Catatan untuk Pemula:** Kamu **tidak perlu** menginstall semuanya secara manual satu per satu. Cukup gunakan prompt pengecekan di bawah ini sebelum mulai coding!

---

## 3. Prompt Cek Skill Sebelum Mulai Coding (Siap Copy-Paste)

Paste prompt ini ke **AI Coding Agent** di repository aplikasi kamu **sebelum** meminta AI membuat file kode pertama:

```markdown
Sebelum mulai menulis kode dari `docs/planning/17-coding-handoff.md`, lakukan pemeriksaan kesiapan skill terlebih dahulu:
1. Cek skill apa saja yang sudah aktif di environment kamu untuk kategori: Frontend/UI Design, Accessibility, Security, dan Browser/Automated Testing.
2. Jika ada skill penting (sesuai tier di `17-coding-handoff.md`) yang belum terpasang:
   - Di Antigravity: rekomendasikan plugin/skill Marketplace yang relevan untuk saya tambahkan.
   - Di Claude Code / Cursor / Windsurf / CLI lain: tawarkan perintah `npx skills add ...` yang sesuai (misal `anthropics/skills@frontend-design`), lalu langsung jalankan pemasangannya begitu saya setuju.
3. Setelah skill siap, lanjutkan ke Fase 0 (Setup & Foundation) saja dulu.
```

---

## 4. Referensi Repository Skill Populer (GitHub)

Jika ingin mencari atau memasang skill tambahan untuk AI Coding Agent kamu, berikut daftar repository tepercaya:

### Repository Utama & CLI Installer
- **[anthropics/skills](https://github.com/anthropics/skills)** — Repository resmi Anthropic (`frontend-design`, `skill-creator`, pemrosesan dokumen).
- **[vercel-labs/skills](https://github.com/vercel-labs/skills)** *(ekosistem: [skills.sh](https://skills.sh))* — Package manager (`npx skills`) untuk mencari dan memasang skill ke Claude Code, Cursor, Windsurf, Copilot, dll.:
  ```bash
  npx skills find frontend
  npx skills add anthropics/skills@frontend-design
  ```

### Framework Disiplin Coding
- **[obra/superpowers](https://github.com/obra/superpowers)** — Framework skill engineering populer (`test-driven-development`, `systematic-debugging`, `writing-plans`, dan verifikasi sebelum selesai).

### Direktori Kurasi (*Awesome Lists*)
- **[VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills)** — Direktori kurasi berisi 1.000+ skill dari berbagai tim engineering dan maintainer framework.
- **[sickn33/agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills)** — Kumpulan ribuan playbook `SKILL.md` siap pasang (termasuk `frontend-security-coder` dan sistem desain UI).
- **[heilcheng/awesome-agent-skills](https://github.com/heilcheng/awesome-agent-skills)** — Panduan, tutorial, dan direktori cara memasang skill ke berbagai AI CLI/IDE.
