#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Pemakaian: $0 <nama-proyek> [Lite|Standard|Full] [--yes]" >&2
  exit 2
fi

NAME="$1"
shift
TIER="Standard"
if [ "$#" -gt 0 ] && [[ "$1" != --* ]]; then
  TIER="$1"
  shift
fi

PRIVACY_MODE="local-only"
ASSUME_YES=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    --privacy-mode)
      if [ "$#" -lt 2 ]; then
        echo "Error: --privacy-mode membutuhkan nilai." >&2
        exit 2
      fi
      PRIVACY_MODE="$2"
      shift 2
      ;;
    --yes)
      ASSUME_YES="--yes"
      shift
      ;;
    *)
      echo "Error: argumen tidak dikenal: $1" >&2
      exit 2
      ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  PYTHON="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON="python"
else
  echo "Error: Python 3 tidak ditemukan." >&2
  exit 2
fi

exec "$PYTHON" -B "$SCRIPT_DIR/web-plan.py" init "$NAME" \
  --tier "$TIER" --privacy-mode "$PRIVACY_MODE" ${ASSUME_YES:+"$ASSUME_YES"}
