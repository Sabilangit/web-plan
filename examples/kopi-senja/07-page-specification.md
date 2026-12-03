# 07 — Page Specification (Sitemap & Daftar Halaman)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Halaman dibutuhkan:** Single-page landing yang sangat cepat (`/`), ditambah halaman `404` standar.
- **Navigasi:** Navbar atas ringkas berisi anchor link (`Menu`, `Cerita Kami`, `Lokasi`) + 1 tombol CTA (`Pesan via WA`).

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Sitemap & Matriks Route
| Route | Nama Halaman | Akses | Tujuan Utama |
|---|---|---|---|
| `/` | Beranda Kopi Senja | Publik | Hero, Menu ber-tab, Cerita Kedai, Lokasi & Jam Buka, CTA WhatsApp |
| `/404` | Halaman Tidak Ditemukan | Publik | Mengarahkan pengunjung kembali ke `/` |

### 2. Blueprint Section Halaman Utama (`/`)
Urutan blok dari atas ke bawah:
1. **Topbar:** Wordmark `Kopi Senja` + link anchor (`Menu`, `Cerita`, `Lokasi`) + tombol `Pesan WA`.
2. **Hero:** Headline singkat (*"Kopi Seduh Hangat untuk Menemani Soremu"*), subheadline 1 kalimat, 2 tombol (`Lihat Menu` sebagai Primary, `Pesan via WhatsApp` sebagai Secondary), dan foto utama kedai.
3. **Daftar Menu (`#menu`):** 3 tab kategori (`Kopi`, `Non-Kopi`, `Camilan`) berisi daftar teks rapi (nama menu, deskripsi 1 baris, badge `Favorit`, harga dalam `Rp`).
4. **Cerita & Fasilitas (`#cerita`):** 1 paragraf cerita singkat + 3 info praktis (Wi-Fi kencang, area colokan, parkir motor/mobil).
5. **Lokasi & Jam Buka (`#lokasi`):** Alamat lengkap, jam buka harian, embed/link Google Maps, dan blok CTA akhir untuk reservasi/pesan lewat WhatsApp.
6. **Footer:** Nama kedai, link Instagram, dan hak cipta singkat.

- **Perilaku HP (`< 768px`):** Hero menumpuk vertikal (teks lalu foto), tab menu mudah di-tap (`min-height: 44px`), dan tombol `Pesan via WhatsApp` muncul ringan di pojok kanan bawah.
