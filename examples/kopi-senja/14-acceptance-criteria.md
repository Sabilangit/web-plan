# 14 — Acceptance Criteria (Kriteria Penerimaan & Uji)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Prioritas kualitas:** Cepat dibuka di HP, semua menu & harga terbaca jelas, tombol WhatsApp dan Google Maps berfungsi dengan benar.
- **Penguji:** Pemilik kedai langsung di HP Android & iPhone.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Skenario Uji Fungsional
| ID Uji | Bagian | Skenario (`Given / When / Then`) | Hasil Diharapkan |
|---|---|---|---|
| `AC-01` | Daftar Menu | **Given** pengunjung di halaman `/`, **When** menekan tab `Kopi`, `Non-Kopi`, lalu `Camilan`, **Then** daftar menu langsung berganti tanpa reload halaman dan menampilkan nama + harga dengan rapi. | Switching kategori instan & akurat |
| `AC-02` | CTA WhatsApp | **Given** pengunjung menekan tombol `Pesan via WhatsApp`, **When** link terbuka, **Then** diarahkan ke `https://wa.me/<nomor-kedai>?text=...` dengan teks sapaan otomatis berbahasa Indonesia. | Chat WhatsApp siap kirim |
| `AC-03` | Lokasi Maps | **Given** pengunjung di seksi `#lokasi`, **When** menekan tombol `Buka di Google Maps`, **Then** membuka tab baru mengarah ke koordinat/URL Google Maps kedai. | Navigasi peta bekerja |
| `AC-04` | Responsivitas | **Given** halaman dibuka di layar `360px` (HP) dan `1440px` (Desktop), **When** di-scroll dari atas sampai footer, **Then** tidak ada horizontal overflow, teks terpotong, atau gambar gepeng. | Layout rapi di semua layar |

### 2. Checklist Kualitas Global
- [ ] Skor performa mobile cepat (gambar terkompresi WebP/lazy-load untuk gambar di bawah lipatan).
- [ ] Tag `<title>`, meta description, dan Open Graph terisi untuk preview rapi saat link dibagikan ke WhatsApp/Instagram.
