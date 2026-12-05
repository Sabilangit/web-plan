"""Deterministic project inventory, fingerprint, and approval operations."""

from __future__ import annotations

import codecs
import hashlib
import json
import os
import re
import stat
import tempfile
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Dict, Iterable, List, Optional, Tuple


MANIFEST_VERSION = 1
FINGERPRINT_PREFIX = "sha256:"
FINGERPRINT_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
RFC3339_UTC_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$"
)
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
EXCLUSION_POLICY_VERSION = 1
EXCLUDED_GENERATED_DIRECTORIES = {
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "node_modules",
}
EXCLUDED_WEB_PLAN_DIRECTORIES = {"cache", "reports", "tmp", "backups"}
REPARSE_POINT_ATTRIBUTE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class IntegrityError(Exception):
    """A safe, user-actionable integrity error with no OS exception details."""


@dataclass(frozen=True)
class ManifestEntry:
    path: str
    sha256: str

    def to_dict(self) -> Dict[str, str]:
        return {"path": self.path, "sha256": self.sha256}


@dataclass(frozen=True)
class ProjectManifest:
    fingerprint: str
    files: Tuple[ManifestEntry, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "manifest_version": MANIFEST_VERSION,
            "algorithm": "sha256",
            "fingerprint": self.fingerprint,
            "files": [entry.to_dict() for entry in self.files],
        }


@dataclass(frozen=True)
class FileChanges:
    added: Tuple[str, ...]
    deleted: Tuple[str, ...]
    modified: Tuple[str, ...]

    @property
    def changed(self) -> bool:
        return bool(self.added or self.deleted or self.modified)


@dataclass(frozen=True)
class ApprovalState:
    state: str
    current: Optional[ProjectManifest]
    changes: FileChanges
    message: str


def _is_reparse_point(path: Path, info: os.stat_result) -> bool:
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0) & REPARSE_POINT_ATTRIBUTE
    )


def _utf8_path_key(value: str) -> bytes:
    try:
        return value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise IntegrityError("Path proyek tidak dapat direpresentasikan sebagai UTF-8.") from error


def _excluded(relative_parts: Tuple[str, ...]) -> bool:
    if ".git" in relative_parts:
        return True
    if relative_parts and relative_parts[0] in EXCLUDED_GENERATED_DIRECTORIES:
        return True
    return (
        len(relative_parts) >= 2
        and relative_parts[0] == ".web-plan"
        and relative_parts[1] in EXCLUDED_WEB_PLAN_DIRECTORIES
    )


def _canonical_relative_path(root: Path, path: Path) -> str:
    try:
        relative = path.relative_to(root)
    except ValueError as error:
        raise IntegrityError("Inventaris berisi path di luar root proyek.") from error
    parts = tuple(unicodedata.normalize("NFC", part) for part in relative.parts)
    if not parts or any(part in ("", ".", "..") or "/" in part or "\\" in part for part in parts):
        raise IntegrityError("Path proyek tidak aman untuk fingerprint.")
    canonical = PurePosixPath(*parts).as_posix()
    if canonical.startswith("/") or re.match(r"^[A-Za-z]:", canonical):
        raise IntegrityError("Path proyek tidak aman untuk fingerprint.")
    return canonical


def _redact_path(value: str) -> str:
    try:
        from web_plan_validator import SECRET_INDICATOR_PATTERNS, SECRET_PATTERNS
    except ImportError:
        return value
    redacted = value
    for rule_name, pattern in SECRET_PATTERNS:
        for match in list(pattern.finditer(redacted)):
            candidate = match.group(0)
            if rule_name == "credential-assignment":
                candidate = next((part for part in match.groups() if part), "")
            if candidate:
                redacted = redacted.replace(candidate, "[redacted]")
    for _, pattern in SECRET_INDICATOR_PATTERNS:
        redacted = pattern.sub("[redacted]", redacted)
    return "".join(
        f"\\x{ord(character):02x}"
        if ord(character) < 0x20 or 0x7f <= ord(character) < 0xa0
        else character
        for character in redacted
    )


def _portable_key(relative_path: str) -> str:
    return unicodedata.normalize("NFC", relative_path).casefold()


