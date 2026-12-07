@echo off
setlocal enabledelayedexpansion

title Web Plan Studio
cd /d "%~dp0"

echo ================================================================
echo   Web Plan Studio — Launcher Otomatis Windows
echo ================================================================
echo.

set "VENV_PY=%~dp0.venv\Scripts\python.exe"

if not exist "%VENV_PY%" (
    echo [1/2] Menyiapkan Web Plan Studio untuk pertama kali...
    echo       Proses ini hanya berjalan sekali saja.
    echo.
    powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\setup-studio.ps1"
    if errorlevel 1 (
        echo.
        echo [GAGAL] Setup belum berhasil. Pastikan Python 3.11+ sudah terpasang
        echo         dan opsi "Add Python to PATH" sudah dicentang.
        echo         Lihat panduan di docs\TROUBLESHOOTING.md
        echo.
        pause
        exit /b 1
    )
    echo.
)

echo [2/2] Menjalankan Web Plan Studio dan membuka browser...
echo       Biarkan jendela ini tetap terbuka selama memakai Studio.
echo       Tekan Ctrl+C untuk berhenti.
echo.

"%VENV_PY%" -B -m web_plan_studio start --repo-root "%~dp0"
if errorlevel 1 (
    echo.
    echo [INFO] Web Plan Studio berhenti dengan kode error %errorlevel%.
    echo        Periksa pesan di atas atau baca docs\TROUBLESHOOTING.md
    echo.
    pause
    exit /b %errorlevel%
)

endlocal
