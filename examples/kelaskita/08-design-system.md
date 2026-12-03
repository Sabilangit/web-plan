# 08 — Design System (Token & Komponen UI)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Tema:** `[x]` Light saja (MVP)
- **Bentuk sudut:** `[x]` Membulat lembut (`8px–12px`)
- **Gaya tipografi:** `[x]` Sans-serif modern

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Color Tokens
| Token | Nilai Hex | Fungsi |
|---|---|---|
| `--bg-primary` | `#F8FAFC` | Latar utama halaman |
| `--bg-surface` | `#FFFFFF` | Latar panel, modal, baris tabel |
| `--text-primary` | `#0F172A` | Teks utama (kontras > 12:1) |
| `--text-muted` | `#475569` | Label pendukung, tanggal |
| `--border-default` | `#E2E8F0` | Garis pemisah & border input |
| `--brand-primary` | `#0F766E` | Primary CTA & tab aktif (Teal 700) |
| `--brand-hover` | `#115E59` | Hover Primary CTA |
| `--brand-soft` | `#CCFBF1` | Highlight lembut / badge Dosen |
| `--status-todo` | `#64748B` | Badge status `Belum` |
| `--status-progress` | `#D97706` | Badge status `Dikerjakan` |
| `--status-done` | `#16A34A` | Badge status `Selesai` |
| `--status-danger` | `#DC2626` | Badge `Terlambat`, error, tombol hapus |

### 2. Typography Scale
- **Font Heading:** `Plus Jakarta Sans`, `system-ui`, `sans-serif`
- **Font Body:** `Inter`, `system-ui`, `sans-serif`

| Level | Desktop / Mobile | Weight | Line Height |
|---|---|---|---|
| `H1` | `28px / 24px` | `700` | `1.25` |
| `H2` | `20px / 18px` | `600` | `1.3` |
| `H3` | `16px / 16px` | `600` | `1.4` |
| `Body` | `15px / 15px` | `400` | `1.55` |
| `Caption` | `13px / 13px` | `500` | `1.4` |

### 3. Spacing, Radius & Breakpoints
- **Container max-width:** `1040px` (rapi dan mudah dipindai)
- **Border radius:** Button `8px`, Input `8px`, Panel/Modal `12px`, Badge `9999px`
- **Breakpoints:** Mobile `< 640px`, Tablet `640px–1024px`, Desktop `> 1024px`

### 4. Standar Komponen Inti & States
- **Button:** Primary (`--brand-primary`), Secondary (outline `--border-default`), Danger (`--status-danger`). Wajib punya state `disabled` dan `loading`.
- **Status Selector:** Dropdown atau segmented pill dengan 3 opsi jelas (`Belum`, `Dikerjakan`, `Selesai`) dan toast konfirmasi saat berubah.
- **Toast Notification:** Muncul di kanan atas (desktop) / bawah (mobile) selama 3 detik setiap aksi berhasil/gagal.

### 5. Aturan Aksesibilitas
- Kontras teks >= `4.5:1`, semua form field memiliki `<label>` eksplisit, navigasi keyboard lengkap dengan `focus-visible:ring-2`.
