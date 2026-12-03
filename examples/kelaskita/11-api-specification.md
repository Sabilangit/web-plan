# 11 — API & Integration Specification (Kontrak API & Integrasi)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Opsional (`Standard`), Wajib (`Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- Tidak ada integrasi pihak ketiga pada MVP (sesuai `09-technical-architecture.md`).
- API hanya dipakai internal oleh web app KelasKita.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Daftar Endpoint Internal (Next.js Route Handlers)
| Method & Path | Fungsi | Auth / Role | Request Singkat | Response Sukses | Error Umum |
|---|---|---|---|---|---|
| `POST /api/auth/register` | Daftar akun baru | Publik | `{ name, email, password, account_type }` | `201 { user }` + Set-Cookie | `409` email sudah terdaftar |
| `POST /api/auth/login` | Login pengguna | Publik | `{ email, password }` | `200 { user }` + Set-Cookie | `401` kredensial salah |
| `POST /api/auth/logout` | Keluar sesi | Login | - | `200 { ok: true }` | - |
| `GET /api/groups` | Daftar kelompok diikuti user | Login | - | `200 { groups }` | `401` |
| `POST /api/groups` | Buat kelompok baru | Login (`STUDENT`) | `{ title, course_name }` | `201 { group }` | `403` jika akun Dosen |
| `POST /api/groups/join` | Gabung lewat kode 6 karakter | Login | `{ join_code }` | `200 { group }` | `404` kode tidak valid, `409` sudah bergabung |
| `GET /api/groups/[id]` | Detail kelompok, tugas & rekap | Anggota Kelompok | `?status=&assigneeId=` | `200 { group, tasks, summary }` | `403` bukan anggota |
| `POST /api/groups/[id]/tasks` | Buat tugas baru | `LEADER` | `{ title, description, assignee_id, due_date }` | `201 { task }` | `403` bukan Ketua |
| `PATCH /api/groups/[id]/tasks/[taskId]` | Edit tugas / ubah status | `LEADER` (penuh) / `MEMBER` (status miliknya saja) | `{ title?, status?, due_date?, assignee_id? }` | `200 { task }` | `403` bukan pemilik/Ketua |
| `DELETE /api/groups/[id]/tasks/[taskId]` | Hapus tugas | `LEADER` | - | `200 { ok: true }` | `403` bukan Ketua |
| `POST /api/groups/[id]/tasks/[taskId]/comments` | Tambah komentar & link bukti | Anggota Kelompok | `{ body, evidence_url? }` | `201 { comment }` | `400` URL tidak valid |

### 2. Kontrak Integrasi Pihak Ketiga
- *Tidak ada pada MVP (`DEC-002`).*

### 3. Standar Format Error API
```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "Hanya ketua kelompok yang dapat menghapus tugas ini."
  }
}
```
