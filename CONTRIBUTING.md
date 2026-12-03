# Panduan Kontribusi (Contributing Guide)

Terima kasih sudah tertarik ikut mengembangkan **Web Plan Framework**! Kontribusi dalam bentuk perbaikan dokumentasi, contoh proyek baru, maupun penyempurnaan template sangat diterima.

## Jenis Kontribusi yang Paling Membantu
1. **Contoh Studi Kasus Baru (`examples/<nama-studi-kasus>/`):**
   - Saat ini tersedia 3 contoh mewakili semua tier: [kopi-senja](examples/kopi-senja/README.md) (`Lite`), [kelaskita](examples/kelaskita/README.md) (`Standard`), dan [belilokal](examples/belilokal/README.md) (`Full`).
   - Studi kasus domain lain (misal SaaS berlangganan, portal klinik, atau aplikasi berbasis AI/LLM) sangat dinantikan!
2. **Penyempurnaan Template (`02-project-template/`):**
   - Menambah kejelasan opsi checkbox atau struktur `Bagian B — Output Spesifikasi (Diisi AI)` tanpa membuat formulir terasa berat bagi pemula.
3. **Perbaikan Bahasa, Glosarium, atau Tutorial:**
   - Menyederhanakan istilah teknis di `03-quick-start/06-GLOSARIUM-SINGKAT.md` atau menambah kasus FAQ di `TUTORIAL.md`.
4. **Dukungan Multibahasa (opsional):**
   - Versi Bahasa Inggris dapat didiskusikan dulu lewat GitHub Issue agar struktur foldernya tetap rapi.

## Aturan Menjaga Kualitas Repository
- **Jaga konsistensi status baku:** Gunakan hanya `BELUM DIISI`, `SEDANG DIBAHAS`, `MENUNGGU PERSETUJUAN`, `DISETUJUI`, dan `DILEWATI (TIDAK RELEVAN)`.
- **Jaga `02-project-template/` tetap bersih:** Jangan memasukkan data proyek spesifik ke dalam folder master template.
- **Jangan pernah menyertakan rahasia:** Pastikan tidak ada API key, token, password, atau data pribadi nyata di Pull Request.
- **Cek semua tautan relatif:** Pastikan setiap link markdown yang ditambahkan mengarah ke file yang valid.

## Alur Pull Request
1. Fork repository ini dan buat branch baru (`git checkout -b docs/nama-perubahan`).
2. Lakukan perubahan sesuai panduan di atas.
3. Commit dengan pesan yang jelas (misal `docs: tambah contoh studi kasus tier full`).
4. Buka Pull Request dan jelaskan singkat masalah yang diselesaikan atau nilai tambah perubahannya.
