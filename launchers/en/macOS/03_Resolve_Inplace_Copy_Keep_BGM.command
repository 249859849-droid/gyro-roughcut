#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  GyroRoughCut - Resolve: Trim a Copy (Keep BGM Sync)"
echo "========================================================"
echo ""
echo "Duplicates the timeline and trims clips in place, keeping clip spacing and BGM alignment."
echo ""

if ! "$PY" -c "import numpy" >/dev/null 2>&1; then
  echo "[Note] Required Python package (numpy) is missing (one-time setup)."
  echo "  Type y and press Enter to install automatically (Enter alone to cancel):"
  read -r INSTALL_ANS
  if [[ "$INSTALL_ANS" != "y" && "$INSTALL_ANS" != "Y" ]]; then
    echo "Cancelled. Manual install: $PY -m pip install -r \"$ROOT/requirements.txt\""
    echo "Press any key to close..."; read -k 1; exit 1
  fi
  "$PY" -m pip install --user -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install --break-system-packages -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install -r "$ROOT/requirements.txt"
fi

"$PY" "$ROOT/gyro_roughcut.py" --mode inplace_copy --yes --lang en "$@"
RET=$?

echo ""
if [ "$RET" -ne 0 ]; then
  echo "Exit code $RET (2 = cannot connect to Resolve: open Resolve + a timeline and enable Preferences > General > External scripting using: Local)."
fi
echo "Press any key to close..."
read -k 1
