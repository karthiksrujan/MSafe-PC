@echo off
REM ═══════════════════════════════════════════════════════
REM  MSafe PC — Build Script (Windows)
REM  Produces: dist\MSafe_PC.exe  (single-file, no installer)
REM ═══════════════════════════════════════════════════════

echo.
echo  ╔══════════════════════════════════════╗
echo  ║   MSafe PC — Building .EXE ...       ║
echo  ╚══════════════════════════════════════╝
echo.

REM ── Step 1: Check Python ──────────────────────────────
python --version >nul 2>&1
IF ERRORLEVEL 1 (
    echo [ERROR] Python not found. Download from https://python.org
    pause
    exit /b 1
)

REM ── Step 2: Install dependencies ──────────────────────
echo [1/4] Installing Python dependencies...
pip install -r requirements.txt --quiet
IF ERRORLEVEL 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

REM ── Step 3: Install PyInstaller ───────────────────────
echo [2/4] Installing PyInstaller...
pip install pyinstaller --quiet

REM ── Step 4: Build the EXE ─────────────────────────────
echo [3/4] Building MSafe_PC.exe ...

REM Check if assets directory exists, otherwise create it as blank
if not exist assets (
    mkdir assets
)

REM Build command
pyinstaller ^
    --onefile ^
    --windowed ^
    --name "MSafe_PC" ^
    --hidden-import customtkinter ^
    --hidden-import psutil ^
    --hidden-import crypto ^
    --clean ^
    main.py

IF ERRORLEVEL 1 (
    echo.
    echo [ERROR] Build failed. See above for details.
    pause
    exit /b 1
)

REM ── Step 5: Create output folders ─────────────────────
echo [4/5] Setting up output structure...
mkdir dist\logs   2>nul
mkdir dist\cache  2>nul
mkdir dist\config 2>nul

REM ── Step 6: Inno Setup Compilation ────────────────────
echo [5/5] Checking for Inno Setup Compiler (ISCC)...
where iscc >nul 2>&1
if %ERRORLEVEL% == 0 (
    echo Compiling Setup Installer Wizard...
    iscc setup.iss
    
    echo.
    echo  ╔══════════════════════════════════════════════╗
    echo  ║   BUILD SUCCESSFUL!                          ║
    echo  ║   Output: dist\MSafe_PC_Setup.exe            ║
    echo  ║   (Professional Windows Setup Wizard)        ║
    echo  ╚══════════════════════════════════════════════╝
) else (
    echo [INFO] Inno Setup Compiler (iscc) not found on PATH.
    echo Standalone executable produced at: dist\MSafe_PC.exe
    echo To build a Setup Installer Wizard, install Inno Setup:
    echo https://jrsoftware.org/isinfo.php
)

echo.
pause