def _signature(info: os.stat_result) -> Tuple[int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        info.st_size,
        getattr(info, "st_mtime_ns", int(info.st_mtime * 1_000_000_000)),
        0
        if os.name == "nt"
        else getattr(info, "st_ctime_ns", int(info.st_ctime * 1_000_000_000)),
    )


def _scan_paths(project_root: Path) -> List[Tuple[str, Path]]:
    root = Path(project_root).absolute()
    try:
        root_info = root.lstat()
    except OSError as error:
        raise IntegrityError("Root proyek tidak dapat diperiksa.") from error
    if not stat.S_ISDIR(root_info.st_mode) or _is_reparse_point(root, root_info):
        raise IntegrityError("Root proyek harus berupa direktori fisik, bukan symlink/reparse point.")
    root = root.resolve(strict=True)

    pending = [root]
    entries: List[Tuple[str, Path]] = []
    portable_paths: Dict[str, str] = {}
    while pending:
        directory = pending.pop()
        try:
            children = list(os.scandir(directory))
        except OSError as error:
            raise IntegrityError("Sebagian folder proyek tidak dapat diinventarisasi.") from error
        children.sort(key=lambda child: _utf8_path_key(unicodedata.normalize("NFC", child.name)))
        for child in children:
            path = Path(child.path)
            relative = path.relative_to(root)
            normalized_parts = tuple(unicodedata.normalize("NFC", part) for part in relative.parts)
            if _excluded(normalized_parts):
                continue
            try:
                info = child.stat(follow_symlinks=False)
            except OSError as error:
                raise IntegrityError("Entri proyek tidak dapat diperiksa.") from error
            if _is_reparse_point(path, info):
                raise IntegrityError(
                    "Symlink, junction, atau reparse point ditemukan dalam scope proyek: "
                    + _redact_path("/".join(normalized_parts))
                )
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                canonical = _canonical_relative_path(root, path)
                portable = _portable_key(canonical)
                previous = portable_paths.get(portable)
                if previous is not None:
                    raise IntegrityError(
                        "Path collision yang tidak portabel antara "
                        + _redact_path(previous)
                        + " dan "
                        + _redact_path(canonical)
                        + "."
                    )
                portable_paths[portable] = canonical
                entries.append((canonical, path))
            else:
                raise IntegrityError(
                    "Tipe file proyek tidak didukung: "
                    + _redact_path("/".join(normalized_parts))
                )
    entries.sort(key=lambda item: _utf8_path_key(item[0]))
    return entries


def _is_utf8_text(path: Path, expected_signature: Tuple[int, int, int, int, int]) -> bool:
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    try:
        with path.open("rb") as stream:
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah sebelum fingerprint dapat dihitung.")
            while True:
                chunk = stream.read(1024 * 1024)
                if not chunk:
                    decoder.decode(b"", final=True)
                    break
                if b"\x00" in chunk:
                    return False
                decoder.decode(chunk, final=False)
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah saat fingerprint dihitung.")
    except UnicodeDecodeError:
        return False
    except OSError as error:
        raise IntegrityError("File proyek tidak dapat dibaca untuk fingerprint.") from error
    return True


def _hash_raw_file(path: Path, expected_signature: Tuple[int, int, int, int, int]) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah sebelum fingerprint dapat dihitung.")
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah saat fingerprint dihitung.")
    except OSError as error:
        raise IntegrityError("File proyek tidak dapat dibaca untuk fingerprint.") from error
    return digest.hexdigest()


