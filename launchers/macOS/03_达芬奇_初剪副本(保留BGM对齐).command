#!/bin/zsh
# 达芬奇：复制时间线后在副本上原位裁短，保留位置与 BGM 对齐
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
clear
echo ""
echo "=== 达芬奇：复制时间线后在副本上原位裁短，保留位置与 BGM 对齐 ==="
echo ""

PY="$(command -v python3 || echo /usr/bin/python3)"
if ! "$PY" -c "import numpy" >/dev/null 2>&1; then
  echo "[错误] 缺少 numpy。请先运行："
  echo "  $PY -m pip install -r \"$DIR/../../requirements.txt\""
  echo "按任意键关闭..."
  read -k 1
  exit 1
fi

"$PY" "$ROOT/gyro_roughcut.py" --mode inplace_copy --yes
RC=$?

echo ""
echo "按任意键关闭窗口..."
read -k 1
exit $RC
