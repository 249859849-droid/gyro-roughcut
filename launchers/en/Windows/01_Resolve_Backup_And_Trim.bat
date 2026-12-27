@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   GyroRoughCut - Resolve: Backup & Trim Current Timeline
echo ========================================================
echo.

%PY% -c "import numpy" >nul 2>&1
if errorlevel 1 (
  echo [Note] Python package numpy is missing (one-time setup).
  set /p "INSTALL_ANS=Type y and press Enter to install automatically (Enter alone to cancel): "
  if /i not "%INSTALL_ANS%"=="y" (
    echo Cancelled.
    pause
    exit /b 1
  )
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 %PY% -m pip install -r requirements.txt
)

%PY% -c "import sys, os; p1=os.path.join(os.environ.get('PROGRAMFILES', r'C:\Program Files'), 'Blackmagic Design', 'DaVinci Resolve', 'Support', 'Developer', 'Scripting', 'Modules'); p2=os.path.join(os.environ.get('PROGRAMFILES', r'C:\Program Files'), 'Blackmagic Design', 'DaVinci Resolve', 'Developer', 'Scripting', 'Modules'); sys.path.extend([p1, p2]); import DaVinciResolveScript as dvr; s=dvr.scriptapp('Resolve'); sys.exit(0 if s else 1)" >nul 2>&1
if errorlevel 1 (
  echo [Reminder] Could not connect to DaVinci Resolve. Please check:
  echo   1. Resolve is running and a timeline is open;
  echo   2. Preferences -^> General -^> "External scripting using" is set to "Local" (restart Resolve after changing).
  echo.
  pause
  cls
)

%PY% gyro_roughcut.py --mode trim_backup --lang en
echo.
echo Exit code 3 means timeline was already trimmed (switch back to backup timeline first). Exit code 2 means Resolve connection failed.
pause