def _hash_text_file(path: Path, expected_signature: Tuple[int, int, int, int, int]) -> str:
    digest = hashlib.sha256()
    decoder = codecs.getincrementaldecoder("utf-8")("strict")
    first_text = True
    pending_cr = False
    text_buffer: List[str] = []

    def flush_text() -> None:
        if text_buffer:
            digest.update("".join(text_buffer).encode("utf-8"))
            text_buffer.clear()

    try:
        with path.open("rb") as stream:
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah sebelum fingerprint dapat dihitung.")
            while True:
                raw = stream.read(1024 * 1024)
                final = not raw
                decoded = decoder.decode(raw, final=final)
                if first_text:
                    first_text = False
                    if decoded.startswith("\ufeff"):
                        decoded = decoded[1:]
                for character in decoded:
                    if pending_cr:
                        text_buffer.append("\n")
                        pending_cr = False
                        if character == "\n":
                            continue
                    if character == "\r":
                        pending_cr = True
                    else:
                        text_buffer.append(character)
                    if len(text_buffer) >= 65536:
                        flush_text()
                if final:
                    break
            if pending_cr:
                text_buffer.append("\n")
            flush_text()
            if _signature(os.fstat(stream.fileno())) != expected_signature:
                raise IntegrityError("File berubah saat fingerprint dihitung.")
    except UnicodeDecodeError as error:
        raise IntegrityError("File encoding berubah saat fingerprint dihitung.") from error
    except OSError as error:
        raise IntegrityError("File proyek tidak dapat dibaca untuk fingerprint.") from error
    return digest.hexdigest()


