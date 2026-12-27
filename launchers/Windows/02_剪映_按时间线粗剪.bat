@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
set "PY=python"
where python >nul 2>&1
if errorlevel 1 set "PY=py -3"

echo ========================================================
echo   剪映专业版 - 按时间线自动粗剪（Windows）
echo ========================================================
echo.

%PY% -c "import numpy, Crypto" >nul 2>&1
if errorlevel 1 (
  echo [提示] 电脑还缺运行小组件（只需第一次安装）。
  set /p "INSTALL_ANS=输入 y 后按回车自动安装（直接回车取消）: "
  if /i not "%INSTALL_ANS%"=="y" (
    echo 已取消。
    pause
    exit /b 1
  )
  %PY% -m pip install --user -r requirements.txt
  if errorlevel 1 %PY% -m pip install -r requirements.txt
  %PY% -c "import numpy, Crypto" >nul 2>&1
  if errorlevel 1 (
    echo [安装未成功] 请确认已安装 Python 3 并勾选 Add to PATH，或截图报错反馈。
    pause
    exit /b 1
  )
)

%PY% jianying_gyro_roughcut.py --list
echo.
echo 请选择要剪的草稿（注意：仅在你当前安装的剪映版本支持离线解密的机器上生效）：
echo   - 直接按回车 = 剪最近修改的草稿
echo   - 输入上面序号（如 2）后按回车
echo   - 或把草稿文件夹路径粘贴进来后按回车
echo.
set /p "DRAFT=你的选择: "

tasklist /FI "IMAGENAME eq JianyingPro.exe" | find /I "JianyingPro.exe" >nul
if not errorlevel 1 (
  echo.
  echo 检测到剪映正在运行。写回草稿前必须先完全退出剪映（否则会被自动还原）。
  set /p "KILL_ANS=输入 y 按回车自动关闭剪映并继续（直接回车取消）: "
  if /i not "%KILL_ANS%"=="y" (
    echo 已取消，草稿未改动。
    pause
    exit /b 0
  )
  taskkill /IM JianyingPro.exe /T /F >nul 2>&1
  %PY% -c "import time; time.sleep(3)"
)

echo.
if "%DRAFT%"=="" (
  %PY% jianying_gyro_roughcut.py --apply
) else (
  echo %DRAFT%| findstr /r "^[0-9][0-9]*$" >nul
  if not errorlevel 1 (
    %PY% jianying_gyro_roughcut.py --index %DRAFT% --apply
  ) else (
    %PY% jianying_gyro_roughcut.py "%DRAFT%" --apply
  )
)
echo.
echo 如果上方显示写回成功，请手动打开剪映并进入刚才的草稿查看。
echo 原草稿已自动备份在草稿目录的 .gyro_backup 文件夹中。
pause
