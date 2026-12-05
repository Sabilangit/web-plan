"""Safe initialization of Web Plan project workspaces."""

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

from web_plan_integrity import (
    IntegrityError,
    SEMVER_RE,
    _is_reparse_point,
    _validate_metadata_envelope,
)
from web_plan_validator import DOCUMENT_FILES, TIER_MATRIX, TIERS


PROJECT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
PROGRESS_ROW_RE = re.compile(
    r"^\|\s*(\d{2})\s*\|\s*(`[^`]+`)\s*\|\s*[^|]*\|\s*`([^`]+)`\s*\|\s*([^|]*)\|$"
)


class ProjectInitError(Exception):
    """A safe, user-actionable project initialization error."""


@dataclass(frozen=True)
class InitializationPlan:
    name: str
    tier: str
    privacy_mode: str
    framework_version: str
    target: Path
    file_count: int
    required: Tuple[str, ...]
    optional: Tuple[str, ...]
    conditional: Tuple[str, ...]
    not_applicable: Tuple[str, ...]


def _is_safe_directory(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode) and not _is_reparse_point(path, info)


def _project_tree(root: Path) -> List[Tuple[PurePosixPath, str]]:
    try:
        root_info = root.lstat()
    except OSError as error:
        raise ProjectInitError("Folder template tidak dapat diperiksa.") from error
    if not stat.S_ISDIR(root_info.st_mode) or _is_reparse_point(root, root_info):
        raise ProjectInitError("Folder template harus berupa direktori fisik yang aman.")

    pending = [root]
    entries: List[Tuple[PurePosixPath, str]] = []
    while pending:
        directory = pending.pop()
        try:
            children = sorted(os.scandir(directory), key=lambda item: item.name.casefold())
        except OSError as error:
            raise ProjectInitError("Isi template tidak dapat diperiksa.") from error
        for child in children:
            path = Path(child.path)
            try:
                info = child.stat(follow_symlinks=False)
            except OSError as error:
                raise ProjectInitError("Entri template tidak dapat diperiksa.") from error
            if _is_reparse_point(path, info):
                raise ProjectInitError("Template berisi symlink atau reparse point.")
            relative = PurePosixPath(*path.relative_to(root).parts)
            if stat.S_ISDIR(info.st_mode):
                entries.append((relative, "directory"))
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                entries.append((relative, "file"))
            else:
                raise ProjectInitError("Template berisi tipe file yang tidak didukung.")
    return sorted(entries, key=lambda item: (len(item[0].parts), item[0].as_posix().casefold()))


def _read_framework_version(root: Path) -> str:
    try:
        version = (root / "VERSION").read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as error:
        raise ProjectInitError("Root VERSION tidak dapat dibaca.") from error
    if not SEMVER_RE.fullmatch(version):
        raise ProjectInitError("Root VERSION bukan satu versi SemVer yang valid.")
    return version


def build_initialization_plan(
    framework_root: Path,
    name: str,
    tier: str,
    privacy_mode: str = "local-only",
) -> InitializationPlan:
    root = Path(framework_root).resolve()
    if not isinstance(name, str) or not PROJECT_NAME_RE.fullmatch(name):
        raise ProjectInitError(
            "Nama proyek harus diawali huruf/angka dan hanya boleh berisi huruf, angka, '-' atau '_'."
        )
    if tier not in TIERS:
        raise ProjectInitError("Tier harus Lite, Standard, atau Full.")
    if privacy_mode not in ("local-only", "private-git", "public-git"):
        raise ProjectInitError("Mode privasi tidak dikenal.")

    template = root / "02-project-template"
    entries = _project_tree(template)
    if any(entry.as_posix() == ".web-plan.json" for entry, kind in entries if kind == "file"):
        raise ProjectInitError("Master template tidak boleh menyimpan metadata approval/proyek.")
    framework_version = _read_framework_version(root)
    target = root / "projects" / name
    projects = target.parent
    if projects.exists() or projects.is_symlink():
        if not _is_safe_directory(projects):
            raise ProjectInitError("Folder projects harus berupa direktori fisik yang aman.")
        if target.exists() or target.is_symlink():
            raise ProjectInitError("Tujuan proyek sudah ada; tidak ada file yang diubah.")
    requirements = TIER_MATRIX[tier]

    def files_for(requirement: str) -> Tuple[str, ...]:
        return tuple(
            DOCUMENT_FILES[number]
            for number in sorted(requirements)
            if requirements[number] == requirement
        )

    return InitializationPlan(
        name=name,
        tier=tier,
        privacy_mode=privacy_mode,
        framework_version=framework_version,
        target=target,
        file_count=sum(kind == "file" for _, kind in entries) + 1,
        required=files_for("Required"),
        optional=files_for("Optional"),
        conditional=files_for("Conditional"),
        not_applicable=files_for("N/A"),
    )


