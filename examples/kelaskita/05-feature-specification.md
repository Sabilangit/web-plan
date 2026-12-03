# 05 — Feature Specification (Spesifikasi Detail Fitur)

- **Status:** `DISETUJUI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
Seluruh detail fitur telah digali melalui wawancara dan dikelompokkan menjadi 5 fitur inti (`FEAT-01` sampai `FEAT-05`) untuk versi MVP.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### `FEAT-01` — Autentikasi Pengguna
- **Prioritas:** `MUST` | **Referensi:** `REQ-01`
- **Aktor Diizinkan:** Publik (guest)
- **Halaman Terkait:** `/register`, `/login`
- **Input & Validasi:**
  | Field | Tipe | Wajib? | Aturan Validasi |
  |---|---|---|---|
  | `name` | `text` | Ya (register) | 2–80 karakter |
  | `email` | `email` | Ya | Format email valid, unik (case-insensitive) |
  | `password` | `password` | Ya | Minimal 8 karakter |
  | `account_type` | `enum` | Ya (register) | `STUDENT` atau `LECTURER` |
- **UI States:** Loading pada tombol submit, error inline bila email sudah terdaftar atau kredensial salah, redirect langsung ke `/dashboard` saat sukses.

### `FEAT-02` — Manajemen Kelompok & Kode Undangan
- **Prioritas:** `MUST` | **Referensi:** `REQ-02`
- **Aktor Diizinkan:** Mahasiswa (buat/gabung), Dosen (gabung)
- **Halaman Terkait:** `/dashboard`, `/groups/[id]`
- **Input & Validasi:**
  | Field | Tipe | Wajib? | Aturan Validasi |
  |---|---|---|---|
  | `title` | `text` | Ya | Nama kelompok/mata kuliah, 3–100 karakter |
  | `course_name` | `text` | Ya | Nama mata kuliah, 2–80 karakter |
  | `join_code` | `text` | Otomatis / input | 6 karakter alfanumerik huruf besar unik (tanpa `0/O` dan `1/I`) |
- **Business Rules:** Pembuat kelompok otomatis mendapat role `LEADER` di tabel `group_members`. Pengguna tipe `STUDENT` yang gabung lewat kode mendapat role `MEMBER`; pengguna tipe `LECTURER` otomatis mendapat role `LECTURER`.

### `FEAT-03` — Manajemen & Status Tugas
- **Prioritas:** `MUST` | **Referensi:** `REQ-03`, `REQ-04`
- **Aktor Diizinkan:** `LEADER` (CRUD penuh), `MEMBER` (ubah status tugas yang ditugaskan kepadanya)
- **Halaman Terkait:** `/groups/[id]`, `/groups/[id]/tasks/[taskId]`
- **Input & Validasi:**
  | Field | Tipe | Wajib? | Aturan Validasi |
  |---|---|---|---|
  | `title` | `text` | Ya | 3–120 karakter |
  | `description` | `textarea` | Tidak | Maks 1000 karakter |
  | `assignee_id` | `uuid` | Ya | Harus anggota (`LEADER` atau `MEMBER`) dalam kelompok yang sama |
  | `due_date` | `date` | Ya | Format `YYYY-MM-DD` |
  | `status` | `enum` | Ya | `TODO`, `IN_PROGRESS`, `DONE` (default `TODO`) |
- **UI States:** Badge merah otomatis *"Terlambat"* jika `status !== DONE` dan `due_date < hari ini`. Konfirmasi modal sebelum menghapus tugas.

### `FEAT-04` — Komentar Progres & Bukti Pengerjaan
- **Prioritas:** `MUST` | **Referensi:** `REQ-05`
- **Aktor Diizinkan:** Semua anggota kelompok (`LEADER`, `MEMBER`, `LECTURER`)
- **Halaman Terkait:** `/groups/[id]/tasks/[taskId]`
- **Input & Validasi:**
  | Field | Tipe | Wajib? | Aturan Validasi |
  |---|---|---|---|
  | `body` | `textarea` | Ya | 1–1000 karakter |
  | `evidence_url` | `url` | Tidak | Harus diawali `https://` atau `http://` |
- **Business Rules:** Komentar dari `LECTURER` otomatis diberi label badge **"Catatan Dosen"** agar mudah dibedakan oleh mahasiswa.

### `FEAT-05` — Ringkasan Progres & Rekap Kontribusi
- **Prioritas:** `MUST` | **Referensi:** `REQ-06`
- **Aktor Diizinkan:** Semua anggota kelompok (`LEADER`, `MEMBER`, `LECTURER`)
- **Halaman Terkait:** `/groups/[id]`
- **Perhitungan:**
  - Persentase progres = `(jumlah tugas DONE / total tugas) * 100%` (0% jika belum ada tugas).
  - Tabel kontribusi menampilkan per anggota: nama, total tugas ditugaskan, selesai, sedang dikerjakan, belum mulai, dan terlambat.
