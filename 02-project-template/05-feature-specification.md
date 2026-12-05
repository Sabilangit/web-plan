# 05 — Feature Specification (Spesifikasi Detail Fitur)

- **Status:** `BELUM DIISI`
- **Tier:** Opsional (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `-`

---

## Bagian A — Input Pengguna

> Gunakan panduan ini saat mendiskusikan setiap fitur prioritas `MUST` dari `02-product-requirements.md`. Pengguna cukup menjelaskan dengan bahasa biasa—AI akan menyusun spesifikasi detailnya di Bagian B.

Untuk tiap fitur penting, ceritakan:
1. **Nama fitur & tujuannya:** Fitur ini membantu pengguna melakukan apa?
2. **Siapa yang boleh memakai:** Semua pengunjung / user login / role tertentu?
3. **Aksi yang bisa dilakukan:** Lihat / tambah / ubah / hapus / cari / unggah / unduh / setujui?
4. **Data yang dimasukkan:** Field apa saja yang perlu diisi?
5. **Hasil yang diharapkan:** Apa yang langsung terlihat setelah sukses?
6. **Jika terjadi kesalahan:** Pesan error seperti apa, apakah input perlu dipertahankan agar tidak hilang?
7. **Contoh penggunaan nyata:** Ceritakan satu skenario singkat.

---

## Bagian B — Output Spesifikasi (Diisi AI)

> Duplikasi blok di bawah untuk setiap fitur prioritas `MUST` (dan `SHOULD` yang disepakati). Format ini dirancang agar langsung dapat diimplementasikan AI Coding Agent.

### `FEAT-01` — [Nama Fitur]
- **Prioritas:** `MUST` | **Referensi Requirement:** `REQ-01`
- **User Flow IDs:** `FLOW-01`
- **Aktor / Role Diizinkan:** ...
- **Halaman Terkait IDs:** `PAGE-01` *(sesuai `07-page-specification.md`)*
- **Data IDs:** `DATA-01` *(sesuai `10-database-schema.md`)*
- **API IDs:** `API-01` *(sesuai `11-api-specification.md`, jika relevan)*
- **Ringkasan Tujuan:** ...

#### Input & Aturan Validasi
| Field | Tipe | Wajib? | Aturan Validasi |
|---|---|---|---|
| [nama_field] | [text/email/date/file] | [Ya/Tidak] | [Min/max karakter, format, unik] |

#### Business Rules & Permission
- ...

#### UI States Wajib
- **Loading:** ...
- **Empty:** ...
- **Success:** ...
- **Error:** ...

#### Acceptance Criteria Singkat
- [ ] ...
