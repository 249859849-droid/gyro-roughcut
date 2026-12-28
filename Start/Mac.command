#!/bin/zsh
# GyroRoughCut - Double-click launcher for macOS (thin wrapper around src/menu.py)
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/.." && pwd)"
cd "$ROOT" || exit 1

find_python() {
  local c p
  for c in "$(command -v python3 2>/dev/null)" /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    [[ -n "$c" && -x "$c" ]] || continue
    if "$c" -c "import sys; sys.exit(0 if sys.version_info[0]==3 else 1)" >/dev/null 2>&1; then
      if "$c" -c "import numpy" >/dev/null 2>&1; then print -r -- "$c"; return 0; fi
      [[ -z "$p" ]] && p="$c"
    fi
  done
  [[ -n "$p" ]] && { print -r -- "$p"; return 0; }
  return 1
}

PY="$(find_python || true)"
if [[ -z "$PY" ]]; then
  echo "========================================================"
  echo "  未找到 Python 3，需要先安装一次（免费，约 2 分钟）："
  echo "  Python 3 is not installed yet (free, one-time setup):"
  echo "    1. 打开网址 https://www.python.org/downloads/macos/"
  echo "    2. 下载 macOS 安装包并双击安装（一路点继续/安装即可）"
  echo "    3. 装完后回到本文件夹，再次双击 Mac.command"
  echo "========================================================"
  echo ""
  read -r "?按回车键关闭窗口... (Press Enter to close)" || true
  exit 1
fi

"$PY" "$ROOT/src/menu.py" "$@"
echo ""
read -r "?窗口已结束，按回车键关闭 (Press Enter to close)..." || true
echo ""
