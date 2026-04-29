#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bridge_root="$(cd "$script_dir/.." && pwd)"

if command -v cygpath >/dev/null 2>&1; then
  bridge_root_win="$(cygpath -w "$bridge_root")"
else
  bridge_root_win="$bridge_root"
fi

powershell.exe -NoProfile -ExecutionPolicy Bypass \
  -File "$bridge_root_win\\scripts\\restart_bridge.ps1" \
  -BridgeRoot "$bridge_root_win"