def format_initialization_plan(plan: InitializationPlan) -> str:
    return "\n".join(
        (
            "Web Plan Project Initialization Preview",
            f"Project: {plan.name}",
            f"Tier: {plan.tier}",
            f"Destination: {plan.target}",
            f"Framework version: {plan.framework_version}",
            f"Privacy mode: {plan.privacy_mode}",
            f"Files to create: {plan.file_count}",
            f"Required documents: {len(plan.required)}",
            f"Optional documents: {len(plan.optional)}",
            f"Conditional documents: {len(plan.conditional)}",
            f"Not applicable: {len(plan.not_applicable)}",
            "Approval: none (not created during initialization)",
            "Git, .gitignore, and Git index: unchanged",
        )
    )


def _progress_content(content: str, plan: InitializationPlan) -> str:
    lines = content.splitlines()
    updated: List[str] = []
    seen_numbers = set()
    requirements = TIER_MATRIX[plan.tier]
    for line in lines:
        line = line.replace("[Isi nama proyek]", plan.name)
        line = line.replace("[Lite / Standard / Full]", plan.tier)
        line = line.replace(
            "[Discovery / Produk / Desain / Teknis / Validasi / Handoff Selesai]",
            "Discovery",
        )
        line = line.replace("**Terakhir diperbarui:** `-`", f"**Terakhir diperbarui:** `{datetime.now(timezone.utc).date().isoformat()}`")
        match = PROGRESS_ROW_RE.fullmatch(line)
        if match:
            number = int(match.group(1))
            filename = match.group(2).strip("`")
            if number in DOCUMENT_FILES and filename == DOCUMENT_FILES[number]:
                requirement = requirements[number]
                if requirement == "Required":
                    required_label, status, note = "Ya", "BELUM DIISI", "-"
                elif requirement == "Optional":
                    required_label, status, note = "Opsional", "BELUM DIISI", "Diisi jika dibutuhkan"
                elif requirement == "Conditional":
                    required_label, status, note = "Kondisional", "BELUM DIISI", "Aktif hanya berdasarkan deklarasi terstruktur yang disetujui"
                else:
                    required_label, status, note = "Tidak", "DILEWATI (TIDAK RELEVAN)", "Di luar cakupan tier"
                line = f"| {number:02d} | `{filename}` | {required_label} | `{status}` | {note} |"
                seen_numbers.add(number)
        updated.append(line)
    if seen_numbers != set(DOCUMENT_FILES):
        raise ProjectInitError("Tracker progress tidak memuat seluruh 17 dokumen yang dikenal.")
    return "\n".join(updated) + "\n"


