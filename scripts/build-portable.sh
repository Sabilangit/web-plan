#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

VENV_PY="$REPO_ROOT/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  bash "$REPO_ROOT/scripts/setup-studio.sh"
fi

if command -v npm >/dev/null 2>&1; then
  (cd studio-ui && npm run build)
fi

"$VENV_PY" -m pip install --quiet pyinstaller

MODE_FLAG="--onedir"
if [ "${1:-}" = "--onefile" ]; then
  MODE_FLAG="--onefile"
fi

"$VENV_PY" -m PyInstaller \
  --noconfirm \
  --clean \
  "$MODE_FLAG" \
  --name "web-plan-studio" \
  --collect-submodules "uvicorn" \
  --add-data "web_plan_studio/static:web_plan_studio/static" \
  --add-data "02-project-template:02-project-template" \
  --add-data "00-global-context:00-global-context" \
  --add-data "03-quick-start:03-quick-start" \
  --add-data "scripts:scripts" \
  --add-data "VERSION:." \
  "web_plan_studio/__main__.py"

echo "Build portable selesai di dist/web-plan-studio!"
