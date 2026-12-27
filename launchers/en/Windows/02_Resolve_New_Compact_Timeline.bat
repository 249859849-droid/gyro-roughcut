@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   GyroRoughCut - Resolve: New Compact Timeline
echo ========================================================
echo Original timeline is left untouched.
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

%PY% gyro_roughcut.py --mode new_compact --yes --lang en
echo.
pause
