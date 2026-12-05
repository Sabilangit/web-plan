# 11 — API & Integration Specification (Kontrak API & Integrasi)

- **Status:** `BELUM DIISI`
- **Tier:** Lewati (`Lite`), Opsional (`Standard`), Wajib (`Full`)
- **Terakhir diperbarui:** `-`

> **Catatan Anti-Redundansi:** Daftar layanan pihak ketiga yang dibutuhkan sudah dipilih di `09-technical-architecture.md` (Bagian A.4). Di sini cukup jelaskan **apa yang harus terjadi saat integrasi berjalan**, lalu AI menyusun kontrak API lengkapnya di Bagian B.

---

## Bagian A — Input Pengguna

### 1. Perilaku integrasi yang diinginkan
Ceritakan alur otomatis yang diinginkan (jika ada).
Contoh: *"Setelah pembayaran berhasil, status pesanan otomatis berubah jadi Lunas dan email kwitansi terkirim."*

Jawaban: ...

### 2. Apakah butuh API publik / mobile app di masa depan?
- [ ] Tidak, hanya untuk web app ini sendiri
- [ ] Ya, kemungkinan akan dipakai aplikasi mobile / integrasi eksternal
- [ ] Belum tahu

---

## Bagian B — Output Spesifikasi (Diisi AI)

### 1. Daftar Endpoint Internal / Server Actions
| API ID | Method & Path | Fungsi | Auth / Role | Request Singkat | Response Sukses | Error Umum |
|---|---|---|---|---|---|---|
| `API-01` | `POST /api/auth/login` | Login pengguna | Publik | `{ email, password }` | `200 { user }` | `401` kredensial salah |

### 2. Kontrak Integrasi Pihak Ketiga
| API ID | Layanan | Tujuan | Cara Trigger | Fallback / Jika Gagal | Batas / Rate Limit |
|---|---|---|---|---|---|
| `API-02` | [Contoh: Resend] | Kirim email reset password | User klik "Lupa Password" | Tampilkan pesan coba lagi + log error | Free tier 100/hari |

### 3. Standar Format Error API
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Pesan ramah pengguna",
    "fields": { "email": "Format email tidak valid" }
  }
}
```