def _copy_file_exclusive(source: Path, destination: Path) -> str:
    destination.parent.mkdir(parents=True, exist_ok=True)
    created_identity: Optional[Tuple[int, int]] = None
    written = 0
    try:
        with source.open("rb") as source_stream, destination.open("xb") as target_stream:
            target_info = os.fstat(target_stream.fileno())
            created_identity = (target_info.st_dev, target_info.st_ino)
            digest = hashlib.sha256()
            while True:
                block = source_stream.read(1024 * 1024)
                if not block:
                    break
                written += target_stream.write(block)
                digest.update(block)
    except FileExistsError as error:
        raise ProjectInitError("File tujuan muncul saat inisialisasi; tidak ada file yang ditimpa.") from error
    except OSError as error:
        cleanup_succeeded = created_identity is None
        if created_identity is not None:
            try:
                current = destination.lstat()
                if (
                    (current.st_dev, current.st_ino) == created_identity
                    and current.st_size == written
                    and stat.S_ISREG(current.st_mode)
                    and not _is_reparse_point(destination, current)
                ):
                    destination.unlink()
                    cleanup_succeeded = True
            except FileNotFoundError:
                cleanup_succeeded = True
            except OSError:
                cleanup_succeeded = False
        detail = (
            "File template tidak dapat disalin."
            if cleanup_succeeded
            else "File template gagal disalin dan partial output dipertahankan karena tidak aman untuk dihapus."
        )
        raise ProjectInitError(detail) from error
    return digest.hexdigest()


def _tree_snapshot(root: Path) -> Dict[str, Tuple[str, Optional[str]]]:
    snapshot: Dict[str, Tuple[str, Optional[str]]] = {}
    for relative, kind in _project_tree(root):
        path = root.joinpath(*relative.parts)
        if kind == "directory":
            snapshot[relative.as_posix()] = ("directory", None)
            continue
        digest = hashlib.sha256()
        try:
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
        except OSError as error:
            raise ProjectInitError("Output proyek tidak dapat diverifikasi.") from error
        snapshot[relative.as_posix()] = ("file", digest.hexdigest())
    return snapshot


def _remove_partial_target(
    target: Path,
    root_identity: Tuple[int, int],
    expected_tree: Dict[str, Tuple[str, Optional[str]]],
) -> bool:
    try:
        info = target.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or _is_reparse_point(target, info)
            or (info.st_dev, info.st_ino) != root_identity
        ):
            return False
        if _tree_snapshot(target) != expected_tree:
            return False
        shutil.rmtree(target)
    except FileNotFoundError:
        return True
    except (OSError, ProjectInitError):
        return False
    return True


