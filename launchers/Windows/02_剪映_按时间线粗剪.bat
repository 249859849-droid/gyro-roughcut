@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
echo === JianyingPro: gyro rough cut (no stabilization, no render) ===
echo Close JianyingPro completely before applying, or use --dry-run first.
set /p DRAFT="Draft name or path (Enter = most recent): "
if "%DRAFT%"=="" (
  python jianying_gyro_roughcut.py --apply
) else (
  python jianying_gyro_roughcut.py "%DRAFT%" --apply
)
pause
