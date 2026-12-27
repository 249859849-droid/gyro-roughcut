#!/bin/zsh
# 达芬奇：备份当前时间线后直接初剪当前时间线（入出点内收，音频同步）
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
clear
echo ""
echo "=== 达芬奇：备份当前时间线后直接初剪当前时间线（入出点内收，音频同步） ==="
echo ""

PY="$(command -v python3 || echo /usr/bin/python3)"
if ! "$PY" -c "import numpy" >/dev/null 2>&1; then
  echo "[错误] 缺少 numpy。请先运行："
  echo "  $PY -m pip install -r \"$DIR/../../requirements.txt\""
  echo "按任意键关闭..."
  read -k 1
  exit 1
fi

"$PY" "$ROOT/gyro_roughcut.py" --mode trim_backup
RC=$?
if [ $RC -eq 3 ]; then
  echo "已中止：这条时间线已被初剪过，请回到媒体池中的原始备份时间线再运行。"
fi

echo ""
echo "按任意键关闭窗口..."
read -k 1
exit $RC
