# Panduan untuk Pemula: Cara Menggunakan Framework Ini

## Kamu tidak perlu menjadi programmer

Dokumen ini bukan ujian dan kamu tidak harus mengisinya sendiri dari atas sampai bawah. Kamu cukup menjelaskan ide dengan bahasa sehari-hari, misalnya:

> "Gue mau website buat mengatur tugas kelompok. Ketua bisa bagi tugas, anggota bisa update progres, dosen bisa lihat hasilnya."

AI akan membimbing lewat pertanyaan ringan satu per satu, lalu menerjemahkan jawabanmu menjadi dokumen requirement, alur, desain, arsitektur teknis, hingga paket siap serah (`17-coding-handoff.md`) untuk AI Coding Agent.

> **Cara paling cepat untuk mulai:**
> - **Lewat Chat AI / AI IDE (1x copy-paste):** Gunakan satu prompt terpadu di [03-quick-start/00-MULAI-DI-SINI.md](03-quick-start/00-MULAI-DI-SINI.md) — otomatis menanyakan 3–4 pertanyaan penentu tier, mendukung **Mode Cepat (maks. 10 pertanyaan)** untuk landing page, lalu memandu sampai validasi dan handoff.
> - **Lewat Browser Lokal (Web Plan Studio):** Klik dua kali [Buka-Web-Plan-Studio.bat](Buka-Web-Plan-Studio.bat) (Windows) atau [Buka-Web-Plan-Studio.command](Buka-Web-Plan-Studio.command) (macOS/Linux) agar kamu cukup mengobrol dan menyetujui dokumen langsung di browser tanpa mengetik perintah terminal. Baca [docs/STUDIO-GUIDE.md](docs/STUDIO-GUIDE.md) untuk panduan lengkapnya.

---

## Tidak semua website harus isi 17 dokumen

Di awal wawancara, AI akan mengajukan **3–4 pertanyaan sederhana** (perlu login? perlu simpan data? ada pembayaran/multi-role? mau cepat untuk landing page?) supaya kamu otomatis mendapat **Tier Proyek** yang paling hemat:
- **`Lite`** — Landing page, portofolio, company profile (cukup 8 dokumen inti; tersedia **Mode Cepat maksimal 10 pertanyaan**).
- **`Standard`** — Web app dengan login & database, dashboard, alat kerja (16 dokumen wajib; `11-api-specification.md` kondisional, cukup dicatat di `15-decision-log.md`).
- **`Full`** — SaaS, e-commerce, marketplace, banyak integrasi (17 dokumen lengkap).

Lihat contoh hasil jadi lengkap untuk ketiga tier: [examples/kopi-senja/](examples/kopi-senja/README.md) (`Lite`), [examples/kelaskita/](examples/kelaskita/README.md) (`Standard`), dan [examples/belilokal/](examples/belilokal/README.md) (`Full`). Untuk tutorial langkah demi langkah dari awal sampai pindah ke tahap coding, baca [TUTORIAL.md](TUTORIAL.md).

---

## Arti pilihan yang sering muncul

| Pilihan | Artinya |
|---|---|
| Pilih satu | Tentukan satu jawaban yang paling mendekati |
| Boleh lebih dari satu | Pilih semua yang cocok |
| Lainnya | Tulis jawaban sendiri dengan bahasa bebas |
| Belum tahu | Minta AI menjelaskan dengan contoh sederhana |
| Minta rekomendasi AI | AI membandingkan pilihan lalu menyarankan yang terbaik |
| `MUST` (Wajib) | Harus ada di versi pertama agar proyek berguna |
| `SHOULD` / `COULD` | Penting atau tambahan, bisa menyusul |
| `NOT NOW` (Di luar cakupan) | Sengaja tidak dikerjakan dulu supaya versi pertama cepat jadi |

---

## Cara menjawab pertanyaan AI

Cukup jawab santai dengan 3 hal ini (bila ada):
1. Pilihan yang paling mendekati.
2. Alasan singkat mengapa memilihnya.
3. Contoh nyata dari pengalamanmu.

**Contoh:**
- **Pertanyaan AI:** Website ini lebih sering dipakai di perangkat apa?
- **Jawaban kamu:** Desktop dan HP, tapi mahasiswa biasanya lebih sering buka lewat HP buat update cepat.
- **Yang dicatat AI:** *"Target utama mobile-first untuk update cepat, desktop tetap didukung penuh untuk pantau rekap."*

---

## 6 Tahap yang Akan Kamu Lewati

1. **Tahap 1 — Ceritakan ide & pilih tier:** Masalah apa yang mau diselesaikan dan skala website seperti apa.
2. **Tahap 2 — Kenali pengguna:** Siapa yang memakai website dan apa kebiasaan mereka.
3. **Tahap 3 — Tentukan fitur & alur:** Apa saja yang harus bisa dilakukan di versi pertama (`MUST`) dan mana yang ditunda (`NOT NOW`).
4. **Tahap 4 — Tentukan tampilan & halaman:** Kesan visual seperti apa yang disukai, referensi apa yang cocok, dan halaman apa saja yang dibutuhkan.
5. **Tahap 5 — Tentukan cara kerja teknis:** Login, data yang disimpan, keamanan, dan rekomendasi stack dari AI (kamu tidak harus paham teknisnya).
6. **Tahap 6 — Validasi & Paket Handoff:** AI memeriksa konsistensi semua dokumen, meminta persetujuan akhir, lalu membuat `17-coding-handoff.md` yang siap kamu berikan ke AI Coding Agent di repo proyek barumu.

---

## Aturan Penting
- Jangan menyetujui sesuatu hanya karena terdengar teknis atau keren.
- Minta AI menjelaskan istilah yang belum dipahami (atau cek [03-quick-start/06-GLOSARIUM-SINGKAT.md](03-quick-start/06-GLOSARIUM-SINGKAT.md)).
- Kamu selalu boleh mengubah keputusan di tengah jalan — AI akan mencatat perubahan dan dampaknya.
- **Jangan pernah** menulis password, API key, token, atau data pribadi sensitif nyata ke dokumen mana pun.
