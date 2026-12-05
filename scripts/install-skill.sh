#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [antigravity|claude|cursor|all] [--apply] [--home PATH]" >&2
}

TARGET="antigravity"
HOME_PATH="${HOME:?HOME must be set}"
APPLY=0
TARGET_SET=0

while (($#)); do
  case "$1" in
    antigravity|claude|cursor|all)
      if ((TARGET_SET)); then
        usage
        exit 2
      fi
      TARGET="$1"
      TARGET_SET=1
      shift
      ;;
    --apply)
      APPLY=1
      shift
      ;;
    --home)
      if (($# < 2)); then
        usage
        exit 2
      fi
      HOME_PATH="$2"
      shift 2
      ;;
    *)
      usage
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALLER="$SCRIPT_DIR/web_plan_install.py"
PYTHON="${PYTHON:-python3}"

if [[ ! -f "$INSTALLER" ]]; then
  echo "Error: Python installer tidak ditemukan." >&2
  exit 2
fi

if [[ "$TARGET" == "all" ]]; then
  TARGETS=(antigravity claude cursor)
else
  TARGETS=("$TARGET")
fi

for item in "${TARGETS[@]}"; do
  args=("$INSTALLER" "$item" --home "$HOME_PATH")
  if ((APPLY)); then
    args+=(--apply)
  fi
  "$PYTHON" -B "${args[@]}"
done