def initialize_project(
    framework_root: Path,
    name: str,
    tier: str,
    privacy_mode: str = "local-only",
    confirmed: bool = False,
) -> InitializationPlan:
    if not confirmed:
        raise ProjectInitError("Initialization requires explicit confirmation.")
    root = Path(framework_root).resolve()
    plan = build_initialization_plan(root, name, tier, privacy_mode)
    projects = root / "projects"
    if projects.exists() or projects.is_symlink():
        if not _is_safe_directory(projects):
            raise ProjectInitError("Folder projects harus berupa direktori fisik yang aman.")
    else:
        try:
            projects.mkdir()
        except OSError as error:
            raise ProjectInitError("Folder projects tidak dapat dibuat.") from error

    target = projects / name
    try:
        target.lstat()
    except FileNotFoundError:
        pass
    except OSError as error:
        raise ProjectInitError("Tujuan proyek tidak dapat diperiksa.") from error
    else:
        raise ProjectInitError("Tujuan proyek sudah ada; tidak ada file yang diubah.")

    template = root / "02-project-template"
    entries = _project_tree(template)
    try:
        with tempfile.TemporaryDirectory(prefix=".web-plan-init-", dir=str(projects)) as staging:
            stage = Path(staging) / "project"
            stage.mkdir()
            for relative, kind in entries:
                staged_path = stage.joinpath(*relative.parts)
                if kind == "directory":
                    staged_path.mkdir(parents=True, exist_ok=True)
                    continue
                _copy_file_exclusive(template.joinpath(*relative.parts), staged_path)

            progress_path = stage / "progress" / "PROGRESS.md"
            if not progress_path.is_file():
                raise ProjectInitError("Template progress/PROGRESS.md tidak ditemukan.")
            try:
                original_progress = progress_path.read_text(encoding="utf-8")
                progress = _progress_content(original_progress, plan)
                with progress_path.open("w", encoding="utf-8", newline="\n") as stream:
                    stream.write(progress)
            except (OSError, UnicodeError) as error:
                raise ProjectInitError("Tracker progress tidak dapat disiapkan.") from error

            metadata = {
                "schema_version": 2,
                "framework_version": plan.framework_version,
                "tier": plan.tier,
                "privacy": {"mode": plan.privacy_mode},
            }
            try:
                _validate_metadata_envelope(metadata)
                metadata_path = stage / ".web-plan.json"
                serialized = json.dumps(metadata, ensure_ascii=False, indent=2) + "\n"
                with metadata_path.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(serialized)
            except (IntegrityError, OSError, ValueError) as error:
                raise ProjectInitError("Metadata awal tidak dapat dibuat dengan aman.") from error
            try:
                target.mkdir()
            except FileExistsError as error:
                raise ProjectInitError("Tujuan proyek sudah ada; tidak ada file yang diubah.") from error
            except OSError as error:
                raise ProjectInitError("Folder proyek tidak dapat dibuat.") from error
            try:
                target_info = target.lstat()
            except OSError as error:
                raise ProjectInitError("Folder proyek baru tidak dapat diverifikasi.") from error
            if not stat.S_ISDIR(target_info.st_mode) or _is_reparse_point(target, target_info):
                raise ProjectInitError("Tujuan berubah menjadi direktori yang tidak aman.")
            target_identity = (target_info.st_dev, target_info.st_ino)
            expected_tree: Dict[str, Tuple[str, Optional[str]]] = {}
            try:
                for relative, kind in entries:
                    destination = target.joinpath(*relative.parts)
                    source = stage.joinpath(*relative.parts)
                    if kind == "directory":
                        destination.mkdir(parents=True, exist_ok=True)
                        expected_tree[relative.as_posix()] = ("directory", None)
                    else:
                        digest = _copy_file_exclusive(source, destination)
                        expected_tree[relative.as_posix()] = ("file", digest)
                metadata_digest = _copy_file_exclusive(
                    stage / ".web-plan.json", target / ".web-plan.json"
                )
                expected_tree[".web-plan.json"] = ("file", metadata_digest)
            except (OSError, ProjectInitError) as error:
                if not _remove_partial_target(target, target_identity, expected_tree):
                    raise ProjectInitError(
                        "Inisialisasi gagal; output parsial dipertahankan karena tidak aman untuk dihapus."
                    ) from error
                raise ProjectInitError("Inisialisasi gagal; output parsial dibersihkan.") from error
    except ProjectInitError:
        raise
    except OSError as error:
        raise ProjectInitError("Inisialisasi gagal; detail filesystem disembunyikan.") from error

    return plan


def confirm_and_initialize(
    framework_root: Path,
    name: str,
    tier: str,
    privacy_mode: str = "local-only",
    assume_yes: bool = False,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] = print,
) -> InitializationPlan:
    plan = build_initialization_plan(framework_root, name, tier, privacy_mode)
    output_fn(format_initialization_plan(plan))
    if not assume_yes:
        try:
            confirmation = input_fn(f"Ketik CREATE {plan.name} untuk melanjutkan: ").strip()
        except EOFError as error:
            raise ProjectInitError("Konfirmasi tidak tersedia; inisialisasi dibatalkan.") from error
        if confirmation != f"CREATE {plan.name}":
            raise ProjectInitError("Konfirmasi tidak cocok; inisialisasi dibatalkan.")
    return initialize_project(
        framework_root,
        name,
        tier,
        privacy_mode=privacy_mode,
        confirmed=True,
    )
