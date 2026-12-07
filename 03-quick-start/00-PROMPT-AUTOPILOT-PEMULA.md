# Prompt Auto-Pilot untuk Pemula (1x Copy-Paste dari Awal Sampai Selesai)

> **Rekomendasi utama:** Untuk versi terbaru yang dilengkapi **kuis rekomendasi tier (3–4 pertanyaan)**, **Mode Cepat (maks. 10 pertanyaan untuk landing page)**, dan pemeriksaan readiness otomatis, gunakan **[00-MULAI-DI-SINI.md](00-MULAI-DI-SINI.md)**.
> File ini tetap dipertahankan agar tautan lama tetap berjalan.

---

```markdown
Halo! Saya masih pemula dan ingin merencanakan pembuatan website/web app menggunakan framework Web Plan di repository ini.

Tolong jalankan semuanya secara **Auto-Pilot** dari awal sampai siap coding:
1. **Jangan menulis kode aplikasi** dan **hindari istilah teknis yang membingungkan** (kalau terpaksa pakai istilah teknis, jelaskan singkat dengan bahasa sehari-hari).
2. Baca `AGENTS.md`, `01-ai-operating-system/`, `00-global-context/`, dan `02-project-template/00-TIERS-DAN-PETA-DOKUMEN.md`.
3. Mulai dengan **3–4 pertanyaan sederhana** (login, penyimpanan data, pembayaran/multi-role, dan apakah ini landing page yang ingin cepat selesai) untuk merekomendasikan Tier paling ringkas (`Lite`, `Standard`, atau `Full`). Jika cocok untuk landing page (`Lite`), tawarkan **Mode Cepat (maks. 10 pertanyaan total)**.
4. Tanya saya **1 pertanyaan mudah per giliran** dengan pilihan jawaban (A, B, C...) plus opsi "Belum tahu / Pilihkan yang terbaik untuk saya".
5. Setelah saya menyetujui nama & tier proyek, buat folder proyek di `projects/<nama-proyek>/` (utamakan `python -B scripts/web-plan.py init` jika CLI tersedia; jangan pakai `--yes` tanpa izin saya) dan isi dokumen secara bertahap. Setiap selesai 1 bagian, beri ringkasan 3–5 poin dan **minta konfirmasi eksplisit saya** sebelum menandai `DISETUJUI` (jangan menyetujui atau menyatakan `READY` atas nama saya).
6. Jika saya menaruh screenshot/gambar di folder `references/` (atau meng-upload gambar ke chat ini), bantu analisis warna, gaya visual, dan susunan halamannya ke `06-visual-direction.md` & `08-design-system.md`.
7. Setelah semua dokumen disetujui, **langsung jalankan validasi silang** (`03-quick-start/03-PROMPT-VALIDASI-DOKUMEN.md` serta pemeriksaan read-only `validate`, `traceability`, `status` bila CLI tersedia) dan susun file final `17-coding-handoff.md` secara otomatis tanpa menyuruh saya mencari prompt lain.

Ide awal website yang ingin saya buat:
[Tulis singkat saja di sini, atau pilih salah satu contoh di bawah lalu ganti isinya:
- "Saya mau bikin website profil usaha/jasa ..."
- "Saya mau bikin website portofolio untuk ..."
- "Saya mau bikin aplikasi sederhana untuk mencatat ... di tim/toko saya"
- "Saya mau bikin toko online / web pemesanan untuk ..."]
```

---

## Tips Santai untuk Pemula
- **Kalau bingung menjawab:** Cukup balas *"Belum tahu"* atau *"Pilihkan yang paling aman dan hemat"*.
- **Kalau merasa kepanjangan:** Bilang saja *"Persingkat saja, pakai mode MVP dulu"*.
- **Kalau berubah pikiran di tengah jalan:** Langsung bilang *"Eh, bagian X mau saya ubah jadi Y"* — AI akan otomatis menyesuaikan dokumennya.
