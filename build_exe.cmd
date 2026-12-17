@echo off
rem ---------------------------------------------------------------------------
rem  Build "TeX Diff Viewer.exe" (Windows).
rem  Part of TeX Diff Viewer - Copyright (c) 2026 Aleksandr Kaplun, MIT License.
rem
rem  Double-click this file, or run it in a terminal in the project folder:
rem      build_exe.cmd              (pauses at the end so the window stays open)
rem      build_exe.cmd --no-pause   (for use from other scripts)
rem
rem  Steps: create .venv if missing, install PyInstaller, run the unit tests,
rem  build a single-file windowed executable that includes the licence,
rem  credits and user guide, with version information in its file properties.
rem  Result: dist\TeX Diff Viewer.exe
rem ---------------------------------------------------------------------------
setlocal EnableExtensions
set "RC=0"
cd /d "%~dp0"
title Building TeX Diff Viewer

if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Creating virtual environment .venv ...
    py -3 -m venv .venv 2>nul || python -m venv .venv
    if errorlevel 1 goto :fail
) else (
    echo [1/4] Using existing virtual environment .venv
)
set "PY=%~dp0.venv\Scripts\python.exe"

echo [2/4] Checking build dependencies ...
"%PY%" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 goto :fail

echo [3/4] Running the unit tests ...
"%PY%" -m unittest discover -s tests -t . -q
if errorlevel 1 goto :fail

echo [4/4] Building the executable with PyInstaller ...
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "TeX Diff Viewer" ^
    --version-file "%~dp0packaging\version_info.txt" ^
    --add-data "%~dp0LICENSE;." ^
    --add-data "%~dp0CREDITS.md;." ^
    --add-data "%~dp0docs\USER_GUIDE.md;docs" ^
    --distpath "%~dp0dist" ^
    --workpath "%TEMP%\TeXDiffViewer-build" ^
    --specpath "%TEMP%\TeXDiffViewer-build" ^
    "%~dp0main.py"
if errorlevel 1 goto :fail

echo.
echo Build finished:
echo     "%~dp0dist\TeX Diff Viewer.exe"
goto :end

:fail
set "RC=1"
echo.
echo BUILD FAILED - see the messages above.
echo If the error mentions access to the .exe, close the running viewer and try again.

:end
if /i not "%~1"=="--no-pause" pause
exit /b %RC%
