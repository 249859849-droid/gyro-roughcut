@echo off
rem GyroRoughCut - Double-click launcher for Windows (pure ASCII + CRLF, calls src\menu.py)
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set "PY="

rem Prefer official Python launcher 'py -3' to avoid Microsoft Store stub
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>&1
  if not errorlevel 1 set "PY=py -3"
)
if "%PY%"=="" (
  where python >nul 2>&1
  if not errorlevel 1 (
    python -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>&1
    if not errorlevel 1 set "PY=python"
  )
)
if "%PY%"=="" (
  where python3 >nul 2>&1
  if not errorlevel 1 (
    python3 -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >nul 2>&1
    if not errorlevel 1 set "PY=python3"
  )
)

if "%PY%"=="" goto NO_PYTHON

%PY% -X utf8 src\menu.py %*
echo.
echo ========================================================
echo   Session finished. Press any key to close this window.
echo ========================================================
pause >nul
exit /b 0

:NO_PYTHON
echo ========================================================
echo   [GyroRoughCut] Python 3 is NOT installed (or missing from PATH).
echo.
echo   Please do this ONE-TIME 2-minute setup:
echo     1. Go to: https://www.python.org/downloads/windows/
echo     2. Download Windows installer (64-bit) and run it.
echo     3. On the FIRST screen, CHECK the box:
echo        [x] Add python.exe to PATH
echo     4. Click Install Now, then re-open Windows.bat.
echo ========================================================
echo.
start "" "https://www.python.org/downloads/windows/"
pause
exit /b 1
