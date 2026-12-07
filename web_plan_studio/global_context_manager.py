"""Structured reader and safe Markdown updater for `00-global-context/` preference files."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Any

from .security import (
    StudioSecurityError,
    check_no_reparse_ancestors,
    detect_high_confidence_secrets,
    safe_resolve_within,
)

GLOBAL_CONTEXT_FILES: list[dict[str, Any]] = [
    {
        "filename": "01-working-preferences.md",
        "title": "Preferensi Cara Kerja",
        "short_label": "Cara Kerja",
        "description": "Gaya penjelasan AI, ritme wawancara, cara review, dan penanganan jawaban 'Belum tahu'.",
        "editable": True,
    },
    {
        "filename": "02-design-preferences.md",
        "title": "Selera Desain Global",
        "short_label": "Selera Desain",
        "description": "Kesan visual, kepadatan tata letak, warna favorit, tipografi, animasi, dan inspirasi website.",
        "editable": True,
    },
    {
        "filename": "04-anti-patterns.md",
        "title": "Anti-Patterns & Pantangan",
        "short_label": "Anti-Patterns",
        "description": "Hal-hal yang wajib dihindari AI Planning Agent maupun AI Coding Agent pada setiap proyek.",
        "editable": True,
    },
    {
        "filename": "03-design-reference-guide.md",
        "title": "Panduan Memberi Referensi",
        "short_label": "Panduan Referensi",
        "description": "Panduan singkat cara memilih screenshot atau link website agar AI paham selera kamu.",
        "editable": False,
    },
]

_CHECKBOX_RE = re.compile(r"^(\s*-\s*\[)([ xX])(\]\s*)(.+)$")
_STATUS_LINE_RE = re.compile(r"^(\*\*Status:\*\*\s*`)([^`]+)(`\s*)$")
_TEXT_FIELD_RE = re.compile(
    r"^(Jawaban|Warna yang tidak disukai|Tautan/screenshot|Bagian yang disukai|Alasan)\s*:\s*(.*)$"
)
_OTHER_CHECKBOX_RE = re.compile(r"^(Lainnya)\s*:\s*(.*)$", re.IGNORECASE)


def _extract_status(content: str) -> str:
    for line in content.splitlines()[:12]:
        match = _STATUS_LINE_RE.match(line.strip())
        if match:
            return match.group(2).strip()
    return "PANDUAN"


def _parse_markdown_form(content: str) -> dict[str, Any]:
    """Parse headings, checkbox items, and labeled text fields with exact line numbers."""
    lines = content.splitlines()
    sections: list[dict[str, Any]] = []
    current_section: dict[str, Any] | None = None

    def ensure_section(title: str) -> dict[str, Any]:
        sec = {
            "id": f"sec-{len(sections) + 1}",
            "title": title,
            "helper": "",
            "checkboxes": [],
            "fields": [],
        }
        sections.append(sec)
        return sec

    for idx, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if stripped.startswith("## "):
            current_section = ensure_section(stripped[3:].strip())
            continue
        if current_section is None:
            continue

        cb_match = _CHECKBOX_RE.match(raw_line)
        if cb_match:
            checked = cb_match.group(2).lower() == "x"
            label_text = cb_match.group(4).strip()
            other_match = _OTHER_CHECKBOX_RE.match(label_text)
            other_value = ""
            is_other = False
            if other_match:
                is_other = True
                raw_val = other_match.group(2).strip()
                other_value = "" if raw_val == "..." else raw_val
                label_text = "Lainnya"
            current_section["checkboxes"].append(
                {
                    "line": idx,
                    "label": label_text,
                    "checked": checked,
                    "is_other": is_other,
                    "other_value": other_value,
                }
            )
            continue

        field_match = _TEXT_FIELD_RE.match(stripped)
        if field_match:
            key = field_match.group(1).strip()
            val = field_match.group(2).strip()
            current_section["fields"].append(
                {
                    "line": idx,
                    "label": key,
                    "value": "" if val == "..." else val,
                }
            )
            continue

        if (
            stripped
            and not current_section["checkboxes"]
            and not current_section["fields"]
            and not current_section["helper"]
        ):
            current_section["helper"] = stripped

    checked_count = sum(
        1 for sec in sections for cb in sec["checkboxes"] if cb["checked"]
    )
    filled_fields = sum(
        1 for sec in sections for f in sec["fields"] if f["value"].strip()
    )
    status = _extract_status(content)
    configured = status not in ("BELUM DIISI",) and (
        checked_count > 0 or filled_fields > 0 or status == "DISETUJUI"
    )
    return {
        "status": status,
        "configured": configured,
        "checked_count": checked_count,
        "filled_fields_count": filled_fields,
        "sections": sections,
    }


class GlobalContextManager:
    """Reads and updates `00-global-context/*.md` safely without breaking Markdown formatting."""

    def __init__(self, global_context_root: Path) -> None:
        self.root = Path(global_context_root).resolve()

    def _meta_by_name(self, filename: str) -> dict[str, Any]:
        for item in GLOBAL_CONTEXT_FILES:
            if item["filename"] == filename:
                return item
        raise StudioSecurityError(f"File preferensi global '{filename}' tidak diizinkan.")

    def _resolve_file(self, filename: str) -> Path:
        self._meta_by_name(filename)
        if not self.root.is_dir():
            raise FileNotFoundError("Folder 00-global-context tidak ditemukan.")
        check_no_reparse_ancestors(self.root, self.root)
        target = safe_resolve_within(self.root, filename)
        if not target.is_file() or target.is_symlink():
            raise FileNotFoundError(f"File '{filename}' tidak ditemukan di 00-global-context.")
        return target

    def read_file(self, filename: str) -> dict[str, Any]:
        meta = self._meta_by_name(filename)
        path = self._resolve_file(filename)
        content = path.read_text(encoding="utf-8")
        parsed = _parse_markdown_form(content)
        return {
            **meta,
            "relative_path": f"00-global-context/{filename}",
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "content": content,
            **parsed,
        }

    def list_all(self) -> dict[str, Any]:
        items: list[dict[str, Any]] = []
        for meta in GLOBAL_CONTEXT_FILES:
            try:
                items.append(self.read_file(meta["filename"]))
            except FileNotFoundError:
                continue
        editable_items = [i for i in items if i["editable"]]
        configured_count = sum(1 for i in editable_items if i["configured"])
        return {
            "folder_relative": "00-global-context/",
            "folder_path": str(self.root),
            "configured_count": configured_count,
            "editable_total": len(editable_items),
            "items": items,
        }

    def update_file(
        self,
        filename: str,
        *,
        checkboxes: list[dict[str, Any]] | None = None,
        fields: list[dict[str, Any]] | None = None,
        raw_content: str | None = None,
        mark_configured: bool = True,
    ) -> dict[str, Any]:
        meta = self._meta_by_name(filename)
        if not meta["editable"]:
            raise StudioSecurityError("File panduan ini bersifat baca-saja.")

        path = self._resolve_file(filename)
        original = path.read_text(encoding="utf-8")
        line_ending = "\r\n" if "\r\n" in original else "\n"

        if raw_content is not None:
            new_content = raw_content
        else:
            lines = original.splitlines()
            cb_by_line = {int(item["line"]): item for item in (checkboxes or []) if "line" in item}
            field_by_line = {int(item["line"]): item for item in (fields or []) if "line" in item}

            for idx, line in enumerate(lines):
                if idx in cb_by_line:
                    m = _CHECKBOX_RE.match(line)
                    if m:
                        update = cb_by_line[idx]
                        mark = "x" if update.get("checked") else " "
                        label_body = m.group(4).strip()
                        other_m = _OTHER_CHECKBOX_RE.match(label_body)
                        if other_m:
                            other_text = str(update.get("other_value") or "").replace("\r", " ").replace("\n", " ").strip()
                            label_body = f"Lainnya: {other_text if other_text else '...'}"
                        lines[idx] = f"{m.group(1)}{mark}{m.group(3)}{label_body}"
                elif idx in field_by_line:
                    fm = _TEXT_FIELD_RE.match(line.strip())
                    if fm:
                        key = fm.group(1).strip()
                        val = str(field_by_line[idx].get("value") or "").replace("\r", " ").replace("\n", " ").strip()
                        lines[idx] = f"{key}: {val if val else '...'}"

            if mark_configured:
                for idx in range(min(12, len(lines))):
                    sm = _STATUS_LINE_RE.match(lines[idx].strip())
                    if sm:
                        lines[idx] = f"{sm.group(1)}DISETUJUI{sm.group(3)}"
                        break

            trailing = line_ending if original.endswith(("\n", "\r\n")) else ""
            new_content = line_ending.join(lines) + trailing

        secret_hits = detect_high_confidence_secrets(new_content)
        if secret_hits:
            raise StudioSecurityError(
                f"Terdeteksi potensi credential/secret ({', '.join(secret_hits)}). "
                "Jangan simpan password, API key, atau token ke dalam preferensi global."
            )

        tmp_path = path.with_name(f".{path.name}.tmp")
        tmp_path.write_text(new_content, encoding="utf-8")
        os.replace(tmp_path, path)
        return self.read_file(filename)
