#!/usr/bin/env bash
set -euo pipefail

# Menyalin 02-project-template ke projects/<nama-proyek> dan menyiapkan progress/PROGRESS.md sesuai Tier.
# Contoh: ./scripts/new-project.sh kopi-nusantara Lite

if [ $# -lt 1 ]; then
  echo "Pemakaian: $0 <nama-proyek> [Lite|Standard|Full]" >&2
  exit 1
fi

NAME="$1"
TIER="${2:-Standard}"

if [[ ! "$NAME" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]; then
  echo "Error: Nama proyek '$NAME' tidak valid. Gunakan huruf, angka, '-', atau '_'." >&2
  exit 1
fi

case "$TIER" in
  Lite|Standard|Full) ;;
  *)
    echo "Error: Tier '$TIER' tidak valid. Pilih: Lite, Standard, atau Full." >&2
    exit 1
    ;;
esac

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TEMPLATE_DIR="$REPO_ROOT/02-project-template"
PROJECTS_DIR="$REPO_ROOT/projects"
TARGET_DIR="$PROJECTS_DIR/$NAME"

if [ ! -d "$TEMPLATE_DIR" ]; then
  echo "Error: Folder template tidak ditemukan di $TEMPLATE_DIR" >&2
  exit 1
fi

if [ -e "$TARGET_DIR" ]; then
  echo "Error: Folder proyek sudah ada: $TARGET_DIR" >&2
  exit 1
fi

mkdir -p "$PROJECTS_DIR"
cp -R "$TEMPLATE_DIR" "$TARGET_DIR"

PROGRESS_FILE="$TARGET_DIR/progress/PROGRESS.md"
if [ -f "$PROGRESS_FILE" ]; then
  TODAY="$(date +%Y-%m-%d)"
  TMP_FILE="$(mktemp)"

  while IFS= read -r line || [ -n "$line" ]; do
    line="${line//\[Isi nama proyek\]/$NAME}"
    line="${line//\[Lite \/ Standard \/ Full\]/$TIER}"
    line="${line//\[Discovery \/ Produk \/ Desain \/ Teknis \/ Validasi \/ Handoff Selesai\]/Discovery}"
    line="${line//\*\*Terakhir diperbarui:\*\* \`-\`/**Terakhir diperbarui:** \`$TODAY\`}"

    if [[ "$line" =~ ^\|\ ([0-9]{2})\ \|\ (\`[^\`]+\`)\ \|\ [^|]+\ \|\ \`BELUM\ DIISI\`\ \|\ -\ \|$ ]]; then
      doc_num="${BASH_REMATCH[1]}"
      doc_file="${BASH_REMATCH[2]}"
      if [ "$TIER" = "Lite" ] && [[ ! " 01 03 06 07 08 14 15 17 " =~ " $doc_num " ]]; then
        echo "| $doc_num | $doc_file | Tidak | \`DILEWATI (TIDAK RELEVAN)\` | Di luar cakupan Tier Lite |" >> "$TMP_FILE"
      elif [ "$TIER" = "Standard" ] && [ "$doc_num" = "11" ]; then
        echo "| $doc_num | $doc_file | Opsional | \`BELUM DIISI\` | Wajib jika ada API/integrasi eksternal |" >> "$TMP_FILE"
      else
        echo "| $doc_num | $doc_file | Ya | \`BELUM DIISI\` | - |" >> "$TMP_FILE"
      fi
    else
      echo "$line" >> "$TMP_FILE"
    fi
  done < "$PROGRESS_FILE"

  mv "$TMP_FILE" "$PROGRESS_FILE"
fi

echo "Proyek '$NAME' (Tier: $TIER) berhasil dibuat di: projects/$NAME"
echo "Langkah berikutnya: buka AI IDE dan jalankan prompt di 03-quick-start/02-PROMPT-WAWANCARA-PROYEK.md."
