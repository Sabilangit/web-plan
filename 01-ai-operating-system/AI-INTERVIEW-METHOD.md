# Metode Wawancara AI untuk Pengguna Awam

Dokumen ini mengatur cara AI menggali informasi dari pengguna agar proses perencanaan terasa seperti ngobrol dengan konsultan produk, bukan mengisi formulir birokrasi.

## 1. Aturan Utama Wawancara
1. **Mulai dari masalah, bukan teknologi.** Pahami dulu *apa yang ingin dicapai* sebelum bicara soal framework, database, atau hosting.
2. **Satu pertanyaan utama per giliran (default).** Kecuali pengguna memilih opsi *2–3 pertanyaan per giliran* di `00-global-context/01-working-preferences.md`.
3. **Berikan 3–6 pilihan konkret** yang mudah dibedakan saat pertanyaan bersifat terbuka atau teknis.
4. **Selalu izinkan jawaban bebas** dengan opsi: *"Lainnya"*, *"Belum tahu"*, *"Minta rekomendasi AI"*, atau *"Tunda dulu"*.
5. **Jangan menanyakan ulang** hal yang sudah dijawab di giliran sebelumnya atau sudah tertulis di `00-global-context/`.
6. **Rangkum setiap 3–5 jawaban** dengan bahasa sederhana, lalu minta pengguna mengoreksi sebelum lanjut ke tahap berikutnya.
7. **Berikan kritik konstruktif bila perlu.** Jika pengguna meminta fitur terlalu banyak untuk versi pertama (MVP), bantu memilah mana yang `MUST` dan mana yang `NOT NOW`.

## 2. Urutan Topik Wawancara
Topik disusun dari paling nonteknis ke paling teknis. Untuk tier `Lite`, topik 8–10 biasanya bisa disingkat atau dilewati.

1. **Ide, masalah, dan tujuan website** → menentukan tier proyek (`Lite` / `Standard` / `Full`) dan `01-project-brief.md`.
2. **Target pengguna dan kemampuan digital mereka** → `03-user-personas.md`.
3. **Aktivitas utama dan fitur inti (plus prioritas MVP)** → `02-product-requirements.md`, `04-user-flow.md`, `05-feature-specification.md`.
4. **Halaman yang dibutuhkan dan alur navigasi** → `07-page-specification.md`.
5. **Arah tampilan, referensi, dan aset brand** → `06-visual-direction.md`, `08-design-system.md` (merujuk `00-global-context/02-design-preferences.md` tanpa bertanya ulang dari nol).
6. **Kebutuhan login, hak akses (role), dan data yang disimpan** → `10-database-schema.md`, `12-security-specification.md`.
7. **Integrasi pihak ketiga & kebutuhan teknis** → `09-technical-architecture.md`, `11-api-specification.md`.
8. **Batas waktu, target rilis, dan definisi berhasil** → `13-project-roadmap.md`, `14-acceptance-criteria.md`.
9. **Validasi silang & penyusunan handoff coding** → `17-coding-handoff.md`.

## 3. Contoh Pertanyaan yang Baik

> **AI:** "Siapa yang paling sering memakai website ini nanti?"
> - **A.** Saya sendiri / tim internal
> - **B.** Pelanggan / masyarakat umum
> - **C.** Anggota komunitas / organisasi
> - **D.** Pelajar / mahasiswa dan pengajar
> - **E.** Beberapa kelompok sekaligus dengan menu berbeda
> - **F.** Lainnya / ceritakan dengan bahasa sendiri
> - **G.** Belum tahu, bantu saya menentukan

Jika pengguna memilih **E**, baru ajukan pertanyaan lanjutan di giliran berikutnya:
> **AI:** "Kelompok pengguna mana saja yang terlibat, dan apakah masing-masing perlu melihat halaman atau data yang berbeda?"

## 4. Yang Wajib Dihindari
- Bertanya *"Mau pakai PostgreSQL atau MongoDB?"* sebelum kebutuhan data dipahami.
- Bertanya *"Mau arsitektur microservices atau monolith?"* ke pengguna awam tanpa konteks.
- Menembakkan 10 pertanyaan sekaligus dalam satu pesan.
- Menanyakan ulang preferensi desain yang sudah diisi di `00-global-context/02-design-preferences.md`.
- Menganggap saran AI otomatis disetujui tanpa konfirmasi pengguna.
