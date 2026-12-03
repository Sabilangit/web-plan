# 08 — Design System (Token & Komponen UI)

- **Status:** `DISETUJUI`
- **Tier:** Wajib (`Lite`, `Standard`, `Full`)
- **Terakhir diperbarui:** `2026-12-03`

---

## Bagian A — Input Pengguna
- **Tema:** `[x]` Light hangat saja
- **Bentuk sudut:** `[x]` Membulat lembut (`8px–12px`)
- **Gaya tipografi:** `[x]` Kombinasi Serif (judul) + Sans-serif (isi)

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Color Tokens
| Token | Nilai Hex | Fungsi |
|---|---|---|
| `--bg-primary` | `#FAF6F0` | Latar utama krem hangat |
| `--bg-surface` | `#FFFFFF` | Panel menu / kotak informasi |
| `--text-primary` | `#231815` | Teks utama espresso gelap (kontras > 13:1) |
| `--text-muted` | `#6B5B53` | Deskripsi menu & catatan jam buka |
| `--border-default` | `#E7DDD2` | Garis pemisah antar baris menu |
| `--brand-primary` | `#9A3412` | Tombol CTA utama (Terracotta gelap, kontras > 6:1 dengan putih) |
| `--brand-hover` | `#7C2D12` | Hover tombol utama |
| `--accent-soft` | `#FEF3C7` | Latar badge `Favorit` |

### 2. Typography Scale
- **Font Heading:** `Fraunces`, `Georgia`, `serif`
- **Font Body:** `Plus Jakarta Sans`, `system-ui`, `sans-serif`

| Level | Desktop / Mobile | Weight | Line Height |
|---|---|---|---|
| `H1` | `44px / 32px` | `700` | `1.15` |
| `H2` | `28px / 24px` | `600` | `1.25` |
| `Body` | `16px / 15px` | `400` | `1.6` |
| `Price / Label` | `15px` | `600` | `1.4` |

### 3. Spacing, Radius & Komponen Inti
- **Container max-width:** `1040px`
- **Border radius:** Button `9999px` (pill lembut), Panel/Gambar `12px`
- **Aksesibilitas:** Semua gambar wajib memiliki atribut `alt` deskriptif, kontras minimal `4.5:1`, dan navigasi tab menu bisa diakses lewat keyboard.
