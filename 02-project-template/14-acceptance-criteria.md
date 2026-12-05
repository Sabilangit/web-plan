# 14 — Acceptance Criteria (Kriteria Penerimaan & Uji)

- **Status:** `BELUM DIISI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `-`

---

## Bagian A — Input Pengguna

### 1. Apa yang paling menentukan website ini dianggap berhasil?
- [ ] Semua fitur prioritas `MUST` berfungsi tanpa error
- [ ] Tampilan rapi dan sesuai konsep desain yang disetujui
- [ ] Mudah digunakan orang awam tanpa perlu panduan panjang
- [ ] Cepat dibuka dan ringan
- [ ] Aman dan hak akses sesuai role
- [ ] Nyaman dipakai di layar HP (mobile responsive)
- [ ] Lainnya: ...

### 2. Siapa yang akan menguji sebelum rilis?
- [ ] Saya sendiri
- [ ] Tim internal
- [ ] Calon pengguna nyata (UAT kecil)
- [ ] Klien / pemilik proyek
- [ ] Belum ditentukan

---

## Bagian B — Output Spesifikasi (Diisi AI)

> Setiap fitur `MUST` di `02-product-requirements.md` / `05-feature-specification.md` wajib memiliki minimal 1 skenario **Happy Path** dan 1 skenario **Error / Edge Case** menggunakan format `Given / When / Then`.

### 1. Skenario Uji Fungsional
| ID Uji | Requirement IDs | Feature IDs | Skenario (`Given / When / Then`) | Hasil Diharapkan |
|---|---|---|---|---|
| `AC-01` | `REQ-01` | `FEAT-01` | **Given** ... **When** ... **Then** ... | ... |

### 2. Checklist Kualitas Global (Sebelum Rilis)
- [ ] **Responsive:** Tidak ada horizontal overflow di layar mobile (`360px`) maupun desktop (`1440px`).
- [ ] **States:** Semua halaman & aksi penting menangani state `loading`, `empty`, dan `error`.
- [ ] **Aksesibilitas:** Navigasi keyboard berfungsi, kontras warna memenuhi `08-design-system.md`.
- [ ] **Keamanan:** Akses tanpa login / role salah ditolak di server (khusus `Standard` / `Full`).
- [ ] **Konten & Aset:** Tidak ada teks dummy (*Lorem Ipsum*) atau placeholder gambar tersisa; aset dan copywriting utama sudah terpasang.
- [ ] **SEO & Metadata:** Halaman publik memiliki `title`, `meta description`, favicon, dan Open Graph dasar.
- [ ] **Anti-Patterns:** Tidak melanggar larangan keras di `00-global-context/04-anti-patterns.md`.
