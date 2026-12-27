#!/bin/zsh
# 达芬奇：只出 CSV 报告，不修改时间线
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
clear
echo ""
echo "=== 达芬奇：只出 CSV 报告，不修改时间线 ==="
echo ""

PY="$(command -v python3 || echo /usr/bin/python3)"
if ! "$PY" -c "import numpy" >/dev/null 2>&1; then
  echo "[错误] 缺少 numpy。请先运行："
  echo "  $PY -m pip install -r \"$DIR/../../requirements.txt\""
  echo "按任意键关闭..."
  read -k 1
  exit 1
fi

"$PY" "$ROOT/gyro_roughcut.py" --dry-run
RC=$?
REPORT="$(ls -t ~/Desktop/陀螺仪初剪报告_*.csv 2>/dev/null | head -n 1)"
[ -n "$REPORT" ] && open -R "$REPORT"

echo ""
echo "按任意键关闭窗口..."
read -k 1
exit $RC
