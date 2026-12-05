# 10 — Database Schema (Struktur Data)

- **Status:** `BELUM DIISI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `-`

---

## Bagian A — Input Pengguna

### 1. Jenis data yang disimpan
- [ ] Tidak menyimpan data (statis) — *jika pilih ini, tandai dokumen sebagai `DILEWATI (TIDAK RELEVAN)`*
- [ ] Data akun pengguna
- [ ] Data transaksi / pesanan
- [ ] Data proyek / tugas / aktivitas
- [ ] File / gambar / dokumen
- [ ] Data lain: ...
- [ ] Belum tahu

### 2. Contoh data yang dikelola
Contoh: *nama pengguna, email, daftar proyek, tugas, tenggat waktu, komentar.*

Jawaban: ...

### 3. Aturan visibilitas & penghapusan data
- **Siapa yang boleh melihat data:**
  - [ ] Publik / semua orang
  - [ ] Hanya pemilik data
  - [ ] Anggota dalam tim/kelompok yang sama
  - [ ] Admin / pengelola
  - [ ] Berbeda-beda sesuai role
- **Penghapusan & ekspor data:**
  - [ ] Pengguna boleh menghapus data miliknya sendiri (soft delete / permanen)
  - [ ] Hanya admin/ketua yang boleh menghapus
  - [ ] Pengguna bisa mengunduh data (CSV/PDF)
  - [ ] Belum tahu, minta rekomendasi AI

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram Relasi Entitas (ERD — Mermaid)
```mermaid
erDiagram
    USERS ||--o{ ITEMS : owns
```

### 2. Daftar Tabel & Field
Ulangi tabel ini untuk setiap entitas utama. Beri setiap entitas ID stabil; jangan mengganti ID lama saat nama tabel berubah.

#### `DATA-01` — Tabel: `users`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `email` | `varchar(255)` | `UNIQUE, NOT NULL` | Email login |
| `role` | `enum(...)` | `NOT NULL` | Hak akses |
| `created_at` | `timestamp` | `NOT NULL` | Waktu dibuat |

### 3. Index, Relasi & Kebijakan Penghapusan
- **Index penting:** *(kolom yang sering di-filter/join)*
- **Cascade / Soft Delete:** *(apa yang terjadi jika data induk dihapus)*
- **Aturan akses tingkat baris (Row-Level Security / Ownership Check):** ...
