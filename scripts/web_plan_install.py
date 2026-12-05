"""Transactional, non-destructive installer for the global Web Plan skill."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Callable, Dict, List, Optional, Tuple

from web_plan_integrity import safe_display_path


MANIFEST_NAME = ".web-plan-install-manifest.json"
TARGET_PATHS = {
    "antigravity": Path(".gemini/config/skills/web-plan"),
    "claude": Path(".claude/skills/web-plan"),
    "cursor": Path(".cursor/skills/web-plan"),
}
HASH_RE = re.compile(r"^[0-9a-f]{64}$")
REPARSE_FLAG = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


class InstallError(Exception):
    """A safe installer error with no OS exception details."""


@dataclass(frozen=True)
class InstallPlan:
    target_name: str
    target: Path
    source_files: Dict[str, str]
    observed_files: Dict[str, Optional[str]]
    previous_files: Dict[str, str]
    observed_manifest_hash: Optional[str]
    target_identity: Optional[Tuple[int, int]]
    actions: Tuple[Tuple[str, str], ...]
    unchanged: Tuple[str, ...]
    conflicts: Tuple[str, ...]
    obsolete: Tuple[str, ...]
    manifest_changed: bool
    plan_digest: str

    @property
    def has_changes(self) -> bool:
        return bool(self.actions or self.manifest_changed)

    @property
    def confirmation_phrase(self) -> str:
        return f"INSTALL {self.target_name} {self.plan_digest[:12]}"


@dataclass(frozen=True)
class InstallResult:
    code: int
    plan: Optional[InstallPlan]
    backup_path: Optional[Path]
    message: str


def _unique_json_object(
    pairs: List[Tuple[str, object]],
) -> Dict[str, object]:
    result: Dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise InstallError("Manifest instalasi memiliki field JSON duplikat.")
        result[key] = value
    return result


def _safe_relative(value: str) -> bool:
    path = PurePosixPath(value)
    return bool(
        value
        and not path.is_absolute()
        and "\\" not in value
        and all(part not in ("", ".", "..") for part in value.split("/"))
    )


def _is_reparse(path: Path, info: os.stat_result) -> bool:
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0) & REPARSE_FLAG
    )


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            while True:
                block = stream.read(1024 * 1024)
                if not block:
                    break
                digest.update(block)
    except OSError as error:
        raise InstallError("File tidak dapat dibaca untuk perbandingan.") from error
    return digest.hexdigest()


def _inventory(root: Path) -> Dict[str, Path]:
    result: Dict[str, Path] = {}
    try:
        root_info = root.lstat()
    except OSError as error:
        raise InstallError("Folder sumber skill tidak dapat diperiksa.") from error
    if _is_reparse(root, root_info) or not stat.S_ISDIR(root_info.st_mode):
        raise InstallError("Folder sumber atau tujuan harus berupa direktori fisik.")
    def fail_walk(error: OSError) -> None:
        raise InstallError("Folder skill tidak dapat diinventarisasi.") from error

    for current, dirnames, filenames in os.walk(
        root, topdown=True, onerror=fail_walk, followlinks=False
    ):
        base = Path(current)
        for name in list(dirnames):
            path = base / name
            try:
                info = path.lstat()
            except OSError as error:
                raise InstallError("Folder skill berubah saat inventarisasi.") from error
            if _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode):
                raise InstallError("Symlink, junction, dan folder khusus tidak didukung.")
        for name in filenames:
            path = base / name
            try:
                info = path.lstat()
            except OSError as error:
                raise InstallError("File skill berubah saat inventarisasi.") from error
            if _is_reparse(path, info) or not stat.S_ISREG(info.st_mode):
                raise InstallError("File non-reguler atau reparse point tidak didukung.")
            relative = path.relative_to(root).as_posix()
            if not _safe_relative(relative):
                raise InstallError("Path file skill tidak aman.")
            result[relative] = path
        dirnames.sort()
        filenames.sort()
    return result


def _load_previous_manifest(target: Path) -> Dict[str, str]:
    path = target / MANIFEST_NAME
    try:
        info = path.lstat()
    except FileNotFoundError:
        return {}
    except OSError as error:
        raise InstallError("Manifest instalasi tidak dapat diperiksa.") from error
    if _is_reparse(path, info) or not stat.S_ISREG(info.st_mode):
        raise InstallError("Manifest instalasi bukan file reguler yang aman.")
    try:
        data = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_unique_json_object,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, InstallError) as error:
        raise InstallError("Manifest instalasi rusak; tidak ada file yang diubah.") from error
    if (
        not isinstance(data, dict)
        or set(data) != {"schema_version", "files"}
        or type(data.get("schema_version")) is not int
        or data.get("schema_version") != 1
        or not isinstance(data.get("files"), dict)
    ):
        raise InstallError("Bentuk manifest instalasi tidak didukung.")
    files = data["files"]
    if any(
        not isinstance(relative, str)
        or not _safe_relative(relative)
        or relative == MANIFEST_NAME
        or not isinstance(digest, str)
        or not HASH_RE.fullmatch(digest)
        for relative, digest in files.items()
    ):
        raise InstallError("Manifest instalasi memiliki path atau digest yang tidak valid.")
    return dict(files)


def _resolved_target(home: Path, target_name: str) -> Path:
    if target_name not in TARGET_PATHS:
        raise InstallError("Target harus antigravity, claude, atau cursor.")
    try:
        resolved_home = home.expanduser().resolve()
    except (OSError, RuntimeError) as error:
        raise InstallError("Home directory tidak dapat diperiksa.") from error
    target = resolved_home / TARGET_PATHS[target_name]
    try:
        resolved_parent = target.parent.resolve()
    except (OSError, RuntimeError) as error:
        raise InstallError("Folder tujuan tidak dapat diperiksa.") from error
    try:
        common = Path(os.path.commonpath((str(resolved_home), str(resolved_parent))))
    except ValueError as error:
        raise InstallError("Folder tujuan berada di luar home directory.") from error
    if os.path.normcase(str(common)) != os.path.normcase(str(resolved_home)):
        raise InstallError("Folder tujuan berada di luar home directory.")
    return resolved_parent / target.name


def _existing_file_hash(target: Path, relative: str) -> Optional[str]:
    path = target.joinpath(*PurePosixPath(relative).parts)
    current = target
    for part in PurePosixPath(relative).parts[:-1]:
        current = current / part
        try:
            info = current.lstat()
        except FileNotFoundError:
            return None
        except OSError as error:
            raise InstallError("Isi folder tujuan tidak dapat diperiksa.") from error
        if _is_reparse(current, info) or not stat.S_ISDIR(info.st_mode):
            raise InstallError("Path tujuan bertabrakan dengan file atau symlink.")
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as error:
        raise InstallError("File tujuan tidak dapat diperiksa.") from error
    if _is_reparse(path, info) or not stat.S_ISREG(info.st_mode):
        raise InstallError("File tujuan bukan file reguler yang aman.")
    return _hash_file(path)


def _build_plan(
    source: Path,
    target: Path,
    target_name: str,
    staged_source: Path,
) -> InstallPlan:
    staged_files = _inventory(staged_source)
    source_hashes = {
        relative: _hash_file(path) for relative, path in sorted(staged_files.items())
    }
    if MANIFEST_NAME in source_hashes:
        raise InstallError("Nama file sumber berkonflik dengan manifest installer.")

    try:
        target.lstat()
        target_exists = True
    except FileNotFoundError:
        target_exists = False
    except OSError as error:
        raise InstallError("Folder tujuan tidak dapat diperiksa.") from error
    if target_exists:
        try:
            target_info = target.lstat()
        except OSError as error:
            raise InstallError("Folder tujuan tidak dapat diperiksa.") from error
        if _is_reparse(target, target_info) or not stat.S_ISDIR(target_info.st_mode):
            raise InstallError("Folder tujuan bukan direktori fisik yang aman.")
        target_identity = (target_info.st_dev, target_info.st_ino)
        _inventory(target)
        previous = _load_previous_manifest(target)
    else:
        target_identity = None
        previous = {}

    actions: List[Tuple[str, str]] = []
    unchanged: List[str] = []
    conflicts: List[str] = []
    observed_files: Dict[str, Optional[str]] = {}
    for relative, new_hash in source_hashes.items():
        try:
            old_hash = _existing_file_hash(target, relative) if target_exists else None
        except InstallError:
            conflicts.append(relative)
            continue
        observed_files[relative] = old_hash
        if old_hash is None:
            if relative in previous:
                conflicts.append(relative)
            else:
                actions.append(("add", relative))
        elif old_hash == new_hash:
            unchanged.append(relative)
        elif previous.get(relative) == old_hash:
            actions.append(("update", relative))
        else:
            conflicts.append(relative)

    obsolete = sorted(set(previous) - set(source_hashes))
    new_manifest = json.dumps(
        {"schema_version": 1, "files": source_hashes},
        ensure_ascii=False,
        sort_keys=True,
        indent=2,
    ) + "\n"
    new_manifest_hash = hashlib.sha256(new_manifest.encode("utf-8")).hexdigest()
    old_manifest_hash = (
        _existing_file_hash(target, MANIFEST_NAME) if target_exists else None
    )
    manifest_changed = old_manifest_hash != new_manifest_hash
    plan_data = {
        "target": target_name,
        "source_files": source_hashes,
        "observed_files": observed_files,
        "observed_manifest_hash": old_manifest_hash,
        "target_identity": target_identity,
        "actions": actions,
        "manifest_changed": manifest_changed,
        "obsolete": obsolete,
    }
    plan_digest = hashlib.sha256(
        json.dumps(plan_data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        .encode("utf-8")
    ).hexdigest()
    return InstallPlan(
        target_name,
        target,
        source_hashes,
        observed_files,
        previous,
        old_manifest_hash,
        target_identity,
        tuple(actions),
        tuple(unchanged),
        tuple(conflicts),
        tuple(obsolete),
        manifest_changed,
        plan_digest,
    )


def _ensure_directory(path: Path, created: List[Path]) -> None:
    if path.exists():
        try:
            info = path.lstat()
        except OSError as error:
            raise InstallError("Folder tujuan berubah saat instalasi.") from error
        if _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode):
            raise InstallError("Komponen folder tujuan bukan direktori fisik.")
        return
    parent = path.parent
    if parent != path:
        _ensure_directory(parent, created)
    try:
        path.mkdir()
    except FileExistsError:
        info = path.lstat()
        if _is_reparse(path, info) or not stat.S_ISDIR(info.st_mode):
            raise InstallError("Komponen folder tujuan berubah menjadi tipe tidak aman.")
        return
    created.append(path)


def _atomic_copy(source: Path, destination: Path) -> None:
    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=f".{destination.name}.web-plan-",
            suffix=".tmp",
            dir=str(destination.parent),
            delete=False,
        ) as temporary:
            temp_path = Path(temporary.name)
            with source.open("rb") as input_stream:
                shutil.copyfileobj(input_stream, temporary)
            temporary.flush()
            os.fsync(temporary.fileno())
        shutil.copystat(source, temp_path)
        os.replace(str(temp_path), str(destination))
        temp_path = None
    except OSError as error:
        raise InstallError("File tidak dapat dipasang secara atomik.") from error
    finally:
        if temp_path is not None:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as error:
                raise InstallError("File temporary installer tidak dapat dibersihkan.") from error


def _copy_backup(source: Path, backup: Path, relative: str) -> None:
    destination = backup.joinpath(*PurePosixPath(relative).parts)
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(source, destination)
    except OSError as error:
        raise InstallError("Backup file installer tidak dapat dibuat.") from error


def _safe_backup_parent(parent: Path) -> Path:
    backup_parent = parent / ".web-plan-install-backups"
    if backup_parent.exists():
        info = backup_parent.lstat()
        if _is_reparse(backup_parent, info) or not stat.S_ISDIR(info.st_mode):
            raise InstallError("Folder backup installer bukan direktori fisik yang aman.")
    return backup_parent


def _verify_target_identity(plan: InstallPlan) -> None:
    try:
        info = plan.target.lstat()
    except FileNotFoundError:
        if plan.target_identity is None:
            return
        raise InstallError("Folder tujuan berubah setelah preview.")
    except OSError as error:
        raise InstallError("Folder tujuan tidak dapat diperiksa ulang.") from error
    if (
        _is_reparse(plan.target, info)
        or not stat.S_ISDIR(info.st_mode)
        or plan.target_identity is None
        or (info.st_dev, info.st_ino) != plan.target_identity
    ):
        raise InstallError("Folder tujuan berubah setelah preview.")


def _verify_plan_snapshot(plan: InstallPlan) -> None:
    _verify_target_identity(plan)
    for relative, expected_hash in plan.observed_files.items():
        if _existing_file_hash(plan.target, relative) != expected_hash:
            raise InstallError("File tujuan berubah setelah preview; instalasi dibatalkan.")
    if _existing_file_hash(plan.target, MANIFEST_NAME) != plan.observed_manifest_hash:
        raise InstallError("Manifest berubah setelah preview; instalasi dibatalkan.")


def _rollback(
    target: Path,
    backup: Path,
    changed: List[Tuple[str, Optional[str], str]],
    created_dirs: List[Path],
) -> List[str]:
    failures: List[str] = []
    for relative, old_hash, expected_new_hash in reversed(changed):
        destination = target.joinpath(*PurePosixPath(relative).parts)
        try:
            current_hash = _existing_file_hash(target, relative)
            if current_hash != expected_new_hash:
                failures.append(safe_display_path(relative))
                continue
            if old_hash is None:
                destination.unlink()
            else:
                backup_file = backup.joinpath(*PurePosixPath(relative).parts)
                _atomic_copy(backup_file, destination)
                if _hash_file(destination) != old_hash:
                    failures.append(safe_display_path(relative))
        except (OSError, InstallError):
            failures.append(safe_display_path(relative))
    for directory in reversed(created_dirs):
        try:
            directory.rmdir()
        except OSError:
            pass
    return failures


def _apply_plan(
    plan: InstallPlan,
    staged_source: Path,
    backup_stage: Path,
) -> Optional[Path]:
    parent = plan.target.parent
    created_dirs: List[Path] = []
    target_was_present = plan.target.exists()
    backup_path: Optional[Path] = None
    changes_to_apply = list(plan.actions)
    manifest_rel = MANIFEST_NAME
    _verify_plan_snapshot(plan)
    source_manifest = staged_source.parent / "new-install-manifest.json"
    source_manifest.write_bytes(
        (
            json.dumps(
                {"schema_version": 1, "files": plan.source_files},
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
            )
            + "\n"
        ).encode("utf-8")
    )

    if target_was_present:
        for action, relative in changes_to_apply:
            old_hash = _existing_file_hash(plan.target, relative)
            if old_hash is not None:
                _copy_backup(
                    plan.target.joinpath(*PurePosixPath(relative).parts),
                    backup_stage,
                    relative,
                )
        if plan.observed_manifest_hash is not None:
            _copy_backup(
                plan.target / manifest_rel,
                backup_stage,
                manifest_rel,
            )

    backup_hashes: Dict[str, str] = {}
    for path in backup_stage.rglob("*"):
        if path.is_file():
            relative = path.relative_to(backup_stage).as_posix()
            backup_hashes[relative] = _hash_file(path)

    if target_was_present and backup_hashes:
        backup_parent = _safe_backup_parent(parent)
        _ensure_directory(backup_parent, created_dirs)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        for sequence in range(1, 1000):
            candidate = backup_parent / f"{plan.target_name}-{timestamp}-{sequence:03d}"
            if not candidate.exists():
                backup_path = candidate
                break
        if backup_path is None:
            raise InstallError("Folder backup unik tidak dapat ditentukan.")
        _ensure_directory(backup_path, created_dirs)
        for relative in sorted(backup_hashes):
            source = backup_stage.joinpath(*PurePosixPath(relative).parts)
            destination = backup_path.joinpath(*PurePosixPath(relative).parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(source, destination)
            except OSError as error:
                raise InstallError("Backup persisten installer tidak dapat dibuat.") from error
            if _hash_file(destination) != backup_hashes[relative]:
                raise InstallError("Verifikasi backup persisten gagal.")
        (backup_path / "backup-manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "target": plan.target_name,
                    "files": backup_hashes,
                },
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    _verify_plan_snapshot(plan)
    _ensure_directory(plan.target, created_dirs)
    applied: List[Tuple[str, Optional[str], str]] = []
    try:
        for action, relative in changes_to_apply:
            source = staged_source.joinpath(*PurePosixPath(relative).parts)
            destination = plan.target.joinpath(*PurePosixPath(relative).parts)
            _ensure_directory(destination.parent, created_dirs)
            current_hash = _existing_file_hash(plan.target, relative)
            if current_hash != plan.observed_files.get(relative):
                raise InstallError("File tujuan berubah setelah preview; instalasi dibatalkan.")
            if action == "add" and current_hash is not None:
                raise InstallError("File baru muncul pada tujuan setelah preview.")
            if action == "update" and current_hash != plan.previous_files.get(relative):
                raise InstallError("File tujuan berubah setelah preview; instalasi dibatalkan.")
            old_hash = current_hash
            new_hash = plan.source_files[relative]
            _atomic_copy(source, destination)
            applied.append((relative, old_hash, new_hash))

        if plan.manifest_changed:
            current_manifest_hash = _existing_file_hash(plan.target, manifest_rel)
            expected_manifest_hash = plan.observed_manifest_hash
            if current_manifest_hash != expected_manifest_hash:
                raise InstallError("Manifest berubah setelah preview; instalasi dibatalkan.")
            _atomic_copy(source_manifest, plan.target / manifest_rel)
            applied.append((manifest_rel, expected_manifest_hash, _hash_file(source_manifest)))

        for relative, expected_hash in plan.source_files.items():
            if _existing_file_hash(plan.target, relative) != expected_hash:
                raise InstallError("Verifikasi file terpasang gagal.")
        if _existing_file_hash(plan.target, manifest_rel) != _hash_file(source_manifest):
            raise InstallError("Verifikasi manifest instalasi gagal.")
    except (OSError, InstallError) as error:
        rollback_failures = _rollback(
            plan.target,
            backup_path or backup_stage,
            applied,
            created_dirs,
        )
        if rollback_failures:
            failed_paths = ", ".join(rollback_failures)
            backup_notice = (
                f" Backup: {safe_display_path(str(backup_path))}."
                if backup_path is not None
                else " Tidak ada backup target sebelumnya."
            )
            raise InstallError(
                "Instalasi gagal dan rollback tidak lengkap untuk "
                f"{failed_paths}.{backup_notice}"
            ) from error
        raise InstallError("Instalasi gagal; perubahan yang sudah dilakukan telah di-rollback.") from error
    return backup_path


def _format_plan(plan: InstallPlan) -> str:
    lines = [
        f"Target: {safe_display_path(str(plan.target))}",
        f"Plan fingerprint: {plan.plan_digest}",
    ]
    for action, relative in plan.actions:
        lines.append(f"{action.upper()}: {safe_display_path(relative)}")
    if plan.manifest_changed:
        lines.append(f"REGISTER/UPDATE: {MANIFEST_NAME}")
    for relative in plan.unchanged:
        lines.append(f"UNCHANGED: {safe_display_path(relative)}")
    for relative in plan.obsolete:
        lines.append(
            f"PRESERVE OBSOLETE MANAGED FILE: {safe_display_path(relative)}"
        )
    for relative in plan.conflicts:
        lines.append(f"CONFLICT: {safe_display_path(relative)}")
    if not plan.has_changes:
        lines.append("Tidak ada perubahan yang diperlukan.")
    return "\n".join(lines)


def install_skill(
    target_name: str,
    source: Path,
    home: Path,
    apply: bool = False,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> InstallResult:
    target = _resolved_target(Path(home), target_name)
    source = Path(source)
    with tempfile.TemporaryDirectory(prefix="web-plan-install-") as temporary_directory:
        stage_root = Path(temporary_directory)
        staged_source = stage_root / "staged-skill"
        staged_source.mkdir()
        source_before = _inventory(source)
        source_before_hashes = {
            relative: _hash_file(path) for relative, path in source_before.items()
        }
        for relative, path in source_before.items():
            staged_path = staged_source.joinpath(*PurePosixPath(relative).parts)
            staged_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, staged_path)
        source_after = _inventory(source)
        source_after_hashes = {
            relative: _hash_file(path) for relative, path in source_after.items()
        }
        staged_hashes = {
            relative: _hash_file(path)
            for relative, path in _inventory(staged_source).items()
        }
        if (
            source_before_hashes != source_after_hashes
            or source_after_hashes != staged_hashes
        ):
            raise InstallError("Folder sumber berubah saat staging; jalankan ulang installer.")

        backup_stage = stage_root / "backup-stage"
        backup_stage.mkdir()
        plan = _build_plan(source, target, target_name, staged_source)
        output_fn(_format_plan(plan))
        if plan.conflicts:
            return InstallResult(2, plan, None, "Konflik harus ditinjau sebelum instalasi.")
        if not plan.has_changes:
            return InstallResult(0, plan, None, "Skill sudah versi terbaru.")
        if not apply:
            return InstallResult(0, plan, None, "Preview selesai; belum ada file yang diubah.")

        phrase = plan.confirmation_phrase
        try:
            confirmation = input_fn(
                f"Ketik {phrase} untuk menerapkan perubahan: "
            ).strip()
        except EOFError:
            return InstallResult(
                1, plan, None, "Konfirmasi tidak tersedia; instalasi dibatalkan."
            )
        if confirmation != phrase:
            return InstallResult(1, plan, None, "Konfirmasi tidak cocok; instalasi dibatalkan.")
        backup_path = _apply_plan(plan, staged_source, backup_stage)
        return InstallResult(
            0,
            plan,
            backup_path,
            "Instalasi berhasil dan file terverifikasi.",
        )


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Preview or safely install the Web Plan agent skill."
    )
    parser.add_argument("target", choices=tuple(TARGET_PATHS))
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument(
        "--apply",
        action="store_true",
        help="apply the preview after typing the exact confirmation phrase",
    )
    arguments = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / ".agents" / "skills" / "web-plan"
    try:
        result = install_skill(
            arguments.target,
            source,
            arguments.home,
            apply=arguments.apply,
        )
    except InstallError as error:
        print(f"Installer error: {error}")
        return 2
    except OSError as error:
        print(f"Installer error: {type(error).__name__}; detail disembunyikan.")
        return 3
    print(result.message)
    if result.backup_path:
        print(f"Backup: {safe_display_path(str(result.backup_path))}")
    return result.code


if __name__ == "__main__":
    raise SystemExit(main())
