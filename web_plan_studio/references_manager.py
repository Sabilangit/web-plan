"""Safe file management for global (`references/`) and project (`projects/<slug>/references/`) design references."""

from __future__ import annotations

import hashlib
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.parse import quote

from .database import StudioDatabase, utc_now_iso
from .security import (
    WINDOWS_RESERVED_NAMES,
    StudioSecurityError,
    check_no_reparse_ancestors,
    detect_high_confidence_secrets,
    safe_resolve_within,
    validate_project_slug,
)

ReferenceScope = Literal["global", "project"]

ALLOWED_REFERENCE_TYPES: dict[str, tuple[str, bool]] = {
    ".png": ("image/png", True),
    ".jpg": ("image/jpeg", True),
    ".jpeg": ("image/jpeg", True),
    ".webp": ("image/webp", True),
    ".gif": ("image/gif", True),
    ".pdf": ("application/pdf", False),
}

_SAFE_STEM_RE = re.compile(r"[^a-z0-9_-]+")


def _verify_magic_bytes(ext: str, content: bytes) -> bool:
    if not content:
        return False
    if ext == ".png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return content.startswith(b"\xff\xd8\xff")
    if ext == ".webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == ".gif":
        return content.startswith(b"GIF87a") or content.startswith(b"GIF89a")
    if ext == ".pdf":
        return content.startswith(b"%PDF-")
    return False


def _sanitize_reference_filename(raw_name: str, custom_label: Optional[str] = None) -> tuple[str, str]:
    """Return (sanitized_stem, lowercase_ext) after validating extension."""
    cleaned_raw = (raw_name or "").replace("\\", "/").split("/")[-1].strip()
    if not cleaned_raw or "." not in cleaned_raw:
        raise StudioSecurityError("Nama file harus memiliki ekstensi (.png, .jpg, .webp, .gif, atau .pdf).")

    stem_raw, ext_raw = os.path.splitext(cleaned_raw)
    ext = ext_raw.lower().strip()
    if ext not in ALLOWED_REFERENCE_TYPES:
        allowed_list = ", ".join(sorted(ALLOWED_REFERENCE_TYPES))
        raise StudioSecurityError(
            f"Format file '{ext}' tidak didukung. Gunakan format gambar atau PDF yang aman ({allowed_list})."
        )

    source_stem = (custom_label or "").strip() or stem_raw
    stem = _SAFE_STEM_RE.sub("-", source_stem.lower()).strip("-_")[:80]
    if not stem or stem.upper() in WINDOWS_RESERVED_NAMES:
        stem = "referensi"
    return stem, ext


