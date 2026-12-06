# Panduan Pengguna: Web Plan Studio

**Web Plan Studio** adalah antarmuka web lokal (`localhost`) di atas framework **Web Plan** agar siapa pun — termasuk pengguna yang belum pernah ngoding atau belum terbiasa memakai terminal — dapat merencanakan website atau aplikasi lewat browser.

## Apa yang Dilakukan Web Plan Studio?

1. Membantu Anda membuat folder proyek resmi Web Plan tanpa mengetik perintah terminal.
2. Memberikan rekomendasi **Skala Paket** (`Lite`, `Standard`, atau `Full`) berdasarkan cerita ide Anda.
3. Menghubungkan **AI Agent** pilihan Anda (baik lewat **Connect Existing Agent** maupun **Launch Agent**).
4. Menampilkan **Ruang Wawancara** agar AI bertanya satu hal per giliran dengan pilihan jelas, tombol **Belum tahu**, **Minta rekomendasi AI**, **Lainnya**, serta jawaban bebas.
5. Menyusun dan memperbarui dokumen Markdown di `projects/<nama-proyek>/` sambil menjaga template, melacak konflik edit, dan menyimpan riwayat snapshot.
6. Memeriksa konsistensi, meminta **Persetujuan Eksplisit** Anda atas keputusan dan dokumen, lalu membuat **Paket Siap Coding (Handoff)** terverifikasi.

---

## Cara Instalasi & Menjalankan di Windows

### Langkah 1 — Setup Pertama Kali
Buka PowerShell di folder repository `Web Plan`:

```powershell
.\scripts\setup-studio.ps1
```

*(Jika muncul masalah ExecutionPolicy untuk `npm`, script ini sudah memakai `npm.cmd` agar aman).*

### Langkah 2 — Menjalankan Studio
```powershell
.\scripts\start-studio.ps1
```
Atau jalankan langsung lewat Python virtual environment:
```powershell
.\.venv\Scripts\python.exe -B -m web_plan_studio start
```

Browser akan terbuka otomatis ke alamat lokal seperti `http://127.0.0.1:8765/?bootstrap=<token>`. Simpan sesi tetap berjalan di terminal tersebut selama Anda memakai Studio.

Untuk menghentikan server: tekan `Ctrl+C` di terminal, atau jalankan dari terminal lain:
```powershell
.\.venv\Scripts\python.exe -B -m web_plan_studio stop
```

---

## Alur Pemakaian dari Nol sampai Siap Coding

1. **Beranda (Dashboard):** Lihat proyek sebelumnya atau klik **Buat Proyek Baru**.
2. **Buat Proyek Baru:**
   - Masukkan nama proyek (mis. *Toko Kue Harmoni*).
   - Ceritakan ide aplikasi dengan bahasa sehari-hari.
   - Klik **Minta Rekomendasi Skala Paket dari Ide Ini** jika bingung memilih `Lite`, `Standard`, atau `Full`.
   - Klik **Periksa Rencana Folder Proyek**, cek pratinjau, lalu konfirmasi pembuatan proyek.
3. **Hubungkan AI Agent:**
   - Pilih **Connect Existing Agent** bila Anda sudah membuka AI IDE/CLI (Antigravity, Cursor, Claude Code, Codex, dll.). Salin konfigurasi MCP + pesan pembuka ke agent Anda.
   - Atau pilih **Launch Agent** bila ada agent CLI terpasang & sudah login yang ingin dijalankan otomatis dari Studio.
4. **Ruang Wawancara:**
   - Jawab pertanyaan satu per satu. Bila bingung, tekan **Belum tahu** atau **Minta rekomendasi AI**.
   - Anda bisa menekan **Jeda** kapan saja dan **Lanjutkan** nanti tanpa kehilangan progres.
5. **Dokumen Rencana:**
   - Dokumen dikelompokkan dalam 5 tahap yang mudah dipahami.
   - Anda bisa membaca, mengedit manual (dengan deteksi konflik otomatis), melihat riwayat versi, atau meminta AI membantu merevisi.
6. **Tinjau & Setujui:**
   - Setujui atau tolak usulan keputusan dari AI, periksa daftar `[ASUMSI]`, setujui setiap dokumen wajib, lalu kunci persetujuan sidik jari proyek.
7. **Paket Siap Coding (Handoff):**
   - Pastikan status kesiapan berwarna hijau (**READY**).
   - Klik **Lihat Pratinjau Isi Paket**, ketik frasa konfirmasi, lalu buat & verifikasi paket handoff.
