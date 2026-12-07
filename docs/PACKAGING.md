# Panduan Distribusi & Packaging Web Plan Studio

Web Plan Studio dapat dijalankan dengan 3 cara sesuai kebutuhan pengguna:

## 1. Launcher 1x Double-Click (Default Repository)
- **Windows:** klik dua kali `Buka-Web-Plan-Studio.bat`
- **macOS:** klik dua kali `Buka-Web-Plan-Studio.command`
- **Linux / macOS Terminal:** `./scripts/start-studio.sh`

Launcher akan otomatis membuat `.venv` saat pemakaian pertama kali lalu langsung membuka Studio di browser lokal.

## 2. Instalasi Global via `pipx` (Untuk Developer)
Karena `pyproject.toml` sudah menyertakan entry point `web-plan-studio` dan static build UI:

```bash
pipx install .
web-plan-studio start --repo-root /path/ke/Web-Plan
```

## 3. Paket Portable Zero-Python (PyInstaller)
Untuk membagikan Web Plan Studio ke pengguna non-teknis yang **belum memasang Python**:

### Windows
```powershell
.\scripts\build-portable.ps1
# Atau 1 file tunggal:
.\scripts\build-portable.ps1 -OneFile
```

### macOS / Linux
```bash
./scripts/build-portable.sh
# Atau 1 file tunggal:
./scripts/build-portable.sh --onefile
```

Hasil build akan berada di `dist/web-plan-studio/` dan dapat dijalankan langsung tanpa instalasi Python.
