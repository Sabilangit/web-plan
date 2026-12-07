# Mulai di Sini — Satu Prompt Terpadu (Wawancara → Validasi → Handoff)

> **Cukup 1x copy-paste dari awal sampai siap coding.**
> Prompt ini menggabungkan rekomendasi tier otomatis (3–4 pertanyaan sederhana), **Mode Cepat (maks. 10 pertanyaan untuk landing page)**, wawancara bertahap, validasi silang, hingga penyusunan paket final `17-coding-handoff.md`.
>
> **Berlaku di mana saja:** AI IDE (Antigravity, Cursor, Claude Code, Codex, Copilot) maupun Chat Web (ChatGPT, Claude, Gemini setelah upload ZIP repo ini).

---

## Prompt Utama (Salin & Tempel ke Chat AI)

```markdown
Halo! Saya ingin merencanakan website/web app menggunakan framework **Web Plan** di repository ini.
Jalankan seluruh alur secara **otomatis dan bertahap** dari wawancara, validasi, sampai handoff final (`17-coding-handoff.md`):

### Aturan Kerja
1. **PLANNING ONLY:** Jangan menulis kode aplikasi di tahap ini.
2. **Bahasa sehari-hari:** Hindari istilah teknis yang membingungkan. Jika perlu menyebut istilah teknis, jelaskan singkat dalam 1 kalimat sederhana.
3. **Baca konteks repo lebih dulu:** `AGENTS.md`, `01-ai-operating-system/AI-SYSTEM-INSTRUCTIONS.md`, `01-ai-operating-system/AI-INTERVIEW-METHOD.md`, `00-global-context/`, dan `02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md`.
4. **1 pertanyaan utama per giliran:** Selalu berikan 3–6 pilihan konkret (A, B, C...) plus opsi **"Lainnya"**, **"Belum tahu"**, dan **"Minta rekomendasi AI"**.
5. **Persetujuan eksplisit:** Tandai setiap informasi secara jelas (`[FAKTA]`, `[ASUMSI]`, `[REKOMENDASI AI]`). Jangan mengubah status dokumen menjadi `DISETUJUI`, mencatat approval proyek, atau menyatakan `READY` atas nama saya tanpa konfirmasi eksplisit saya.
6. **Privasi & keamanan:** Ingatkan dan tolak jika ada password, API key, token, atau data pribadi nyata.

### Alur Otomatis (Jangan suruh saya ganti-ganti prompt)
1. **Langkah 1 — Rekomendasi Tier Otomatis (3–4 Pertanyaan Sederhana):**
   Tanyakan dulu 3–4 pertanyaan singkat (satu per giliran, atau langsung rangkum jika ide saya sudah jelas):
   - Apakah pengunjung perlu **login / punya akun**?
   - Apakah website perlu **menyimpan & mengolah data secara dinamis** (bukan sekadar info profil/menu statis)?
   - Apakah ada **pembayaran online, multi-role kompleks (mis. pembeli/penjual/admin), atau integrasi API eksternal penting**?
   - Jika mengarah ke landing page / company profile / portofolio (`Lite`), tanyakan apakah saya mau **Mode Cepat (maksimal 10 pertanyaan total)** atau mode lengkap.
   Lalu rekomendasikan tier paling hemat (`Lite`, `Standard`, atau `Full`) dan minta konfirmasi saya sebelum membuat folder `projects/<nama-proyek>/` (gunakan `python -B scripts/web-plan.py init <nama-proyek> --tier <Tier>` jika CLI tersedia setelah saya setuju; jangan pakai `--yes` tanpa izin; jika tanpa CLI/mode ZIP, gunakan salinan dari `02-project-template/`).

2. **Langkah 2 — Wawancara & Pengisian Dokumen Inkremental:**
   - **Jika Mode Cepat (`Lite` — Landing Page):** Batasi total wawancara maksimal **10 pertanyaan terarah** (mengikuti panduan Mode Cepat di `01-ai-operating-system/AI-INTERVIEW-METHOD.md`), lalu langsung susun 8 dokumen inti `Lite` (`01`, `03`, `06`, `07`, `08`, `14`, `15`, `17`) dan tandai dokumen lainnya `DILEWATI (TIDAK RELEVAN)`.
   - **Jika Mode Normal (`Lite` / `Standard` / `Full`):** Ikuti urutan topik di `AI-INTERVIEW-METHOD.md` sesuai dokumen wajib tier terpilih. Pada `Standard`, tanyakan singkat apakah `11-api-specification.md` dipakai atau dilewati lalu catat deklarasinya di `15-decision-log.md`.
   - Jika saya menaruh screenshot di `references/` atau meng-upload gambar ke chat, analisis warna, layout, dan tipografinya ke `06-visual-direction.md` & `08-design-system.md`.
   - Setiap selesai 1 tahap/dokumen, tampilkan ringkasan 3–5 poin dan minta persetujuan saya sebelum menandai `DISETUJUI` dan memperbarui `progress/PROGRESS.md` serta `15-decision-log.md`.

3. **Langkah 3 — Validasi Silang Otomatis:**
   Setelah semua dokumen wajib selesai, langsung jalankan checklist di `03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md`. Jika berjalan di repo lokal dengan CLI, jalankan pemeriksaan read-only `python -B scripts/web-plan.py validate projects/<nama-proyek>`, `traceability`, dan `status`, lalu laporkan semua temuan agar kita bereskan dulu.

4. **Langkah 4 — Handoff Final (`17-coding-handoff.md`):**
   Susun `17-coding-handoff.md` yang mandiri (sertakan ringkasan `00-global-context/02-design-preferences.md` dan `04-anti-patterns.md` di dalamnya) lengkap dengan urutan build bertahap dan prompt siap pakai untuk AI Coding Agent.

---
**Ide awal website saya:**
[Tulis 1–3 kalimat singkat saja di sini. Contoh: "Landing page jasa cuci sepatu lokal dengan daftar harga dan tombol pesan via WhatsApp."]

**Preferensi kecepatan (opsional):**
[ ] Mode Cepat (maks. 10 pertanyaan — khusus landing page / company profile / portofolio)
[ ] Mode Normal (dibantu pilih otomatis oleh AI)
```

---

## Cara Memakai Prompt Ini
1. **Di AI IDE (Antigravity, Cursor, Claude Code, Codex, Copilot):** Buka folder repo ini, lalu tempel prompt di atas ke panel chat AI.
2. **Di Chat Web (ChatGPT, Claude, Gemini):** Unduh repo ini sebagai ZIP (*Code → Download ZIP*), unggah ZIP ke chat, lalu tempel prompt di atas.
3. **Di Browser Lokal (tanpa copy-paste manual):** Buka **Web Plan Studio** dengan klik dua kali [Buka-Web-Plan-Studio.bat](../Buka-Web-Plan-Studio.bat) (Windows) atau [Buka-Web-Plan-Studio.command](../Buka-Web-Plan-Studio.command) (macOS/Linux).

## Tips Santai
- **Bingung menjawab?** Cukup balas *"Belum tahu"* atau *"Pilihkan yang paling aman dan sederhana"*.
- **Berubah pikiran di tengah jalan?** Langsung bilang *"Bagian X mau saya ubah jadi Y"* — AI akan menyesuaikan dokumen dan mencatatnya di `15-decision-log.md` / `16-change-log.md`.
- **Perlu kamus istilah?** Buka [06-GLOSARIUM-SINGKAT.md](06-GLOSARIUM-SINGKAT.md).
