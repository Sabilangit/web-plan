#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

VENV_PY="$REPO_ROOT/.venv/bin/python"
if [ ! -x "$VENV_PY" ]; then
  echo "[1/2] Virtual environment belum ada — menjalankan setup awal Web Plan Studio..."
  bash "$REPO_ROOT/scripts/setup-studio.sh"
fi

echo "[2/2] Menjalankan Web Plan Studio di localhost..."
exec "$VENV_PY" -B -m web_plan_studio start --repo-root "$REPO_ROOT" "$@"
