"""Explicit, backed-up migration of Web Plan metadata schema v1 to v2."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from web_plan_integrity import (
    IntegrityError,
    _atomic_replace_metadata,
    _json_without_duplicate_keys,
    _scan_paths,
    _signature,
    _validate_metadata_envelope,
    build_manifest,
    get_approval_state,
    safe_display_path,
)


class MigrationError(Exception):
    """A safe migration error with sensitive file contents omitted."""


@dataclass(frozen=True)
class MigrationPlan:
    project: Path
    metadata_path: Path
    original_bytes: bytes
    original_hash: str
    project_fingerprint: str
    updated_metadata: Dict[str, Any]
    updated_bytes: bytes
    plan_digest: str
    preserved_legacy_approval: bool

    @property
    def confirmation_phrase(self) -> str:
        return f"MIGRATE {self.plan_digest[:12]}"


@dataclass(frozen=True)
class MigrationResult:
    code: int
    plan: Optional[MigrationPlan]
    backup_path: Optional[Path]
    message: str


def _read_metadata(path: Path) -> Tuple[bytes, Dict[str, Any]]:
    def reject_constant(value: str) -> None:
        raise ValueError(f"Unsupported JSON constant: {value}")

    try:
        info = path.lstat()
        if path.is_symlink() or not stat.S_ISREG(info.st_mode):
            raise MigrationError("Metadata harus berupa file reguler.")
        raw = path.read_bytes()
        metadata = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
            parse_constant=reject_constant,
        )
    except MigrationError:
        raise
    except (OSError, UnicodeError, ValueError, IntegrityError) as error:
        raise MigrationError(
            "Metadata tidak dapat dibaca atau memiliki JSON yang tidak valid."
        ) from error
    if not isinstance(metadata, dict):
        raise MigrationError("Root metadata harus berupa object JSON.")
    return raw, metadata


def build_migration_plan(project_path: Path) -> MigrationPlan:
    project = Path(project_path).absolute()
    try:
        _scan_paths(project)
        project = project.resolve(strict=True)
    except (IntegrityError, OSError, RuntimeError) as error:
        raise MigrationError("Folder proyek tidak dapat diperiksa dengan aman.") from error
    metadata_path = project / ".web-plan.json"
    original_bytes, metadata = _read_metadata(metadata_path)
    try:
        _validate_metadata_envelope(metadata)
    except IntegrityError as error:
        raise MigrationError("Metadata tidak valid; migrasi tidak dapat diusulkan.") from error
    if metadata.get("schema_version") != 1:
        raise MigrationError("Migrasi eksplisit hanya mendukung metadata schema v1.")

    updated = dict(metadata)
    updated["schema_version"] = 2
    preserved_legacy_approval = "approval" in updated
    legacy_approval = updated.pop("approval", None)
    if preserved_legacy_approval:
        extensions = dict(updated.get("extensions", {}))
        existing_web_plan = extensions.get("web_plan", {})
        if not isinstance(existing_web_plan, dict):
            raise MigrationError(
                "extensions.web_plan harus berupa object agar data lama tetap aman."
            )
        web_plan = dict(existing_web_plan)
        if "legacy_approval_v1" in web_plan:
            raise MigrationError(
                "extensions.web_plan.legacy_approval_v1 sudah terisi; "
                "migrasi tidak akan menimpa data tersebut."
            )
        web_plan["legacy_approval_v1"] = legacy_approval
        extensions["web_plan"] = web_plan
        updated["extensions"] = extensions
    try:
        updated_bytes = (
            json.dumps(updated, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        ).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise MigrationError("Metadata memiliki nilai yang tidak dapat dimigrasikan.") from error
    try:
        fingerprint = build_manifest(project).fingerprint
    except IntegrityError as error:
        raise MigrationError("Fingerprint proyek tidak dapat dihitung.") from error
    original_hash = hashlib.sha256(original_bytes).hexdigest()
    plan_data = {
        "project": project.name,
        "metadata_sha256": original_hash,
        "project_fingerprint": fingerprint,
        "updated_metadata_sha256": hashlib.sha256(updated_bytes).hexdigest(),
        "preserved_legacy_approval": preserved_legacy_approval,
    }
    plan_digest = hashlib.sha256(
        json.dumps(plan_data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        .encode("utf-8")
    ).hexdigest()
    return MigrationPlan(
        project,
        metadata_path,
        original_bytes,
        original_hash,
        fingerprint,
        updated,
        updated_bytes,
        plan_digest,
        preserved_legacy_approval,
    )


def _format_plan(plan: MigrationPlan) -> str:
    lines = [
        f"Project: {safe_display_path(plan.project.name)}",
        "Metadata schema: v1 -> v2",
        "Change: schema_version; legacy approval is archived and deactivated",
    ]
    if plan.preserved_legacy_approval:
        lines.append(
            "Preserve: legacy approval moved to "
            "extensions.web_plan.legacy_approval_v1 (not an active approval)"
        )
    lines.extend(
        [
            "Backup: .web-plan/backups/migrations/<unique-id>/web-plan.json",
            f"Plan fingerprint: {plan.plan_digest}",
        ]
    )
    return "\n".join(lines)


def _ensure_backup_directory(path: Path, project: Path) -> None:
    try:
        path.relative_to(project)
    except ValueError as error:
        raise MigrationError("Folder backup harus berada di dalam proyek.") from error
    if path == project:
        return
    try:
        info = path.lstat()
    except FileNotFoundError:
        _ensure_backup_directory(path.parent, project)
        try:
            path.mkdir()
        except FileExistsError:
            _ensure_backup_directory(path, project, created)
            return
        return
    except OSError as error:
        raise MigrationError("Folder backup tidak dapat diperiksa.") from error
    if path.is_symlink() or not stat.S_ISDIR(info.st_mode):
        raise MigrationError("Folder backup harus berupa direktori fisik.")


def _write_atomic(path: Path, content: bytes, expected_hash: str) -> None:
    temporary_path: Optional[Path] = None
    try:
        original_info = path.lstat()
        if path.is_symlink() or not stat.S_ISREG(original_info.st_mode):
            raise MigrationError("Metadata berubah menjadi tipe file yang tidak aman.")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
            raise MigrationError("Metadata berubah sebelum rollback; perubahan dipertahankan.")
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".web-plan-migration-",
            suffix=".tmp",
            dir=str(path.parent),
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.chmod(temporary_path, stat.S_IMODE(original_info.st_mode))
        latest_info = path.lstat()
        if (
            path.is_symlink()
            or not stat.S_ISREG(latest_info.st_mode)
            or _signature(latest_info) != _signature(original_info)
            or hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash
        ):
            raise MigrationError(
                "Metadata berubah sebelum rollback; perubahan dipertahankan."
            )
        os.replace(str(temporary_path), str(path))
        temporary_path = None
    except OSError as error:
        raise MigrationError("Metadata tidak dapat diperbarui secara atomik.") from error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as error:
                raise MigrationError("File sementara migrasi tidak dapat dibersihkan.") from error


def _make_backup(plan: MigrationPlan) -> Path:
    backup_root = plan.project / ".web-plan" / "backups" / "migrations"
    _ensure_backup_directory(backup_root, plan.project)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for sequence in range(1, 1000):
        backup_dir = backup_root / f"{timestamp}-{plan.plan_digest[:12]}-{sequence:03d}"
        try:
            backup_dir.mkdir()
            break
        except FileExistsError:
            continue
        except OSError as error:
            raise MigrationError("Folder backup migrasi tidak dapat dibuat.") from error
    else:
        raise MigrationError("Folder backup unik tidak dapat ditentukan.")
    backup_file = backup_dir / "web-plan.json"
    try:
        with backup_file.open("xb") as stream:
            stream.write(plan.original_bytes)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError as error:
        try:
            backup_file.unlink(missing_ok=True)
            backup_dir.rmdir()
        except OSError:
            pass
        raise MigrationError("Backup metadata migrasi tidak dapat dibuat.") from error
    try:
        backup_verified = hashlib.sha256(backup_file.read_bytes()).hexdigest()
    except OSError as error:
        raise MigrationError("Backup metadata migrasi tidak dapat diverifikasi.") from error
    if backup_verified != plan.original_hash:
        try:
            backup_file.unlink()
            backup_dir.rmdir()
        except OSError:
            pass
        raise MigrationError("Verifikasi backup metadata migrasi gagal.")
    return backup_file


def _restore_backup(plan: MigrationPlan, backup_path: Path) -> None:
    try:
        info = plan.metadata_path.lstat()
        if plan.metadata_path.is_symlink() or not stat.S_ISREG(info.st_mode):
            raise MigrationError("Metadata berubah menjadi tipe file yang tidak aman.")
        current_hash = hashlib.sha256(plan.metadata_path.read_bytes()).hexdigest()
        expected_updated_hash = hashlib.sha256(plan.updated_bytes).hexdigest()
        if current_hash != expected_updated_hash:
            raise MigrationError(
                "Metadata berubah setelah migrasi; rollback otomatis tidak akan menimpa perubahan."
            )
        _write_atomic(
            plan.metadata_path,
            backup_path.read_bytes(),
            expected_updated_hash,
        )
    except MigrationError:
        raise
    except OSError as error:
        raise MigrationError("Rollback metadata migrasi tidak dapat diselesaikan.") from error


def _apply_migration(plan: MigrationPlan) -> Path:
    try:
        info = plan.metadata_path.lstat()
        if plan.metadata_path.is_symlink() or not stat.S_ISREG(info.st_mode):
            raise MigrationError("Metadata berubah menjadi tipe file yang tidak aman.")
        current_bytes = plan.metadata_path.read_bytes()
        if hashlib.sha256(current_bytes).hexdigest() != plan.original_hash:
            raise MigrationError("Metadata berubah setelah preview; migrasi dibatalkan.")
        if build_manifest(plan.project).fingerprint != plan.project_fingerprint:
            raise MigrationError("Fingerprint proyek berubah setelah preview; migrasi dibatalkan.")
        info = plan.metadata_path.lstat()
        if plan.metadata_path.is_symlink() or not stat.S_ISREG(info.st_mode):
            raise MigrationError("Metadata bukan file reguler yang aman.")
        original_signature = _signature(info)
        backup_path = _make_backup(plan)
        _atomic_replace_metadata(
            plan.project,
            plan.metadata_path,
            plan.updated_metadata,
            plan.project_fingerprint,
            original_signature,
        )
        try:
            if plan.metadata_path.read_bytes() != plan.updated_bytes:
                raise MigrationError(
                    "Metadata berubah selama verifikasi migrasi."
                )
            state = get_approval_state(plan.project)
            if state.state != "MISSING":
                raise MigrationError(
                    "Verifikasi migrasi gagal; approval harus tidak aktif setelah migrasi."
                )
            _, migrated_metadata = _read_metadata(plan.metadata_path)
            _validate_metadata_envelope(migrated_metadata)
            if migrated_metadata.get("schema_version") != 2:
                raise MigrationError("Verifikasi schema migrasi gagal.")
            if plan.preserved_legacy_approval:
                extensions = migrated_metadata.get("extensions")
                web_plan = extensions.get("web_plan") if isinstance(extensions, dict) else None
                if (
                    not isinstance(web_plan, dict)
                    or web_plan.get("legacy_approval_v1")
                    != plan.updated_metadata["extensions"]["web_plan"][
                        "legacy_approval_v1"
                    ]
                ):
                    raise MigrationError("Verifikasi arsip approval lama gagal.")
        except (IntegrityError, MigrationError, OSError) as error:
            try:
                _restore_backup(plan, backup_path)
            except MigrationError as rollback_error:
                raise MigrationError(
                    "Verifikasi gagal dan rollback tidak lengkap; backup harus diperiksa."
                ) from rollback_error
            raise MigrationError(
                "Verifikasi migrasi gagal; metadata telah dipulihkan dari backup."
            ) from error
        return backup_path
    except IntegrityError as error:
        raise MigrationError("Migrasi tidak dapat diverifikasi secara aman.") from error


def migrate_project(
    project_path: Path,
    apply: bool = False,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> MigrationResult:
    plan = build_migration_plan(project_path)
    output_fn(_format_plan(plan))
    if not apply:
        return MigrationResult(0, plan, None, "Preview migrasi selesai; belum ada file yang diubah.")
    try:
        confirmation = input_fn(
            f"Ketik {plan.confirmation_phrase} untuk menerapkan migrasi: "
        ).strip()
    except EOFError:
        return MigrationResult(1, plan, None, "Konfirmasi tidak tersedia; migrasi dibatalkan.")
    if confirmation != plan.confirmation_phrase:
        return MigrationResult(1, plan, None, "Konfirmasi tidak cocok; migrasi dibatalkan.")
    backup_path = _apply_migration(plan)
    return MigrationResult(
        0,
        plan,
        backup_path,
        "Migrasi berhasil; metadata telah diverifikasi dan approval lama tidak aktif.",
    )
