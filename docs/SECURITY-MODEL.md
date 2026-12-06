# Model Keamanan Lokal — Web Plan Studio

Web Plan Studio dijalankan di komputer pengguna dan mengelola file proyek serta subprocess agent. Oleh karena itu, kontrol keamanan berikut diterapkan secara default:

1. **Localhost-Only Default:** Server hanya bind ke `127.0.0.1`. Host non-loopback ditolak kecuali dua flag eksplisit `--allow-lan --i-understand-lan-risk` diberikan bersamaan.
2. **Validasi Host & Origin:** Middleware HTTP memverifikasi header `Host` (mencegah serangan DNS rebinding) dan menolak header `Origin` lintas domain dengan status `403`.
3. **Autentikasi Sesi & CSRF:**
   - Setiap kali server menyala, diterbitkan `studio_token` acak kriptografis.
   - Browser menukar token bootstrap menjadi cookie sesi `HttpOnly; SameSite=Strict` + `csrf_token`.
   - Seluruh operasi mutasi browser (`POST`, `PUT`, `PATCH`, `DELETE`) wajib menyertakan header `X-CSRF-Token` yang cocok.
4. **Isolasi Token Agent Bridge:** Endpoint `/api/bridge/*` memakai Bearer token unik per sesi yang hanya disimpan sebagai hash SHA-256 di SQLite (`agent_token_hash`) dan dibandingkan memakai `hmac.compare_digest`. Token sesi A ditolak (`403`) bila mengakses sesi B.
5. **Pembatasan Workspace & Anti-Traversal:** Seluruh akses path dokumen melewati `safe_resolve_within()` yang menolak `..`, path absolut, drive Windows (`C:\...`), null byte, nama device terlarang Windows (`CON`, `NUL`, dll.), serta menolak **symlink dan reparse point / junction** pada setiap segmen path.
6. **Deteksi Konflik & Penulisan Atomik:** Pembaruan dokumen memakai penulisan atomik lewat `<project>/.web-plan/tmp/` dan menolak overwrite diam-diam bila SHA-256 disk berubah (HTTP `409`).
7. **Keamanan Subprocess:** Tidak ada `shell=True`, tidak ada terminal mentah ke frontend, dan argumen subprocess divalidasi lewat allowlist executable serta bebas karakter kontrol.
8. **Redaksi & Pemblokiran Secret:** Pola kredensial dari `scripts/web_plan_validator.py` serta token aktif Studio disaring dari log, stderr subprocess, dan pesan error; penulisan secret ke dokumen ditolak.
9. **Batas Ukuran Request & Pembersihan Shutdown:** Request dibatasi maksimal 2 MiB (`413`), pertanyaan memiliki timeout, dan seluruh proses anak ditutup pada shutdown lifespan FastAPI.
