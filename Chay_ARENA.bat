@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================
echo   ARENA - Quan ly giai dau Lien Quan Mobile (Sinh vien)
echo ========================================================

set "PY_CMD="
for %%P in ("py -3" "python" "python3") do (
    if not defined PY_CMD (
        %%~P -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1
        if !errorlevel! equ 0 set "PY_CMD=%%~P"
    )
)

if not defined PY_CMD (
    echo [LOI] Khong tim thay Python 3.11 tro len.
    echo Hay cai Python 3.11+ tu https://www.python.org/downloads/ va tich chon "Add Python to PATH".
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Dang tao moi truong ao .venv...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [LOI] Khong the tao moi truong ao .venv.
        pause
        exit /b 1
    )
)

echo Dang kiem tra va cai dat thu vien...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo [LOI] Cai thu vien that bai. Can ket noi Internet trong lan chay dau tien.
    pause
    exit /b 1
)

set "PORT=5000"
".venv\Scripts\python.exe" -c "import socket,sys; s=socket.socket(); r=s.connect_ex(('127.0.0.1',5000)); s.close(); sys.exit(0 if r!=0 else 1)" >nul 2>&1
if errorlevel 1 set "PORT=5001"

echo.
echo Dang khoi dong ARENA tai http://127.0.0.1:%PORT%
echo Giu cua so nay mo khi su dung. Nhan Ctrl+C de dung.
echo.
start "" "http://127.0.0.1:%PORT%"
".venv\Scripts\python.exe" run.py --demo --port %PORT%
pause
