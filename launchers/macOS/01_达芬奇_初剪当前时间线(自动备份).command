#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  达芬奇 · 自动备份后直接剪当前时间线"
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

"$PY" "$ROOT/gyro_roughcut.py" --mode trim_backup

echo ""
echo "========================================================"
echo "  处理结束（上面若提示已中止/未改动，请按窗口里的中文提示操作）"
echo "  按任意键关闭本窗口..."
echo "========================================================"
read -k 1
