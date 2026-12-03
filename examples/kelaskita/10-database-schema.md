# 10 — Database Schema (Struktur Data)

- **Status:** `DISETUJUI`
- **Tier:** Lewati (`Lite`), Wajib (`Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Data disimpan:** Akun pengguna, daftar kelompok, keanggotaan kelompok, tugas, komentar progres & tautan bukti.
- **Visibilitas:** Hanya pengguna yang tergabung dalam kelompok yang sama yang bisa melihat tugas dan progres kelompok tersebut.
- **Penghapusan:** Hanya Ketua kelompok yang boleh menghapus tugas.

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Diagram Relasi Entitas (ERD — Mermaid)
```mermaid
erDiagram
    USERS ||--o{ GROUP_MEMBERS : joins
    GROUPS ||--o{ GROUP_MEMBERS : has
    GROUPS ||--o{ TASKS : contains
    USERS ||--o{ TASKS : assigned_to
    TASKS ||--o{ TASK_COMMENTS : has
    USERS ||--o{ TASK_COMMENTS : writes
```

### 2. Daftar Tabel & Field

#### Tabel: `users`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `name` | `varchar(80)` | `NOT NULL` | Nama lengkap |
| `email` | `varchar(255)` | `UNIQUE, NOT NULL` | Email login (lowercase) |
| `password_hash` | `text` | `NOT NULL` | Hash bcrypt |
| `account_type` | `enum(STUDENT, LECTURER)` | `NOT NULL` | Jenis akun saat daftar |
| `created_at` | `timestamp` | `NOT NULL` | Waktu daftar |

#### Tabel: `groups`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `title` | `varchar(100)` | `NOT NULL` | Nama kelompok |
| `course_name` | `varchar(80)` | `NOT NULL` | Nama mata kuliah |
| `join_code` | `varchar(6)` | `UNIQUE, NOT NULL` | Kode undangan 6 karakter |
| `created_by` | `uuid` | `FK -> users.id` | Pembuat kelompok |
| `created_at` | `timestamp` | `NOT NULL` | Waktu dibuat |

#### Tabel: `group_members`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `group_id` | `uuid` | `FK -> groups.id (CASCADE)` | Kelompok |
| `user_id` | `uuid` | `FK -> users.id (CASCADE)` | Pengguna |
| `role` | `enum(LEADER, MEMBER, LECTURER)` | `NOT NULL` | Peran dalam kelompok |
| `joined_at` | `timestamp` | `NOT NULL` | Waktu bergabung |

*Unique constraint:* `(group_id, user_id)` agar pengguna tidak bisa bergabung dua kali di kelompok yang sama.

#### Tabel: `tasks`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `group_id` | `uuid` | `FK -> groups.id (CASCADE)` | Kelompok pemilik tugas |
| `title` | `varchar(120)` | `NOT NULL` | Judul tugas |
| `description` | `text` | `NULL` | Detail tambahan |
| `assignee_id` | `uuid` | `FK -> users.id` | Penanggung jawab |
| `status` | `enum(TODO, IN_PROGRESS, DONE)` | `NOT NULL, DEFAULT TODO` | Status progres |
| `due_date` | `date` | `NOT NULL` | Tenggat waktu |
| `created_at` | `timestamp` | `NOT NULL` | Waktu dibuat |
| `updated_at` | `timestamp` | `NOT NULL` | Terakhir diperbarui |

#### Tabel: `task_comments`
| Kolom | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | `uuid` | `PK` | Identifier unik |
| `task_id` | `uuid` | `FK -> tasks.id (CASCADE)` | Tugas terkait |
| `author_id` | `uuid` | `FK -> users.id` | Penulis komentar |
| `body` | `text` | `NOT NULL` | Catatan progres / evaluasi |
| `evidence_url` | `text` | `NULL` | Link bukti (Google Drive/GitHub/dll.) |
| `created_at` | `timestamp` | `NOT NULL` | Waktu dikirim |

### 3. Index & Kebijakan Akses
- **Index:** `groups(join_code)`, `tasks(group_id, status)`, `tasks(assignee_id)`, `task_comments(task_id)`.
- **Ownership Check:** Setiap query pada `groups`, `tasks`, dan `task_comments` wajib memverifikasi bahwa `session.userId` terdaftar di `group_members` untuk `group_id` terkait.
