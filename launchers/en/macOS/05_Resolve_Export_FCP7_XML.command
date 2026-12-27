#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  GyroRoughCut - Export FCP7 XML (Resolve / Premiere / FCP)"
echo "========================================================"
echo ""
echo "Exports an FCP7 xmeml XML to your Desktop. Import via File > Import > Timeline..."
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

"$PY" "$ROOT/gyro_roughcut.py" --xml-only --lang en "$@"
RET=$?

echo ""
if [ "$RET" -ne 0 ]; then
  echo "Exit code $RET (2 = cannot connect to Resolve when running without --folder; you can also run with --folder /path/to/footage for offline XML export)."
fi
echo "Press any key to close..."
read -k 1
