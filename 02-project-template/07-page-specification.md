# 07 — Page Specification (Sitemap & Daftar Halaman)

- **Status:** `BELUM DIISI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `-`

---

## Bagian A — Input Pengguna

### 1. Halaman yang kemungkinan dibutuhkan
Centang yang relevan; AI akan mencocokkan dengan daftar fitur agar tidak ada fitur yang "yatim" tanpa halaman.

#### Halaman publik
- [ ] Landing / Home
- [ ] Tentang kami
- [ ] Layanan / Produk
- [ ] Detail produk / layanan
- [ ] Harga
- [ ] FAQ
- [ ] Kontak
- [ ] Blog / Artikel
- [ ] Kebijakan privasi / Ketentuan

#### Halaman akun *(lewati untuk tier `Lite` tanpa login)*
- [ ] Login
- [ ] Registrasi
- [ ] Lupa / Reset password
- [ ] Profil & Pengaturan akun

#### Halaman aplikasi *(lewati untuk tier `Lite` statis)*
- [ ] Dashboard
- [ ] Daftar data
- [ ] Detail data
- [ ] Form tambah / edit
- [ ] Notifikasi
- [ ] Laporan
- [ ] Admin panel

#### Halaman status
- [ ] 404 (Halaman tidak ditemukan)
- [ ] 403 (Akses ditolak)
- [ ] 500 (Error sistem)

### 2. Pola navigasi yang diinginkan
- [ ] Navbar atas (topbar)
- [ ] Sidebar (desktop)
- [ ] Bottom navigation (mobile)
- [ ] Tab
- [ ] Breadcrumb
- [ ] Belum tahu, minta rekomendasi AI

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Sitemap & Matriks Route
| Page ID | Route | Nama Halaman | Akses / Role | Tujuan Utama | Fitur Terkait IDs |
|---|---|---|---|---|---|
| `PAGE-01` | `/` | Home / Landing | Publik | ... | ... |
| `PAGE-02` | `/login` | Login | Publik (guest) | ... | `FEAT-01` |

### 2. Struktur Navigasi
- **Desktop:** ...
- **Mobile:** ...

### 3. Blueprint Detail Per Halaman Utama
Ulangi blok berikut untuk setiap halaman kunci:

#### `[Nama Halaman]` — `Route: /...`
- **Siapa yang boleh membuka:** ...
- **Blok/Section utama (atas ke bawah):** ...
- **Aksi utama (Primary CTA):** ...
- **Aksi sekunder:** ...
- **Empty State:** ...
- **Error State:** ...
- **Perilaku di layar HP (< 768px):** ...

### 4. SEO, Metadata & Analytics (Ringkas)
- **Halaman Publik Terindeks:** *(daftar halaman publik yang butuh `title`, `meta description`, dan Open Graph dasar; halaman internal/admin set `noindex`)*
- **Sitemap & Robots:** *(perlu `sitemap.xml` dan `robots.txt` atau tidak)*
- **Event Analytics Utama (opsional):** *(aksi kunci yang perlu dicatat, misal: klik CTA WhatsApp, submit form kontak, registrasi, checkout)*
