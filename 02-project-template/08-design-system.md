# 08 — Design System (Token & Komponen UI)

- **Status:** `BELUM DIISI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `-`

> Pengguna awam tidak perlu menentukan kode warna hex atau ukuran pixel sendiri. Cukup pilih preferensi di Bagian A, lalu AI menyusun token dan aturan komponen lengkap di Bagian B setelah `06-visual-direction.md` disetujui.

---

## Bagian A — Input Pengguna

- **Tema:** [ ] Light saja / [ ] Dark saja / [ ] Light & Dark / [ ] Ikuti pengaturan perangkat
- **Bentuk sudut (border radius):** [ ] Membulat lembut / [ ] Tegas / [ ] Campuran
- **Gaya tipografi:** [ ] Sans-serif modern / [ ] Serif editorial / [ ] Kombinasi / [ ] AI rekomendasikan
- **Catatan komponen khusus (opsional):** ...

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Color Tokens
| Token | Nilai (Hex / HSL) | Fungsi |
|---|---|---|
| `--bg-primary` | `#FFFFFF` | Latar utama halaman |
| `--bg-surface` | `#F8FAFC` | Latar card / panel sekunder |
| `--text-primary` | `#0F172A` | Teks utama (kontras >= 4.5:1) |
| `--text-muted` | `#475569` | Teks pendukung / caption |
| `--border-default` | `#E2E8F0` | Garis pemisah & border input |
| `--brand-primary` | `...` | Tombol aksi utama & highlight |
| `--brand-hover` | `...` | State hover tombol utama |
| `--status-success` | `#16A34A` | Pesan sukses / selesai |
| `--status-warning` | `#D97706` | Peringatan / tenggat dekat |
| `--status-danger` | `#DC2626` | Error / aksi hapus |

### 2. Typography Scale
- **Font Heading:** ... *(fallback: system-ui, sans-serif)*
- **Font Body:** ...
- **Font Monospace (jika perlu):** ...

| Level | Ukuran (Desktop / Mobile) | Weight | Line Height |
|---|---|---|---|
| `H1` | ... | ... | ... |
| `H2` | ... | ... | ... |
| `H3` | ... | ... | ... |
| `Body` | `16px / 15px` | `400` | `1.5` |
| `Small / Caption` | `13px` | `400/500` | `1.4` |

### 3. Spacing, Radius & Breakpoints
- **Skala spacing:** `4px, 8px, 12px, 16px, 24px, 32px, 48px, 64px`
- **Container max-width:** `1200px` *(sesuaikan dengan jenis web)*
- **Border radius:** Button `...`, Card `...`, Input `...`
- **Breakpoints:** Mobile `< 640px`, Tablet `640px–1024px`, Desktop `> 1024px`

### 4. Standar Komponen Inti & States
| Komponen | Varian Wajib | States Wajib | Aturan Penggunaan |
|---|---|---|---|
| Button | Primary, Secondary, Ghost, Danger | Default, Hover, Focus-visible, Disabled, Loading | Maksimal 1 Primary button per blok aksi |
| Input / Form | Text, Select, Textarea, Date, File | Default, Focus, Error, Disabled | Label selalu terlihat (bukan placeholder saja) |
| Card / List | ... | Default, Hover (jika klik), Empty | Hindari menumpuk card di dalam card |
| Modal / Dialog | Confirm, Form | Open, Escape-to-close | Trap focus & tombol batal jelas |
| Feedback | Toast, Inline Alert, Skeleton | Info, Success, Error | Setiap aksi simpan/hapus wajib ada feedback |

### 5. Aturan Aksesibilitas (WCAG 2.2 AA Minimal)
- Rasio kontras teks normal minimal `4.5:1` dan teks besar/UI minimal `3:1`.
- Semua elemen interaktif dapat diakses lewat keyboard (`Tab`, `Enter`, `Esc`) dengan `focus-visible` yang jelas.
- Ukuran target sentuh di mobile minimal `44x44px`.
