# Troubleshooting Web Plan Studio

### 1. `npm` di PowerShell error `running scripts is disabled on this system`
Windows memblokir `npm.ps1` jika ExecutionPolicy dibatasi. Gunakan `npm.cmd` (atau `cmd /c "npm run build"`):
```powershell
npm.cmd install
npm.cmd run build
```
Script `scripts\setup-studio.ps1` sudah menggunakan `npm.cmd` secara otomatis.

### 2. Perintah `python` tidak dikenali di terminal
Pasang Python 3.11+ dengan opsi **Add Python to PATH**, atau pakai launcher `py -3` / virtual environment lokal `.venv\Scripts\python.exe`.

### 3. `Claude Code CLI` tampil `Terpasang (Perlu Login)` / `installed_unauthenticated` atau `not_installed`
Artinya program `claude.exe` belum masuk `PATH` akun Windows aktif atau belum memiliki sesi login:
- Jika `claude.exe` terpasang di folder akun lain, set environment variable `WEB_PLAN_CLAUDE_PATH` ke lokasi `claude.exe` sebelum menjalankan Studio.
- Jalankan `claude auth login` di terminal (atau atur environment variable `ANTHROPIC_API_KEY` sebelum menjalankan Studio).
- Atau gunakan **Connect Existing Agent (MCP)** jika Anda sudah login di aplikasi IDE lain.

### 4. Browser menampilkan "Sesi lokal belum terautentikasi"
Studio mewajibkan parameter `?bootstrap=<token>` pada kunjungan pertama untuk mengikat cookie sesi lokal. Salin ulang URL lengkap yang dicetak oleh terminal saat menjalankan `python -m web_plan_studio start`.

### 5. Port 8765 sedang dipakai aplikasi lain
Studio otomatis mencari port bebas berikutnya (`8766`, dst.), atau Anda dapat menentukan port sendiri:
```powershell
.\.venv\Scripts\python.exe -B -m web_plan_studio start --port 8790
```

### 6. Error konflik dokumen (HTTP 409) saat menyimpan
Terjadi bila file Markdown di `projects/<nama>/` diubah di luar Studio (misalnya lewat editor teks atau agent lain) setelah dokumen dibuka. Klik **Muat Versi Terbaru dari Disk** agar perubahan Anda tidak menimpa isi file di disk secara diam-diam.

### 7. Test `test_web_plan_validator` / `test_web_plan_integrity` di Windows berbeda pemilik repo
- Jika `TEMP` memakai path pendek Windows 8.3 (`C:\Users\ANTIGR~1\...`), samakan `TEMP` dan `TMP` ke path panjang `C:\Users\<user>\AppData\Local\Temp`.
- Jika folder repository dimiliki akun Windows lain, jalankan test dengan environment sementara `GIT_CONFIG_COUNT=1`, `GIT_CONFIG_KEY_0=safe.directory`, `GIT_CONFIG_VALUE_0=<repo-path>` tanpa mengubah konfigurasi global Git.