def _json_without_duplicate_keys(pairs: Iterable[Tuple[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise IntegrityError("Metadata memiliki nama field JSON duplikat.")
        result[key] = value
    return result


def _canonical_metadata_bytes(metadata_path: Path) -> bytes:
    try:
        raw = metadata_path.read_text(encoding="utf-8")
        metadata = json.loads(raw, object_pairs_hook=_json_without_duplicate_keys)
        if not isinstance(metadata, dict):
            raise IntegrityError("Metadata root harus berupa object JSON.")
        metadata.pop("approval", None)
        return json.dumps(
            metadata,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    except IntegrityError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
        raise IntegrityError("Metadata tidak dapat dikanonisasi untuk fingerprint.") from error


def _validate_metadata_envelope(metadata: Any) -> Dict[str, Any]:
    if not isinstance(metadata, dict):
        raise IntegrityError("Metadata root harus berupa object JSON.")
    required = {"schema_version", "framework_version", "tier", "privacy"}
    allowed = required | {"approval", "extensions"}
    if not required.issubset(metadata) or set(metadata) - allowed:
        raise IntegrityError("Metadata memiliki field wajib hilang atau field root tidak dikenal.")
    schema_version = metadata.get("schema_version")
    if type(schema_version) is not int or schema_version not in (1, 2):
        raise IntegrityError("Schema metadata tidak didukung.")
    framework_version = metadata.get("framework_version")
    if not isinstance(framework_version, str) or not SEMVER_RE.fullmatch(framework_version):
        raise IntegrityError("framework_version harus berupa SemVer.")
    if metadata.get("tier") not in ("Lite", "Standard", "Full"):
        raise IntegrityError("Tier metadata tidak valid.")
    privacy = metadata.get("privacy")
    if (
        not isinstance(privacy, dict)
        or set(privacy) != {"mode"}
        or privacy.get("mode") not in ("local-only", "private-git", "public-git")
    ):
        raise IntegrityError("Privacy metadata tidak valid.")
    if "extensions" in metadata and not isinstance(metadata["extensions"], dict):
        raise IntegrityError("extensions harus berupa object.")
    if "approval" in metadata and not isinstance(metadata["approval"], dict):
        raise IntegrityError("Approval metadata harus berupa object.")
    return metadata


def build_manifest(project_root: Path) -> ProjectManifest:
    root = Path(project_root).absolute()
    first_inventory = _scan_paths(root)
    root = root.resolve(strict=True)
    entries: List[ManifestEntry] = []
    for relative, path in first_inventory:
        try:
            info = path.lstat()
        except OSError as error:
            raise IntegrityError("File proyek berubah saat inventarisasi.") from error
        if _is_reparse_point(path, info) or not stat.S_ISREG(info.st_mode):
            raise IntegrityError("File proyek berubah menjadi tipe yang tidak aman.")
        expected = _signature(info)
        if relative == ".web-plan.json":
            canonical = _canonical_metadata_bytes(path)
            digest = hashlib.sha256(canonical).hexdigest()
            try:
                after = path.lstat()
            except OSError as error:
                raise IntegrityError("Metadata berubah saat fingerprint dihitung.") from error
            if _signature(after) != expected:
                raise IntegrityError("Metadata berubah saat fingerprint dihitung.")
        elif _is_utf8_text(path, expected):
            digest = _hash_text_file(path, expected)
        else:
            digest = _hash_raw_file(path, expected)
        entries.append(ManifestEntry(relative, digest))

    second_inventory = _scan_paths(root)
    if [(name, path) for name, path in first_inventory] != [
        (name, path) for name, path in second_inventory
    ]:
        raise IntegrityError("Daftar file proyek berubah saat fingerprint dihitung.")

    manifest_data = {
        "manifest_version": MANIFEST_VERSION,
        "algorithm": "sha256",
        "files": [entry.to_dict() for entry in entries],
    }
    manifest_bytes = json.dumps(
        manifest_data, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    project_digest = hashlib.sha256(
        b"web-plan-fingerprint-v1\n" + manifest_bytes
    ).hexdigest()
    return ProjectManifest(FINGERPRINT_PREFIX + project_digest, tuple(entries))


def compare_manifests(
    previous: Iterable[Dict[str, str]], current: Iterable[ManifestEntry]
) -> FileChanges:
    old_map = {entry["path"]: entry["sha256"] for entry in previous}
    new_map = {entry.path: entry.sha256 for entry in current}
    old_paths = set(old_map)
    new_paths = set(new_map)
    return FileChanges(
        added=tuple(sorted(new_paths - old_paths, key=str.casefold)),
        deleted=tuple(sorted(old_paths - new_paths, key=str.casefold)),
        modified=tuple(
            sorted(
                (path for path in old_paths & new_paths if old_map[path] != new_map[path]),
                key=str.casefold,
            )
        ),
    )


def _validate_v2_approval(approval: Any) -> Tuple[str, List[Dict[str, str]]]:
    if not isinstance(approval, dict):
        raise IntegrityError("Approval metadata v2 tidak valid.")
    required = {"manifest_version", "fingerprint", "files", "approved_at"}
    allowed = required | {"approved_by", "acknowledged_findings"}
    if set(approval) - allowed or not required.issubset(approval):
        raise IntegrityError("Approval metadata v2 memiliki field hilang/tidak dikenal.")
    if approval.get("manifest_version") != MANIFEST_VERSION:
        raise IntegrityError("Versi manifest approval tidak didukung.")
    fingerprint = approval.get("fingerprint")
    if not isinstance(fingerprint, str) or not FINGERPRINT_RE.fullmatch(fingerprint):
        raise IntegrityError("Fingerprint approval harus sha256:<64 lowercase hex>.")
    approved_at = approval.get("approved_at")
    if not isinstance(approved_at, str) or not RFC3339_UTC_RE.fullmatch(approved_at):
        raise IntegrityError("Timestamp approval harus RFC 3339 UTC.")
    try:
        parsed_timestamp = datetime.fromisoformat(approved_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise IntegrityError("Timestamp approval harus RFC 3339 UTC.") from error
    if parsed_timestamp.tzinfo is None or not approved_at.endswith("Z"):
        raise IntegrityError("Timestamp approval harus memiliki zona UTC Z.")
    approved_by = approval.get("approved_by")
    if approved_by is not None and (
        not isinstance(approved_by, str) or not approved_by.strip()
    ):
        raise IntegrityError("Label approved_by harus non-empty jika disediakan.")
    files = approval.get("files")
    if not isinstance(files, list):
        raise IntegrityError("Manifest approval harus berupa array.")
    normalized_files: List[Dict[str, str]] = []
    last_path: Optional[bytes] = None
    seen = set()
    portable_seen = set()
    for entry in files:
        if not isinstance(entry, dict) or set(entry) != {"path", "sha256"}:
            raise IntegrityError("Entry manifest approval tidak valid.")
        path = entry["path"]
        digest = entry["sha256"]
        if (
            not isinstance(path, str)
            or not path
            or unicodedata.normalize("NFC", path) != path
            or "\\" in path
            or PurePosixPath(path).is_absolute()
            or any(part in ("", ".", "..") for part in path.split("/"))
            or not isinstance(digest, str)
            or not re.fullmatch(r"[0-9a-f]{64}", digest)
        ):
            raise IntegrityError("Path atau digest pada manifest approval tidak valid.")
        path_bytes = _utf8_path_key(path)
        portable = _portable_key(path)
        if (
            path in seen
            or portable in portable_seen
            or (last_path is not None and path_bytes <= last_path)
        ):
            raise IntegrityError("Manifest approval harus unik dan terurut.")
        seen.add(path)
        portable_seen.add(portable)
        last_path = path_bytes
        normalized_files.append({"path": path, "sha256": digest})
    acknowledgments = approval.get("acknowledged_findings", [])
    if not isinstance(acknowledgments, list):
        raise IntegrityError("Acknowledged findings harus berupa array.")
    from web_plan_governance import ACKNOWLEDGEABLE_FINDINGS

    acknowledged_ids = set()
    for entry in acknowledgments:
        if not isinstance(entry, dict) or set(entry) - {
            "finding_id",
            "acknowledged_at",
            "acknowledged_by",
        } or not {"finding_id", "acknowledged_at"}.issubset(entry):
            raise IntegrityError("Acknowledgment metadata tidak valid.")
        finding_id = entry["finding_id"]
        acknowledged_at = entry["acknowledged_at"]
        if (
            not isinstance(finding_id, str)
            or finding_id not in ACKNOWLEDGEABLE_FINDINGS
            or not isinstance(acknowledged_at, str)
            or not RFC3339_UTC_RE.fullmatch(acknowledged_at)
            or finding_id in acknowledged_ids
        ):
            raise IntegrityError("Acknowledgment finding atau timestamp tidak valid.")
        try:
            datetime.fromisoformat(acknowledged_at.replace("Z", "+00:00"))
        except ValueError as error:
            raise IntegrityError("Timestamp acknowledgment tidak valid.") from error
        acknowledged_by = entry.get("acknowledged_by")
        if acknowledged_by is not None and (
            not isinstance(acknowledged_by, str) or not acknowledged_by.strip()
        ):
            raise IntegrityError("Label acknowledgment harus non-empty jika disediakan.")
        acknowledged_ids.add(finding_id)
    return fingerprint, normalized_files


def get_approval_state(project_root: Path) -> ApprovalState:
    root = Path(project_root).absolute()
    _scan_paths(root)
    root = root.resolve(strict=True)
    metadata_path = root / ".web-plan.json"
    try:
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except FileNotFoundError:
        return ApprovalState(
            "LEGACY_UNVERIFIABLE",
            None,
            FileChanges((), (), ()),
            "Metadata tidak ditemukan; proyek legacy tidak dapat memiliki approval terverifikasi.",
        )
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError) as error:
        raise IntegrityError("Metadata tidak dapat dibaca untuk memeriksa approval.") from error
    metadata = _validate_metadata_envelope(metadata)
    schema_version = metadata.get("schema_version")
    approval = metadata.get("approval")
    if approval is None:
        return ApprovalState("MISSING", None, FileChanges((), (), ()), "Approval belum dibuat.")
    if schema_version == 1:
        if isinstance(approval, dict) and set(approval).issubset({"fingerprint"}):
            legacy_fingerprint = approval.get("fingerprint")
            if legacy_fingerprint is not None and (
                not isinstance(legacy_fingerprint, str)
                or not FINGERPRINT_RE.fullmatch(legacy_fingerprint)
            ):
                return ApprovalState(
                    "INVALID",
                    None,
                    FileChanges((), (), ()),
                    "Approval v1 memiliki fingerprint tidak valid.",
                )
            return ApprovalState(
                "LEGACY_UNVERIFIABLE",
                None,
                FileChanges((), (), ()),
                "Approval v1 tidak memiliki manifest per-file.",
            )
        return ApprovalState("INVALID", None, FileChanges((), (), ()), "Approval v1 tidak valid.")
    if schema_version != 2:
        return ApprovalState(
            "INVALID", None, FileChanges((), (), ()), "Schema metadata tidak didukung."
        )
    try:
        stored_fingerprint, stored_files = _validate_v2_approval(approval)
    except IntegrityError as error:
        return ApprovalState(
            "INVALID", None, FileChanges((), (), ()), str(error)
        )
    current = build_manifest(root)
    changes = compare_manifests(stored_files, current.files)
    if stored_fingerprint == current.fingerprint and not changes.changed:
        return ApprovalState("CURRENT", current, changes, "Approval sesuai dengan proyek saat ini.")
    return ApprovalState("STALE", current, changes, "Perubahan file membuat approval lama stale.")


def _reject_secret_label(value: str) -> None:
    # Reuse the Phase 1 scanner's patterns rather than creating a second policy.
    from web_plan_validator import SECRET_PATTERNS

    if any(pattern.search(value) for _, pattern in SECRET_PATTERNS):
        raise IntegrityError("Label approval menyerupai secret dan tidak disimpan.")


def _atomic_replace_metadata(
    root: Path,
    metadata_path: Path,
    updated: Dict[str, Any],
    expected_fingerprint: str,
    original_metadata_signature: Tuple[int, int, int, int, int],
) -> None:
    serialized = (
        json.dumps(updated, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode("utf-8")
    temporary_path: Optional[Path] = None
    temporary_directory = root / ".web-plan" / "tmp"
    try:
        metadata_dir = root / ".web-plan"
        if metadata_dir.exists():
            metadata_info = metadata_dir.lstat()
            if _is_reparse_point(metadata_dir, metadata_info) or not stat.S_ISDIR(
                metadata_info.st_mode
            ):
                raise IntegrityError("Folder .web-plan bukan direktori fisik yang aman.")
        temporary_directory.mkdir(parents=True, exist_ok=True)
        temporary_dir_info = temporary_directory.lstat()
        if _is_reparse_point(temporary_directory, temporary_dir_info):
            raise IntegrityError("Folder temporary metadata tidak aman.")
        metadata_info = metadata_path.lstat()
        if (
            _is_reparse_point(metadata_path, metadata_info)
            or _signature(metadata_info) != original_metadata_signature
        ):
            raise IntegrityError("Metadata berubah sebelum temporary file dibuat.")
        mode = stat.S_IMODE(metadata_info.st_mode)
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".web-plan-",
            suffix=".tmp",
            dir=str(temporary_directory),
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(serialized)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.chmod(temporary_path, mode)
        if build_manifest(root).fingerprint != expected_fingerprint:
            raise IntegrityError("Fingerprint berubah sebelum metadata ditulis; proses dibatalkan.")
        latest_metadata = metadata_path.lstat()
        if (
            _is_reparse_point(metadata_path, latest_metadata)
            or _signature(latest_metadata) != original_metadata_signature
        ):
            raise IntegrityError("Metadata berubah setelah konfirmasi; proses dibatalkan.")
        os.replace(str(temporary_path), str(metadata_path))
        temporary_path = None
    except IntegrityError:
        raise
    except OSError as error:
        raise IntegrityError("Metadata tidak dapat ditulis secara atomik.") from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as error:
                raise IntegrityError("File sementara metadata tidak dapat dibersihkan.") from error


def write_approval(
    project_root: Path,
    expected_fingerprint: str,
    approved_by: Optional[str] = None,
) -> ProjectManifest:
    root = Path(project_root).absolute()
    _scan_paths(root)
    root = root.resolve(strict=True)
    metadata_path = root / ".web-plan.json"
    if not FINGERPRINT_RE.fullmatch(expected_fingerprint):
        raise IntegrityError("Fingerprint konfirmasi tidak valid.")
    try:
        metadata_info = metadata_path.lstat()
        if _is_reparse_point(metadata_path, metadata_info) or not stat.S_ISREG(
            metadata_info.st_mode
        ):
            raise IntegrityError("Metadata bukan file reguler yang aman.")
        original_metadata_signature = _signature(metadata_info)
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError) as error:
        raise IntegrityError("Metadata tidak dapat dibaca untuk approval.") from error
    try:
        metadata = _validate_metadata_envelope(metadata)
    except IntegrityError:
        raise IntegrityError("Metadata tidak valid untuk approval.") from None
    if metadata.get("schema_version") != 2:
        raise IntegrityError("Approval hanya mendukung metadata v2; migrasi eksplisit diperlukan.")
    if "approval" in metadata:
        try:
            _validate_v2_approval(metadata["approval"])
        except IntegrityError as error:
            raise IntegrityError(
                "Approval yang sudah ada tidak valid dan tidak akan ditimpa."
            ) from error
    if approved_by is not None:
        _reject_secret_label(approved_by)

    current = build_manifest(root)
    if current.fingerprint != expected_fingerprint:
        raise IntegrityError("Fingerprint berubah setelah preview; approval dibatalkan.")

    approval: Dict[str, Any] = {
        "manifest_version": MANIFEST_VERSION,
        "fingerprint": current.fingerprint,
        "files": [entry.to_dict() for entry in current.files],
        "approved_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace(
            "+00:00", "Z"
        ),
    }
    if approved_by and approved_by.strip():
        approval["approved_by"] = approved_by.strip()
    updated = dict(metadata)
    updated["approval"] = approval
    _atomic_replace_metadata(
        root, metadata_path, updated, expected_fingerprint, original_metadata_signature
    )
    return current


def acknowledge_finding(
    project_root: Path,
    expected_fingerprint: str,
    finding_id: str,
    acknowledged_by: Optional[str] = None,
) -> None:
    from web_plan_governance import ACKNOWLEDGEABLE_FINDINGS

    if not isinstance(finding_id, str) or finding_id not in ACKNOWLEDGEABLE_FINDINGS:
        raise IntegrityError("Finding ini tidak dapat di-acknowledge.")
    if acknowledged_by is not None:
        _reject_secret_label(acknowledged_by)
    root = Path(project_root).absolute()
    _scan_paths(root)
    root = root.resolve(strict=True)
    state = get_approval_state(root)
    if state.state != "CURRENT" or state.current is None:
        raise IntegrityError("Acknowledgment hanya dapat ditambahkan pada approval CURRENT.")
    if state.current.fingerprint != expected_fingerprint:
        raise IntegrityError("Fingerprint acknowledgment tidak cocok dengan proyek.")
    metadata_path = root / ".web-plan.json"
    try:
        metadata_info = metadata_path.lstat()
        if _is_reparse_point(metadata_path, metadata_info) or not stat.S_ISREG(
            metadata_info.st_mode
        ):
            raise IntegrityError("Metadata bukan file reguler yang aman.")
        original_signature = _signature(metadata_info)
        metadata = _validate_metadata_envelope(
            json.loads(
                metadata_path.read_text(encoding="utf-8"),
                object_pairs_hook=_json_without_duplicate_keys,
            )
        )
    except IntegrityError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise IntegrityError("Metadata acknowledgment tidak dapat dibaca.") from error
    approval = metadata.get("approval")
    fingerprint, _ = _validate_v2_approval(approval)
    if fingerprint != expected_fingerprint:
        raise IntegrityError("Fingerprint approval berubah; acknowledgment dibatalkan.")
    acknowledgments = list(approval.get("acknowledged_findings", []))
    if any(entry["finding_id"] == finding_id for entry in acknowledgments):
        raise IntegrityError("Finding ini sudah di-acknowledge untuk fingerprint saat ini.")
    entry: Dict[str, str] = {
        "finding_id": finding_id,
        "acknowledged_at": datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z"),
    }
    if acknowledged_by and acknowledged_by.strip():
        entry["acknowledged_by"] = acknowledged_by.strip()
    acknowledgments.append(entry)
    approval["acknowledged_findings"] = acknowledgments
    updated = dict(metadata)
    updated["approval"] = approval
    _atomic_replace_metadata(
        root, metadata_path, updated, expected_fingerprint, original_signature
    )


def format_changes(changes: FileChanges) -> str:
    lines = []
    for label, paths in (
        ("Added", changes.added),
        ("Deleted", changes.deleted),
        ("Modified", changes.modified),
    ):
        lines.extend(f"{label}: {_redact_path(path)}" for path in paths)
    return "\n".join(lines) if lines else "Tidak ada perubahan file."


def safe_display_path(path: str) -> str:
    return _redact_path(path)
