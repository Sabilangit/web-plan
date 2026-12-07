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

## 2. Rekomendasi Tier Otomatis (3–4 Pertanyaan Sederhana)

Sebelum masuk ke detail dokumen, tanyakan **3–4 pertanyaan singkat** berikut (cukup satu per giliran, atau lewati pertanyaan yang jawabannya sudah jelas dari cerita awal pengguna):

1. **Perlu login / akun pengguna?** *(Ya / Tidak / Belum tahu)*
2. **Perlu menyimpan & mengolah data secara dinamis** (misalnya daftar tugas, pesanan, stok, booking — bukan sekadar teks/foto profil statis)? *(Ya / Tidak / Belum tahu)*
3. **Ada pembayaran online, multi-role kompleks (mis. pembeli + penjual + admin), atau integrasi API eksternal penting?** *(Ya / Tidak / Belum tahu)*
4. *(Khusus jika #1–#3 Tidak)* **Apakah ini landing page / company profile / portofolio yang ingin direncanakan secepat mungkin?** *(Ya → tawarkan **Mode Cepat: maks. 10 pertanyaan** / Tidak → `Lite` Normal)*

**Aturan rekomendasi otomatis:**
- Jika #1 = `Tidak` dan #2 = `Tidak` dan #3 = `Tidak` → rekomendasikan **`Lite`** *(8 dokumen inti; tawarkan **Mode Cepat ≤10 pertanyaan**)*.
- Jika #3 = `Ya` → rekomendasikan **`Full`** *(17 dokumen lengkap)*.
- Selain itu (butuh login dan/atau data dinamis tanpa pembayaran/multi-role kompleks) → rekomendasikan **`Standard`** *(16 dokumen wajib + `11-api-specification.md` kondisional yang dideklarasikan di `15-decision-log.md`)*.

---

## 3. Mode Cepat: Maksimal 10 Pertanyaan (Khusus Landing Page / Tier `Lite`)

Jika pengguna membuat **landing page, company profile, atau portofolio** (`Lite`) dan memilih **Mode Cepat**, batasi seluruh wawancara **maksimal 10 pertanyaan terarah** (termasuk penentuan nama/tujuan). Jika pengguna menjawab *"Belum tahu / pilihkan"*, langsung terapkan rekomendasi AI paling sederhana & aman.

| No | Fokus Pertanyaan (Bahasa Sehari-hari) | Mengisi Dokumen |
|---|---|---|
| 1 | Apa nama usaha/produk dan tujuan utama website ini (mis. dapat chat WA, pamer portofolio, info acara)? | `01-project-brief.md` |
| 2 | Siapa pengunjung utamanya dan biasanya buka dari HP atau laptop? | `03-user-personas.md` |
| 3 | Apa 1 aksi paling penting yang kamu harapkan dari pengunjung (CTA utama, mis. klik WA, isi form, unduh brosur)? | `01`, `07` |
| 4 | Apa saja hal/fitur yang **sengaja tidak** dibuat dulu di versi pertama (`NOT NOW`, mis. login, keranjang belanja)? | `01`, `15` |
| 5 | Bagian/seksi apa saja yang perlu tampil di halaman (mis. Hero, Layanan/Menu, Testimoni, FAQ, Lokasi/Kontak)? | `07-page-specification.md` |
| 6 | Nuansa/gaya visual seperti apa yang paling cocok (tawarkan 3–4 pilihan rasa + opsi *"Belum tahu"*)? | `06-visual-direction.md` |
| 7 | Sudah ada warna brand, logo, foto asli, atau screenshot referensi yang disukai? | `06`, `08` |
| 8 | Bagaimana gaya bahasa teks (santai, profesional, hangat) dan apakah ada hal tampilan yang dibenci? | `06`, `08` |
| 9 | Konten mana yang nanti paling sering kamu ubah sendiri (mis. harga, menu, jam buka, promo)? | `07`, `17` |
| 10 | Website dianggap "berhasil & siap tayang" kalau hal apa saja sudah beres? | `14-acceptance-criteria.md` |

Setelah maksimal 10 pertanyaan selesai, langsung susun 8 dokumen inti `Lite` (`01`, `03`, `06`, `07`, `08`, `14`, `15`, `17`), tandai 9 dokumen lainnya sebagai `DILEWATI (TIDAK RELEVAN)`, tampilkan ringkasan singkat untuk konfirmasi pengguna, lalu lanjutkan validasi dan handoff.

---

## 4. Urutan Topik Wawancara (Mode Normal)
Topik disusun dari paling nonteknis ke paling teknis. Untuk tier **`Lite`**, topik **6–7** (database, keamanan kompleks, arsitektur, API) serta dokumen opsional pada topik **3** (`02`, `04`, `05`) dan **8** (`13`) dilewati (`DILEWATI (TIDAK RELEVAN)`); sementara `14-acceptance-criteria.md` (bagian topik 8) dan `17-coding-handoff.md` (topik 9) **tetap wajib**.

1. **Ide, masalah, dan tujuan website** → menentukan tier proyek (`Lite` / `Standard` / `Full`) dan `01-project-brief.md`.
2. **Target pengguna dan kemampuan digital mereka** → `03-user-personas.md`.
3. **Aktivitas utama dan fitur inti (plus prioritas MVP)** → `02-product-requirements.md`, `04-user-flow.md`, `05-feature-specification.md`.
4. **Halaman yang dibutuhkan dan alur navigasi** → `07-page-specification.md`.
5. **Arah tampilan, referensi, dan aset brand** → `06-visual-direction.md`, `08-design-system.md` (merujuk `00-global-context/02-design-preferences.md` tanpa bertanya ulang dari nol).
6. **Kebutuhan login, hak akses (role), dan data yang disimpan** → `10-database-schema.md`, `12-security-specification.md`.
7. **Integrasi pihak ketiga & kebutuhan teknis** → `09-technical-architecture.md`, `11-api-specification.md`.
8. **Batas waktu, target rilis, dan definisi berhasil** → `13-project-roadmap.md`, `14-acceptance-criteria.md`.
9. **Validasi silang & penyusunan handoff coding** → `17-coding-handoff.md`.

## 5. Contoh Pertanyaan yang Baik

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

## 6. Yang Wajib Dihindari
- Bertanya *"Mau pakai PostgreSQL atau MongoDB?"* sebelum kebutuhan data dipahami.
- Bertanya *"Mau arsitektur microservices atau monolith?"* ke pengguna awam tanpa konteks.
- Menembakkan 10 pertanyaan sekaligus dalam satu pesan.
- Menanyakan ulang preferensi desain yang sudah diisi di `00-global-context/02-design-preferences.md`.
- Menganggap saran AI otomatis disetujui tanpa konfirmasi pengguna.