class ReferencesManager:
    """Manages design reference files directly inside `references/` and `projects/<slug>/references/`."""

    def __init__(
        self,
        references_root: Path,
        workspace_root: Path,
        *,
        db: Optional[StudioDatabase] = None,
        max_upload_bytes: int = 10 * 1024 * 1024,
    ) -> None:
        self.references_root = Path(references_root).resolve()
        self.workspace_root = Path(workspace_root).resolve()
        self.db = db
        self.max_upload_bytes = max_upload_bytes

    def _load_notes_map(
        self,
        scope: ReferenceScope,
        project_slug: Optional[str] = None,
    ) -> dict[str, dict[str, str]]:
        if self.db is None:
            return {}
        slug_key = project_slug if scope == "project" and project_slug else ""
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT filename, liked, avoid, notes, updated_at
                FROM reference_notes
                WHERE scope = ? AND project_slug = ?
                """,
                (scope, slug_key),
            ).fetchall()
        return {
            row["filename"]: {
                "liked": row["liked"],
                "avoid": row["avoid"],
                "notes": row["notes"],
                "updated_at": row["updated_at"],
            }
            for row in rows
        }

    def upsert_reference_note(
        self,
        scope: ReferenceScope,
        filename: str,
        *,
        liked: str = "",
        avoid: str = "",
        notes: str = "",
        project_slug: Optional[str] = None,
    ) -> dict[str, Any]:
        # Verify the target reference file actually exists and is safe
        target, _ = self.get_reference_file(scope, filename, project_slug=project_slug)
        combined = "\n".join((liked, avoid, notes))
        secret_hits = detect_high_confidence_secrets(combined)
        if secret_hits:
            raise StudioSecurityError(
                f"Terdeteksi potensi credential/secret ({', '.join(secret_hits)}) di catatan referensi."
            )
        clean_liked = liked.strip()[:500]
        clean_avoid = avoid.strip()[:500]
        clean_notes = notes.strip()[:1000]
        now = utc_now_iso()
        slug_key = project_slug if scope == "project" and project_slug else ""
        if self.db is not None:
            with self.db.connection() as conn:
                conn.execute(
                    """
                    INSERT INTO reference_notes (scope, project_slug, filename, liked, avoid, notes, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(scope, project_slug, filename)
                    DO UPDATE SET
                        liked = excluded.liked,
                        avoid = excluded.avoid,
                        notes = excluded.notes,
                        updated_at = excluded.updated_at
                    """,
                    (scope, slug_key, target.name, clean_liked, clean_avoid, clean_notes, now),
                )
        return {
            "filename": target.name,
            "scope": scope,
            "project_slug": project_slug if scope == "project" else None,
            "note": {
                "liked": clean_liked,
                "avoid": clean_avoid,
                "notes": clean_notes,
                "updated_at": now,
            },
        }

    def _delete_note(
        self,
        scope: ReferenceScope,
        filename: str,
        project_slug: Optional[str] = None,
    ) -> None:
        if self.db is None:
            return
        slug_key = project_slug if scope == "project" and project_slug else ""
        with self.db.connection() as conn:
            conn.execute(
                "DELETE FROM reference_notes WHERE scope = ? AND project_slug = ? AND filename = ?",
                (scope, slug_key, filename),
            )

    def resolve_scope_dir(
        self,
        scope: ReferenceScope,
        project_slug: Optional[str] = None,
        *,
        create_if_missing: bool = False,
    ) -> tuple[Path, str]:
        """Return (physical_dir, display_relative_prefix)."""
        if scope == "global":
            if create_if_missing:
                self.references_root.mkdir(parents=True, exist_ok=True)
            if self.references_root.exists():
                check_no_reparse_ancestors(self.references_root, self.references_root)
            return self.references_root, "references"

        if scope == "project":
            if not project_slug:
                raise StudioSecurityError("Slug proyek wajib diisi untuk folder referensi khusus proyek.")
            slug = validate_project_slug(project_slug)
            project_dir = safe_resolve_within(self.workspace_root, slug)
            if not project_dir.is_dir():
                raise StudioSecurityError(f"Folder proyek '{slug}' tidak ditemukan.")
            ref_dir = safe_resolve_within(project_dir, "references")
            if create_if_missing:
                ref_dir.mkdir(parents=True, exist_ok=True)
                check_no_reparse_ancestors(project_dir, ref_dir)
            return ref_dir, f"projects/{slug}/references"

        raise StudioSecurityError("Scope referensi harus 'global' atau 'project'.")

    def _entry_dict(
        self,
        file_path: Path,
        scope: ReferenceScope,
        display_prefix: str,
        project_slug: Optional[str],
        note: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        ext = file_path.suffix.lower()
        mime_type, is_image = ALLOWED_REFERENCE_TYPES[ext]
        st = file_path.stat()
        mtime_iso = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        query = f"?project_slug={quote(project_slug)}" if scope == "project" and project_slug else ""
        preview_url = f"/api/references/file/{scope}/{quote(file_path.name)}{query}"
        return {
            "filename": file_path.name,
            "scope": scope,
            "project_slug": project_slug if scope == "project" else None,
            "relative_path": f"{display_prefix}/{file_path.name}",
            "size_bytes": st.st_size,
            "mime_type": mime_type,
            "is_image": is_image,
            "modified_at": mtime_iso,
            "preview_url": preview_url,
            "note": note or {"liked": "", "avoid": "", "notes": "", "updated_at": ""},
        }

    def list_references(
        self,
        scope: ReferenceScope = "global",
        project_slug: Optional[str] = None,
    ) -> dict[str, Any]:
        ref_dir, display_prefix = self.resolve_scope_dir(scope, project_slug, create_if_missing=False)
        notes_map = self._load_notes_map(scope, project_slug)
        items: list[dict[str, Any]] = []
        if ref_dir.is_dir():
            for entry in sorted(ref_dir.iterdir(), key=lambda p: p.stat().st_mtime if p.exists() else 0, reverse=True):
                if entry.name.startswith(".") or entry.name.lower() == "readme.md":
                    continue
                if entry.is_symlink() or not entry.is_file():
                    continue
                if entry.suffix.lower() not in ALLOWED_REFERENCE_TYPES:
                    continue
                items.append(
                    self._entry_dict(
                        entry,
                        scope,
                        display_prefix,
                        project_slug,
                        note=notes_map.get(entry.name),
                    )
                )

        return {
            "scope": scope,
            "project_slug": project_slug if scope == "project" else None,
            "folder_relative": f"{display_prefix}/",
            "folder_path": str(ref_dir),
            "items": items,
            "allowed_extensions": sorted(ALLOWED_REFERENCE_TYPES),
            "max_upload_bytes": self.max_upload_bytes,
        }

    def list_all_for_agent_context(self, project_slug: Optional[str] = None) -> dict[str, Any]:
        global_list = self.list_references("global")
        project_items: list[dict[str, Any]] = []
        if project_slug:
            try:
                project_items = self.list_references("project", project_slug)["items"]
            except StudioSecurityError:
                project_items = []
        annotated: list[dict[str, Any]] = []
        for item in global_list["items"] + project_items:
            note = item.get("note") or {}
            annotated.append(
                {
                    "relative_path": item["relative_path"],
                    "liked": note.get("liked", ""),
                    "avoid": note.get("avoid", ""),
                    "notes": note.get("notes", ""),
                }
            )
        return {
            "global_folder": global_list["folder_relative"],
            "global_files": [item["relative_path"] for item in global_list["items"]],
            "project_files": [item["relative_path"] for item in project_items],
            "annotated_items": annotated,
        }

    def save_reference(
        self,
        scope: ReferenceScope,
        raw_filename: str,
        content: bytes,
        *,
        project_slug: Optional[str] = None,
        custom_label: Optional[str] = None,
    ) -> dict[str, Any]:
        if not content:
            raise StudioSecurityError("File yang diunggah kosong.")
        if len(content) > self.max_upload_bytes:
            max_mb = self.max_upload_bytes // (1024 * 1024)
            raise StudioSecurityError(f"Ukuran file melebihi batas maksimum {max_mb} MB.")

        stem, ext = _sanitize_reference_filename(raw_filename, custom_label=custom_label)
        if not _verify_magic_bytes(ext, content):
            raise StudioSecurityError(
                "Isi file tidak cocok dengan format gambar/PDF yang valid. Pastikan file tidak rusak atau bukan jenis file lain."
            )

        ref_dir, display_prefix = self.resolve_scope_dir(scope, project_slug, create_if_missing=True)
        candidate_name = f"{stem}{ext}"
        target = safe_resolve_within(ref_dir, candidate_name)
        counter = 2
        while target.exists():
            candidate_name = f"{stem}-{counter}{ext}"
            target = safe_resolve_within(ref_dir, candidate_name)
            counter += 1

        tmp_path = target.with_name(f".{target.name}.{hashlib.sha256(content[:64]).hexdigest()[:8]}.tmp")
        tmp_path.write_bytes(content)
        os.replace(tmp_path, target)

        item = self._entry_dict(target, scope, display_prefix, project_slug)
        item["sha256"] = hashlib.sha256(content).hexdigest()
        return item

    def get_reference_file(
        self,
        scope: ReferenceScope,
        filename: str,
        *,
        project_slug: Optional[str] = None,
    ) -> tuple[Path, str]:
        if not filename or "/" in filename or "\\" in filename or filename.lower() == "readme.md":
            raise StudioSecurityError("Nama file referensi tidak valid.")
        ext = Path(filename).suffix.lower()
        if ext not in ALLOWED_REFERENCE_TYPES:
            raise StudioSecurityError("Tipe file referensi tidak diizinkan.")
        ref_dir, _ = self.resolve_scope_dir(scope, project_slug, create_if_missing=False)
        if not ref_dir.is_dir():
            raise FileNotFoundError("Folder referensi belum tersedia.")
        target = safe_resolve_within(ref_dir, filename)
        if not target.is_file() or target.is_symlink():
            raise FileNotFoundError(f"File referensi '{filename}' tidak ditemukan.")
        mime_type, _ = ALLOWED_REFERENCE_TYPES[ext]
        return target, mime_type

    def delete_reference(
        self,
        scope: ReferenceScope,
        filename: str,
        *,
        project_slug: Optional[str] = None,
    ) -> dict[str, Any]:
        target, _ = self.get_reference_file(scope, filename, project_slug=project_slug)
        target.unlink()
        self._delete_note(scope, target.name, project_slug=project_slug)
        return {"deleted": True, "filename": filename, "scope": scope}
