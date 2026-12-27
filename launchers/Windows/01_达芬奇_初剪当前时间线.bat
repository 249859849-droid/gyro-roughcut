@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
echo === DaVinci Resolve: gyro rough cut on current timeline ===
python -c "import numpy" >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Missing numpy. Run: python -m pip install -r requirements.txt
  pause
  exit /b 1
)
python gyro_roughcut.py --mode trim_backup
echo.
if errorlevel 1 echo Failed. Check that DaVinci Resolve is running and external scripting is enabled.
pause
