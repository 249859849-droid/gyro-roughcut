#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  达芬奇 · 导出剪好的初剪 XML（可导入达芬奇 / PR / FCP）"
echo "========================================================"
echo ""

ensure_pkgs() {
  if "$PY" -c "$1" >/dev/null 2>&1; then
    return 0
  fi
  echo "[提示] 电脑还缺运行小组件（只需第一次安装，以后不用再装）。"
  echo "  自动安装请输入 y 后按回车（直接按回车 = 取消）："
  read -r INSTALL_ANS
  if [[ "$INSTALL_ANS" != "y" && "$INSTALL_ANS" != "Y" ]]; then
    echo "已取消。你也可以手动运行：$PY -m pip install -r \"$ROOT/requirements.txt\""
    echo ""
    echo "按任意键关闭窗口..."
    read -k 1
    exit 1
  fi
  echo "正在自动安装，请稍等（需要联网）..."
  "$PY" -m pip install --user -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install --break-system-packages -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install -r "$ROOT/requirements.txt"
  if ! "$PY" -c "$1" >/dev/null 2>&1; then
    echo ""
    echo "[安装未成功] 请把上面的英文报错截图发给作者或提 Issue。"
    echo "按任意键关闭窗口..."
    read -k 1
    exit 1
  fi
  echo "组件已装好，继续开始处理..."
  echo ""
}

ensure_pkgs "import numpy"

# 达芬奇首次运行：开启「允许本地外部脚本」提示
if ! "$PY" -c "import sys; sys.path.insert(0, '/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules'); sys.path.insert(0, '/Applications/DaVinci Resolve/Developer/Scripting/Modules'); import DaVinciResolveScript as dvr; s = dvr.scriptapp('Resolve'); sys.exit(0 if s else 1)" >/dev/null 2>&1; then
  echo "[提醒] 暂时还没连上达芬奇。请先确认："
  echo "  1. 达芬奇软件是打开状态，并且已经点开了一条时间线；"
  echo "  2. 达芬奇菜单 → 偏好设置 → 常规 →「外部脚本使用」选了「本地」（第一次改完建议重启一次达芬奇）。"
  echo ""
  echo "如果已经设置好了，按任意键我再连一次；不想继续请直接关窗口。"
  read -k 1
  clear
fi

"$PY" "$ROOT/gyro_roughcut.py" --xml-only
XML="$(ls -t ~/Desktop/陀螺仪初剪_*.xml 2>/dev/null | head -n 1)"
[ -n "$XML" ] && open -R "$XML"

echo ""
echo "========================================================"
echo "  处理结束（上面若提示已中止/未改动，请按窗口里的中文提示操作）"
echo "  按任意键关闭本窗口..."
echo "========================================================"
read -k 1
