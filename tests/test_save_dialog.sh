#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/picker"
cp ../qml/picker/ClipSaveDialog.qml "$work/picker/"
cp save_dialog.qml "$work/shell.qml"
cp ../bin/clipscape "$work/"
export QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software HOME="$work"
unset WAYLAND_DISPLAY
timeout 10 quickshell --no-color -p "$work" 2>&1 | tee "$work/log"
grep -q 'Save dialog regression passed' "$work/log"
[[ $(cat "$work/example.txt") == example ]]
