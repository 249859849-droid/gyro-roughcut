#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  剪映专业版 · 按时间线自动粗剪（Mac）"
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

ensure_pkgs "import numpy, Crypto"

echo "正在查找电脑里的剪映草稿（按最近修改排序）..."
"$PY" "$ROOT/jianying_gyro_roughcut.py" --list
echo ""
echo "请选择你要剪的那条草稿，三种方式任选一种："
echo "  · 最省事：直接按【回车】= 剪你【最近正在修改】的那条草稿"
echo "  · 选序号：输入上面的数字（比如 2）后按【回车】"
echo "  · 指定位置：把【草稿文件夹】直接拖进这个窗口，再按【回车】"
echo ""
echo "（注意：会处理这条草稿视频主轨上的片段；剪映若开着，下一步会提示你按 y 让它自动退出并剪完自动重开）"
read -r ANS
ANS="${ANS#"${ANS%%[![:space:]]*}"}"
ANS="${ANS%"${ANS##*[![:space:]]}"}"
if [[ "$ANS" == \"*\" && "$ANS" == *\" ]]; then ANS="${ANS[2,-2]}"; fi
if [[ "$ANS" == *\\* ]]; then ANS="${(Q)ANS}"; fi

DRAFT_ARG=()
if [[ -n "$ANS" ]]; then
  if [[ "$ANS" =~ ^[0-9]+$ ]]; then
    DRAFT_ARG=("--index" "$ANS")
  else
    DRAFT_ARG=("$ANS")
  fi
fi

if pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1; then
  echo ""
  echo "检测到剪映现在还开着。需要先关掉剪映再写回（防止剪映把结果覆盖回去）。"
  echo "输入 y 按回车 = 自动帮你退出剪映 → 剪好后再自动帮你打开剪映"
  echo "其他键   = 取消本次操作（不会动你的草稿）"
  read -k 1 CONFIRM
  echo ""
  if [[ "$CONFIRM" == "y" || "$CONFIRM" == "Y" ]]; then
    osascript -e 'tell application "VideoFusion-macOS" to quit' >/dev/null 2>&1 || true
    for i in {1..12}; do
      pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1 || break
      sleep 1
    done
    if pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1; then
      echo "[提示] 剪映还没完全退出，请手动按 Command+Q 退出剪映后，再双击本脚本。"
      echo "按任意键关闭窗口..."
      read -k 1
      exit 1
    fi
  else
    echo "已取消，你的草稿完全没动。"
    echo "按任意键关闭窗口..."
    read -k 1
    exit 0
  fi
fi

echo ""
"$PY" "$ROOT/jianying_gyro_roughcut.py" "${DRAFT_ARG[@]}" --apply
RET=$?

echo ""
if [ "$RET" -eq 0 ]; then
  open -a "VideoFusion-macOS" >/dev/null 2>&1 || open -a "/Applications/VideoFusion-macOS.app" >/dev/null 2>&1 || true
  echo "========================================================"
  echo "  完成！剪映已重新打开，点进刚才那个草稿就能看到剪好的时间线。"
  echo "  原草稿已自动备份（在草稿文件夹里的 .gyro_backup 目录）。"
  echo "  不满意想还原？关掉剪映，把 .gyro_backup 里最新的备份拷回即可。"
  echo "========================================================"
  REPORT="$(ls -t ~/Desktop/剪映时间线_陀螺仪粗剪报告_*.csv 2>/dev/null | head -n 1)"
  [ -n "$REPORT" ] && open -R "$REPORT"
else
  echo "这次没有写入草稿（上方有具体原因，原草稿未动）。"
fi
echo ""
echo "按任意键关闭窗口..."
read -k 1
