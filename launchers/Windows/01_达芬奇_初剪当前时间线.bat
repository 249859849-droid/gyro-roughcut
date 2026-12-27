@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   DaVinci Resolve - 自动备份后剪当前时间线
echo ========================================================
echo.

%PY% -c "import numpy" >nul 2>&1
if errorlevel 1 (
  echo [提示] 电脑还缺运行小组件 numpy（只需第一次安装）。
  set /p "INSTALL_ANS=输入 y 后按回车自动安装（直接回车取消）: "
  if /i not "%INSTALL_ANS%"=="y" (
    echo 已取消。
    pause
    exit /b 1
  )
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 %PY% -m pip install -r requirements.txt
  %PY% -c "import numpy" >nul 2>&1
  if errorlevel 1 (
    echo [安装未成功] 请确认已从 python.org 安装 Python 3（安装时勾选了 Add to PATH）。
    pause
    exit /b 1
  )
)

%PY% -c "import sys, os; p1=os.path.join(os.environ.get('PROGRAMFILES', r'C:\Program Files'), 'Blackmagic Design', 'DaVinci Resolve', 'Support', 'Developer', 'Scripting', 'Modules'); p2=os.path.join(os.environ.get('PROGRAMFILES', r'C:\Program Files'), 'Blackmagic Design', 'DaVinci Resolve', 'Developer', 'Scripting', 'Modules'); sys.path.extend([p1, p2]); import DaVinciResolveScript as dvr; s=dvr.scriptapp('Resolve'); sys.exit(0 if s else 1)" >nul 2>&1
if errorlevel 1 (
  echo [提醒] 暂时没连上达芬奇，请确认：
  echo   1. 达芬奇正在运行，并且已经点开了一条时间线；
  echo   2. 达芬奇菜单 -^> 偏好设置 -^> 常规 -^>「外部脚本使用」选了「本地」（第一次改完建议重启达芬奇）。
  echo.
  pause
  cls
)

%PY% gyro_roughcut.py --mode trim_backup
echo.
echo 处理结束（若上方提示未改动，请按中文提示操作）。
pause
