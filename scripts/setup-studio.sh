#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

"$PYTHON_BIN" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-studio.txt

if command -v npm >/dev/null 2>&1; then
  (cd studio-ui && npm install && npm run build)
fi

.venv/bin/python -B -m web_plan_studio doctor --repo-root "$REPO_ROOT"
echo "Setup selesai! Jalankan: .venv/bin/python -B -m web_plan_studio start"
