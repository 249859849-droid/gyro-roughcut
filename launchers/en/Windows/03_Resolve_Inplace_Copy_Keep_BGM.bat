@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   GyroRoughCut - Resolve: Trim a Copy (Keep BGM Sync)
echo ========================================================
echo Duplicates the timeline and trims clips in place, keeping clip spacing.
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

%PY% gyro_roughcut.py --mode inplace_copy --yes --lang en
echo.
pause
