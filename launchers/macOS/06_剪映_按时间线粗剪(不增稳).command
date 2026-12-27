#!/bin/zsh
# 剪映：按时间线绑定素材的陀螺仪做出入点粗剪（不增稳 / 零渲染）
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"
clear
echo ""
echo "=== 剪映时间线 · 陀螺仪出点粗剪（不增稳 / 零渲染）==="
echo ""
if ! "$PY" -c "import numpy, Crypto" >/dev/null 2>&1; then
  echo "[错误] 缺少依赖。请运行：$PY -m pip install -r \"$ROOT/requirements.txt\""
  echo "按任意键关闭..."
  read -k 1
  exit 1
fi
if [ -n "$1" ] && [ -d "$1" ]; then
  DRAFT="$1"
else
  echo "可用草稿："
  "$PY" "$ROOT/jianying_gyro_roughcut.py" --list | head -n 15
  echo ""
  echo "输入草稿序号或名称（直接回车 = 最近修改的草稿）："
  read -r ANS
  if [ -z "$ANS" ]; then
    DRAFT=""
  elif [[ "$ANS" =~ ^[0-9]+$ ]]; then
    DRAFT=$("$PY" "$ROOT/jianying_gyro_roughcut.py" --list | sed -n "$((ANS+1))p" | awk -F'  ' '{print $NF}' | xargs)
  else
    DRAFT="$ANS"
  fi
fi
if pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1; then
  echo ""
  echo "剪映正在运行。写回草稿前需完全退出（避免内存状态覆盖结果），完成后自动重开。是否退出？[y/N]"
  read -k 1 CONFIRM
  echo ""
  if [[ "$CONFIRM" == "y" || "$CONFIRM" == "Y" ]]; then
    osascript -e 'tell application "VideoFusion-macOS" to quit' >/dev/null 2>&1 || true
    for i in {1..10}; do
      pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1 || break
      sleep 1
    done
  else
    echo "已取消，原草稿未改动。"
    echo "按任意键关闭窗口..."
    read -k 1
    exit 0
  fi
fi
echo ""
if [ -n "$DRAFT" ]; then
  "$PY" "$ROOT/jianying_gyro_roughcut.py" "$DRAFT" --apply
else
  "$PY" "$ROOT/jianying_gyro_roughcut.py" --apply
fi
RET=$?
echo ""
if [ "$RET" -eq 0 ]; then
  open -a "/Applications/VideoFusion-macOS.app" >/dev/null 2>&1 || true
  echo "剪映已重新打开，进入对应草稿即可看到粗剪好的时间线。"
  echo "原草稿已自动备份在草稿目录的 .gyro_backup/ 内。"
  REPORT="$(ls -t ~/Desktop/剪映时间线_陀螺仪粗剪报告_*.csv 2>/dev/null | head -n 1)"
  [ -n "$REPORT" ] && open -R "$REPORT"
else
  echo "未写回草稿（返回码 $RET），请查看上方提示。"
fi
echo ""
echo "按任意键关闭窗口..."
read -k 1
exit $RET
