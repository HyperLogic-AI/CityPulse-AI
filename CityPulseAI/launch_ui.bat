@echo off
REM 🚀 City Pulse AI - UI Launcher (Windows)
REM ==========================================
REM Launch City Pulse AI Dashboard

setlocal enabledelayedexpansion

REM Set paths
set SCRIPT_DIR=%~dp0
set UI_DIR=%SCRIPT_DIR%ui
set PORT=%1
if "%PORT%"=="" set PORT=8000

echo ==========================================
echo 🚀 City Pulse AI - Dashboard Launcher
echo ==========================================
echo.

REM Check UI directory exists
if not exist "%UI_DIR%" (
    echo ❌ Error: UI directory not found: %UI_DIR%
    pause
    exit /b 1
)

if not exist "%UI_DIR%\index.html" (
    echo ❌ Error: index.html not found in %UI_DIR%
    pause
    exit /b 1
)

echo ✅ UI directory found: %UI_DIR%
echo.
echo 🌐 Dashboard will be available at:
echo    📍 http://localhost:%PORT%
echo.
echo 💡 Notes:
echo    • If port %PORT% is in use, try a different port
echo    • To exit: Ctrl+C
echo.
echo ==========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found
    pause
    exit /b 1
)

REM Run
cd /d "%UI_DIR%"
python -m http.server %PORT% --bind 127.0.0.1

pause
