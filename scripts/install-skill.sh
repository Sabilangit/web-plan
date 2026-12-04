#!/usr/bin/env bash
set -euo pipefail

# Memasang skill 'web-plan' ke direktori global AI Agent (antigravity, claude, cursor, atau all).
# Contoh: ./scripts/install-skill.sh antigravity

TARGET="${1:-antigravity}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SOURCE_SKILL="$REPO_ROOT/.agents/skills/web-plan"

if [ ! -d "$SOURCE_SKILL" ]; then
  echo "Error: Folder skill tidak ditemukan di $SOURCE_SKILL" >&2
  exit 1
fi

install_to() {
  local name="$1"
  local dest="$2"
  mkdir -p "$(dirname "$dest")"
  rm -rf "$dest"
  cp -R "$SOURCE_SKILL" "$dest"
  echo "Skill 'web-plan' terpasang untuk $name di: $dest"
}

case "$TARGET" in
  antigravity)
    install_to "Antigravity" "$HOME/.gemini/config/skills/web-plan"
    ;;
  claude)
    install_to "Claude Code" "$HOME/.claude/skills/web-plan"
    ;;
  cursor)
    install_to "Cursor" "$HOME/.cursor/skills/web-plan"
    ;;
  all)
    install_to "Antigravity" "$HOME/.gemini/config/skills/web-plan"
    install_to "Claude Code" "$HOME/.claude/skills/web-plan"
    install_to "Cursor" "$HOME/.cursor/skills/web-plan"
    ;;
  *)
    echo "Pemakaian: $0 [antigravity|claude|cursor|all]" >&2
    exit 1
    ;;
esac

echo "Selesai! Mulai sesi chat baru di AI IDE kamu agar skill langsung terbaca."
