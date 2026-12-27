#!/bin/zsh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../../.." && pwd)"
PY="$(command -v python3 || echo /usr/bin/python3)"

clear
echo ""
echo "========================================================"
echo "  GyroRoughCut - Jianying Pro Timeline Rough Cut (macOS)"
echo "========================================================"
echo ""

if ! "$PY" -c "import numpy, Crypto" >/dev/null 2>&1; then
  echo "[Note] Required Python packages (numpy, pycryptodome) are missing (one-time setup)."
  echo "  Type y and press Enter to install automatically (Enter alone to cancel):"
  read -r INSTALL_ANS
  if [[ "$INSTALL_ANS" != "y" && "$INSTALL_ANS" != "Y" ]]; then
    echo "Cancelled. Manual install: $PY -m pip install -r \"$ROOT/requirements.txt\""
    echo "Press any key to close..."; read -k 1; exit 1
  fi
  echo "Installing packages..."
  "$PY" -m pip install --user -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install --break-system-packages -r "$ROOT/requirements.txt" || \
  "$PY" -m pip install -r "$ROOT/requirements.txt"
fi

echo "Looking for readable drafts (sorted by most recent edit)..."
"$PY" "$ROOT/jianying_gyro_roughcut.py" --lang en --list
echo ""
echo "Choose a draft:"
echo "  - Press Enter directly          = most recently edited draft"
echo "  - Type a number (e.g. 2)        = pick from the list above"
echo "  - Paste a draft folder path     = exact draft folder"
echo ""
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
  echo "Jianying Pro is currently running and must be quit before writing back."
  echo "Type y and press Enter to quit Jianying Pro and continue (Enter alone cancels):"
  read -r CONFIRM
  if [[ "$CONFIRM" == "y" || "$CONFIRM" == "Y" ]]; then
    osascript -e 'tell application "VideoFusion-macOS" to quit' >/dev/null 2>&1 || true
    for i in {1..12}; do
      pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1 || break
      sleep 1
    done
    if pgrep -f "VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS" >/dev/null 2>&1; then
      echo "[Notice] Jianying Pro is still running. Press Cmd+Q to quit it, then run this script again."
      echo "Press any key to close..."; read -k 1; exit 1
    fi
  else
    echo "Cancelled. Draft unchanged."
    echo "Press any key to close..."; read -k 1; exit 0
  fi
fi

echo ""
"$PY" "$ROOT/jianying_gyro_roughcut.py" "${DRAFT_ARG[@]}" --apply --lang en
RET=$?

echo ""
if [ "$RET" -eq 0 ]; then
  open -a "VideoFusion-macOS" >/dev/null 2>&1 || open -a "/Applications/VideoFusion-macOS.app" >/dev/null 2>&1 || true
  echo "========================================================"
  echo "  Done! Jianying Pro reopened. Open the draft to review."
  echo "  Original draft backed up in the .gyro_backup folder."
  echo "========================================================"
else
  echo "Draft was NOT written (see reason above). Original draft unchanged."
fi
echo ""
echo "Press any key to close..."
read -k 1
