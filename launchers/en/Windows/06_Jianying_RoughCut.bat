@echo off
chcp 65001 >nul
cd /d "%~dp0..\..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   GyroRoughCut - Jianying Pro Timeline Rough Cut
echo   (Note: draft encryption varies by version; tested on macOS 12.1.0)
echo ========================================================
echo.

%PY% -c "import numpy, Crypto" >nul 2>&1
if errorlevel 1 (
  echo [Note] Required Python packages are missing (one-time setup).
  set /p "INSTALL_ANS=Type y and press Enter to install automatically (Enter alone to cancel): "
  if /i not "%INSTALL_ANS%"=="y" (
    echo Cancelled.
    pause
    exit /b 1
  )
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 %PY% -m pip install -r requirements.txt
)

%PY% jianying_gyro_roughcut.py --lang en --list
echo.
echo Choose a draft to rough-cut:
echo   - Press Enter directly       = most recently modified draft
echo   - Enter a number (e.g. 2)    = pick from the list above
echo   - Paste a draft folder path  = exact draft folder
echo.
set /p "DRAFT=Your choice: "

tasklist /FI "IMAGENAME eq JianyingPro.exe" | find /I "JianyingPro.exe" >nul
if not errorlevel 1 (
  echo.
  echo Jianying Pro is running. It must be closed before writing back.
  set /p "KILL_ANS=Type y and press Enter to close Jianying Pro and continue (Enter to cancel): "
  if /i not "%KILL_ANS%"=="y" (
    echo Cancelled. Draft unchanged.
    pause
    exit /b 0
  )
  taskkill /IM JianyingPro.exe /T /F >nul 2>&1
  %PY% -c "import time; time.sleep(3)"
)

echo.
if "%DRAFT%"=="" (
  %PY% jianying_gyro_roughcut.py --apply --lang en
) else (
  echo %DRAFT%| findstr /r "^[0-9][0-9]*$" >nul
  if not errorlevel 1 (
    %PY% jianying_gyro_roughcut.py --index %DRAFT% --apply --lang en
  ) else (
    %PY% jianying_gyro_roughcut.py "%DRAFT%" --apply --lang en
  )
)
echo.
echo Open Jianying Pro manually to review. Original draft backed up in .gyro_backup folder.
pause
