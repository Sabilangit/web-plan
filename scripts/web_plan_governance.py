"""Deterministic conditional-requirement and privacy evidence checks."""

from __future__ import annotations

import json
import re
import os
import stat
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Tuple


CONDITIONAL_SECTION = "Conditional Requirements"
CONDITIONAL_DOCUMENT = "11-api-specification.md"
CONDITIONAL_TRIGGER = "external_api_or_integration"
CONDITIONAL_HEADERS = (
    "Decision ID",
    "Document",
    "Trigger",
    "State",
    "Evidence",
    "Reason",
    "Approval Status",
    "Approved By",
)
CONDITIONAL_STATES = {"triggered", "not-triggered"}
APPROVAL_STATUSES = {
    "BELUM DIISI",
    "SEDANG DIBAHAS",
    "MENUNGGU PERSETUJUAN",
    "DISETUJUI",
    "DILEWATI (TIDAK RELEVAN)",
}
DECISION_ID_RE = re.compile(r"^DEC-[0-9]+$")
ACKNOWLEDGEABLE_FINDINGS = {
    "PRIV-LOCAL-TRACKED",
    "PRIV-GIT-UNAVAILABLE",
    "PRIV-MODE-UNKNOWN",
    "PRIV-REMOTE-UNKNOWN",
}


@dataclass(frozen=True)
class GovernanceFinding:
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None


@dataclass(frozen=True)
class ConditionalDeclaration:
    decision_id: str
    document: str
    trigger: str
    state: str
    evidence: str
    reason: str
    approval_status: str
    approved_by: str

    @property
    def owner_approved(self) -> bool:
        return self.approval_status == "DISETUJUI" and bool(self.approved_by.strip())


@dataclass(frozen=True)
class ConditionalResult:
    state: str
    api_required: Optional[bool]
    declaration: Optional[ConditionalDeclaration]
    findings: Tuple[GovernanceFinding, ...]


@dataclass(frozen=True)
class PrivacyEvidence:
    declared_mode: Optional[str]
    git_available: bool
    repository_found: bool
    tracked_files: Tuple[str, ...]
    remote_visibility: str
    findings: Tuple[GovernanceFinding, ...]


def _normalize_cell(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value.startswith("`") and value.endswith("`"):
        value = value[1:-1].strip()
    return value


def _split_table_row(line: str) -> List[str]:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        raise ValueError("baris tabel Markdown harus diawali dan diakhiri |")
    return [_normalize_cell(value) for value in stripped[1:-1].split("|")]


def _parse_conditional_markdown(
    project_root: Path,
) -> Tuple[str, Optional[ConditionalDeclaration], Optional[str]]:
    path = Path(project_root) / "15-decision-log.md"
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "missing", None, None
    except (OSError, UnicodeError):
        return "invalid", None, "Dokumen decision log tidak dapat dibaca sebagai UTF-8."

    headings = [
        index
        for index, line in enumerate(content.splitlines())
        if re.fullmatch(r"##\s+Conditional Requirements\s*", line.strip(), re.IGNORECASE)
    ]
    if not headings:
        return "missing", None, None
    if len(headings) != 1:
        return "invalid", None, "Section Conditional Requirements muncul lebih dari sekali."

    lines = content.splitlines()
    start = headings[0] + 1
    end = next(
        (index for index in range(start, len(lines)) if re.match(r"^#{1,2}\s", lines[index])),
        len(lines),
    )
    section = lines[start:end]
    table_start = next(
        (index for index, line in enumerate(section) if line.strip().startswith("|")),
        None,
    )
    if table_start is None:
        return "missing", None, None
    if table_start + 1 >= len(section):
        return "invalid", None, "Tabel conditional tidak memiliki baris pemisah."
    try:
        headers = _split_table_row(section[table_start])
        separators = _split_table_row(section[table_start + 1])
    except ValueError as error:
        return "invalid", None, str(error)
    if len(headers) != len(CONDITIONAL_HEADERS) or len(set(headers)) != len(headers):
        return "invalid", None, "Header tabel conditional tidak sesuai grammar."
    if set(headers) != set(CONDITIONAL_HEADERS):
        return "invalid", None, "Kolom tabel conditional tidak sesuai grammar."
    if len(separators) != len(headers) or any(
        not re.fullmatch(r":?-{3,}:?", cell) for cell in separators
    ):
        return "invalid", None, "Baris pemisah tabel conditional tidak valid."
    indexes = {name: index for index, name in enumerate(headers)}

    rows = []
    for line in section[table_start + 2 :]:
        if not line.strip():
            if rows:
                break
            continue
        if not line.strip().startswith("|"):
            if rows:
                break
            continue
        try:
            cells = _split_table_row(line)
        except ValueError as error:
            return "invalid", None, str(error)
        if len(cells) != len(headers):
            return "invalid", None, "Jumlah kolom baris conditional tidak sesuai header."
        if not any(cells):
            continue
        rows.append(cells)

    if not rows:
        return "missing", None, None
    if len(rows) != 1:
        return "invalid", None, "Harus ada tepat satu deklarasi API conditional."
    cells = rows[0]
    values = {name: cells[indexes[name]] for name in headers}
    declaration = ConditionalDeclaration(
        decision_id=values["Decision ID"],
        document=values["Document"],
        trigger=values["Trigger"],
        state=values["State"],
        evidence=values["Evidence"],
        reason=values["Reason"],
        approval_status=values["Approval Status"],
        approved_by=values["Approved By"],
    )
    if not DECISION_ID_RE.fullmatch(declaration.decision_id):
        return "invalid", declaration, "Decision ID conditional harus memakai pola DEC-NNN."
    if declaration.document != CONDITIONAL_DOCUMENT:
        return "invalid", declaration, "Dokumen conditional tidak dikenal."
    if declaration.trigger != CONDITIONAL_TRIGGER:
        return "invalid", declaration, "Trigger conditional tidak dikenal."
    if declaration.state not in CONDITIONAL_STATES:
        return "invalid", declaration, "State conditional harus triggered atau not-triggered."
    if not declaration.evidence.strip() or not declaration.reason.strip():
        return "invalid", declaration, "Evidence dan reason conditional wajib non-empty."
    if declaration.approval_status not in APPROVAL_STATUSES:
        return "invalid", declaration, "Status approval conditional tidak dikenal."
    if declaration.approval_status == "DISETUJUI" and not declaration.approved_by.strip():
        return "invalid", declaration, "Approved By wajib diisi setelah persetujuan manusia."
    if declaration.approval_status == "DILEWATI (TIDAK RELEVAN)":
        return "invalid", declaration, "Conditional decision tidak dapat dilewati."
    return ("approved" if declaration.owner_approved else "pending"), declaration, None


def _normalized_text(value: str) -> str:
    return " ".join(value.split())


def _is_reparse_path(path: Path, info: os.stat_result) -> bool:
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) & reparse_flag)


def _parse_legacy_declaration(metadata: Dict[str, Any]) -> Tuple[str, Optional[Dict[str, str]]]:
    extensions = metadata.get("extensions", {})
    if not isinstance(extensions, dict):
        return "invalid", None
    if "web_plan" not in extensions:
        return "missing", None
    web_plan = extensions["web_plan"]
    if not isinstance(web_plan, dict):
        return "invalid", None
    if "conditional_requirements" not in web_plan:
        return "missing", None
    declarations = web_plan["conditional_requirements"]
    if declarations == []:
        return "missing", None
    required_keys = {"document", "trigger", "evidence", "reason", "owner_approved"}
    if not isinstance(declarations, list) or len(declarations) != 1:
        return "invalid", None
    declaration = declarations[0]
    if not isinstance(declaration, dict) or set(declaration) != required_keys:
        return "invalid", None
    if (
        declaration.get("document") != CONDITIONAL_DOCUMENT
        or declaration.get("trigger") != CONDITIONAL_TRIGGER
        or not isinstance(declaration.get("evidence"), str)
        or not declaration["evidence"].strip()
        or not isinstance(declaration.get("reason"), str)
        or not declaration["reason"].strip()
        or declaration.get("owner_approved") is not True
    ):
        return "invalid", None
    return "valid", {
        "document": declaration["document"],
        "trigger": declaration["trigger"],
        "evidence": _normalized_text(declaration["evidence"]),
        "reason": _normalized_text(declaration["reason"]),
    }


def _legacy_matches_markdown(
    legacy: Dict[str, str], declaration: ConditionalDeclaration
) -> bool:
    return (
        declaration.owner_approved
        and declaration.state == "triggered"
        and legacy["document"] == declaration.document
        and legacy["trigger"] == declaration.trigger
        and legacy["evidence"] == _normalized_text(declaration.evidence)
        and legacy["reason"] == _normalized_text(declaration.reason)
    )


def evaluate_conditional_requirement(
    project_root: Path, metadata: Optional[Dict[str, Any]]
) -> ConditionalResult:
    markdown_state, declaration, markdown_error = _parse_conditional_markdown(project_root)
    legacy_state, legacy = (
        _parse_legacy_declaration(metadata) if metadata is not None else ("missing", None)
    )
    error_path = "15-decision-log.md"

    if markdown_state == "invalid" or legacy_state == "invalid":
        message = markdown_error or "Deklarasi conditional legacy tidak valid."
        return ConditionalResult(
            "INVALID",
            declaration.state == "triggered" if declaration else None,
            declaration,
            (GovernanceFinding("COND-DECLARATION-INVALID", "ERROR", message, error_path),),
        )
    if markdown_state == "missing":
        if legacy_state == "valid" and legacy is not None:
            return ConditionalResult(
                "LEGACY_ONLY",
                True,
                None,
                (
                    GovernanceFinding(
                        "COND-LEGACY-ONLY",
                        "WARNING",
                        "Deklarasi API hanya tersedia di metadata v1; salin ke Markdown dan minta persetujuan manusia.",
                        ".web-plan.json",
                    ),
                ),
            )
        return ConditionalResult(
            "MISSING",
            None,
            None,
            (
                GovernanceFinding(
                    "COND-DECLARATION-MISSING",
                    "WARNING",
                    "Deklarasi conditional API belum ditemukan; validator tidak menyimpulkan not-triggered.",
                    error_path,
                ),
            ),
        )
    if declaration is None:
        return ConditionalResult(
            "INVALID",
            None,
            None,
            (
                GovernanceFinding(
                    "COND-DECLARATION-INVALID",
                    "ERROR",
                    "Deklarasi Markdown tidak dapat diproses.",
                    error_path,
                ),
            ),
        )

    if legacy_state == "valid" and legacy is not None:
        if not _legacy_matches_markdown(legacy, declaration):
            return ConditionalResult(
                "CONFLICT",
                declaration.state == "triggered" or legacy["trigger"] == CONDITIONAL_TRIGGER,
                declaration,
                (
                    GovernanceFinding(
                        "COND-DECLARATION-CONFLICT",
                        "ERROR",
                        "Deklarasi conditional Markdown dan metadata v1 berbeda; tidak ada sumber yang dipilih otomatis.",
                        error_path,
                    ),
                ),
            )
    if markdown_state == "pending":
        return ConditionalResult(
            "PENDING",
            declaration.state == "triggered",
            declaration,
            (
                GovernanceFinding(
                    "COND-APPROVAL-PENDING",
                    "WARNING",
                    "Deklarasi conditional menunggu persetujuan manusia.",
                    error_path,
                ),
            ),
        )
    if declaration.state == "triggered":
        return ConditionalResult("TRIGGERED", True, declaration, ())
    return ConditionalResult("NOT_TRIGGERED", False, declaration, ())


def approve_conditional_declaration(
    project_root: Path,
    decision_id: str,
    expected_fingerprint: str,
    approved_by: Optional[str] = None,
) -> None:
    from web_plan_integrity import (
        FINGERPRINT_RE,
        IntegrityError,
        _json_without_duplicate_keys,
        _reject_secret_label,
        _validate_metadata_envelope,
        build_manifest,
    )

    root = Path(project_root).absolute()
    before_manifest = build_manifest(root)
    if not FINGERPRINT_RE.fullmatch(expected_fingerprint) or (
        before_manifest.fingerprint != expected_fingerprint
    ):
        raise IntegrityError("Fingerprint berubah atau tidak cocok; persetujuan dibatalkan.")
    metadata_path = root / ".web-plan.json"
    try:
        metadata = _validate_metadata_envelope(
            json.loads(
                metadata_path.read_text(encoding="utf-8"),
                object_pairs_hook=_json_without_duplicate_keys,
            )
        )
    except (OSError, UnicodeError, ValueError) as error:
        raise IntegrityError("Metadata v2 tidak dapat dibaca.") from error
    if not isinstance(metadata, dict) or metadata.get("schema_version") != 2:
        raise IntegrityError("Persetujuan conditional memerlukan metadata v2.")

    state, declaration, _ = _parse_conditional_markdown(root)
    if state != "pending" or declaration is None or declaration.decision_id != decision_id:
        raise IntegrityError("Deklarasi conditional tidak ditemukan atau bukan pending.")
    label = approved_by.strip() if approved_by else "Pengguna"
    if len(label) > 128:
        raise IntegrityError("Label pemberi persetujuan terlalu panjang.")
    _reject_secret_label(label)

    path = root / "15-decision-log.md"
    try:
        info = path.lstat()
        if _is_reparse_path(path, info) or not stat.S_ISREG(info.st_mode):
            raise IntegrityError("Decision log bukan file reguler yang aman.")
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except IntegrityError:
        raise
    except (OSError, UnicodeError) as read_error:
        raise IntegrityError("Decision log tidak dapat dibaca untuk approval.") from read_error

    lines = text.splitlines(keepends=True)
    heading_index = next(
        (
            index
            for index, line in enumerate(lines)
            if re.fullmatch(
                r"##\s+Conditional Requirements\s*(?:\r?\n)?",
                line,
                re.IGNORECASE,
            )
        ),
        None,
    )
    if heading_index is None:
        raise IntegrityError("Section Conditional Requirements tidak ditemukan.")
    end_index = next(
        (
            index
            for index in range(heading_index + 1, len(lines))
            if re.match(r"^#{1,2}\s", lines[index])
        ),
        len(lines),
    )
    table_header_index = next(
        (
            index
            for index in range(heading_index + 1, end_index)
            if lines[index].strip().startswith("|")
        ),
        None,
    )
    if table_header_index is None or table_header_index + 1 >= end_index:
        raise IntegrityError("Tabel conditional tidak valid.")
    try:
        headers = _split_table_row(lines[table_header_index])
    except ValueError as error:
        raise IntegrityError("Header tabel conditional tidak valid.") from error
    if set(headers) != set(CONDITIONAL_HEADERS):
        raise IntegrityError("Header tabel conditional tidak sesuai grammar.")
    indexes = {name: index for index, name in enumerate(headers)}
    matching_rows = []
    for index in range(table_header_index + 2, end_index):
        if not lines[index].strip().startswith("|"):
            continue
        try:
            cells = _split_table_row(lines[index])
        except ValueError as error:
            raise IntegrityError("Baris tabel conditional tidak valid.") from error
        if len(cells) == len(headers) and cells[indexes["Decision ID"]] == decision_id:
            matching_rows.append((index, cells))
    if len(matching_rows) != 1:
        raise IntegrityError("Decision ID conditional harus muncul tepat satu kali.")
    row_index, cells = matching_rows[0]
    cells[indexes["Approval Status"]] = "DISETUJUI"
    cells[indexes["Approved By"]] = label
    line_ending = "\r\n" if lines[row_index].endswith("\r\n") else (
        "\n" if lines[row_index].endswith("\n") else ""
    )
    updated_lines = list(lines)
    updated_lines[row_index] = "| " + " | ".join(cells) + " |" + line_ending
    serialized = "".join(updated_lines).encode("utf-8")

    web_plan_dir = root / ".web-plan"
    if web_plan_dir.exists():
        dir_info = web_plan_dir.lstat()
        if _is_reparse_path(web_plan_dir, dir_info) or not stat.S_ISDIR(
            dir_info.st_mode
        ):
            raise IntegrityError("Folder .web-plan bukan direktori fisik yang aman.")
    temp_dir = web_plan_dir / "tmp"
    temporary_path: Optional[Path] = None
    try:
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_info = temp_dir.lstat()
        if _is_reparse_path(temp_dir, temp_info) or not stat.S_ISDIR(temp_info.st_mode):
            raise IntegrityError("Folder temporary metadata tidak aman.")
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=".conditional-", suffix=".tmp", dir=str(temp_dir), delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(serialized)
            temporary.flush()
            os.fsync(temporary.fileno())
        os.chmod(temporary_path, stat.S_IMODE(info.st_mode))
        if build_manifest(root).fingerprint != expected_fingerprint:
            raise IntegrityError("Fingerprint berubah setelah preview; persetujuan dibatalkan.")
        latest = path.lstat()
        if (
            _is_reparse_path(path, latest)
            or latest.st_ino != info.st_ino
            or latest.st_size != info.st_size
            or latest.st_mtime_ns != info.st_mtime_ns
        ):
            raise IntegrityError("Decision log berubah setelah preview; persetujuan dibatalkan.")
        os.replace(str(temporary_path), str(path))
        temporary_path = None
    except IntegrityError:
        raise
    except OSError as write_error:
        raise IntegrityError("Persetujuan conditional tidak dapat ditulis secara atomik.") from write_error
    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup_error:
                raise IntegrityError("File sementara conditional tidak dapat dibersihkan.") from cleanup_error


def collect_privacy_evidence(
    project_root: Path, declared_mode: Optional[str]
) -> PrivacyEvidence:
    findings: List[GovernanceFinding] = []
    if declared_mode is None:
        findings.append(
            GovernanceFinding(
                "PRIV-MODE-UNKNOWN",
                "REVIEW",
                "Mode privasi belum dideklarasikan.",
            )
        )
    findings.append(
        GovernanceFinding(
            "PRIV-REMOTE-UNKNOWN",
            "REVIEW",
            "Remote visibility UNKNOWN; URL dan deklarasi mode tidak membuktikan akses publik/private.",
        )
    )
    git_executable = shutil.which("git")
    if not git_executable:
        findings.append(
            GovernanceFinding(
                "PRIV-GIT-UNAVAILABLE",
                "REVIEW",
                "Git tidak tersedia; tracked-file state tidak dapat diverifikasi.",
            )
        )
        return PrivacyEvidence(
            declared_mode, False, False, (), "UNKNOWN", tuple(findings)
        )
    try:
        root_result = subprocess.run(
            [
                git_executable,
                "-C",
                str(project_root),
                "rev-parse",
                "--show-toplevel",
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
    except (OSError, UnicodeError, subprocess.SubprocessError):
        findings.append(
            GovernanceFinding(
                "PRIV-GIT-UNAVAILABLE",
                "REVIEW",
                "Git repository state tidak dapat diperiksa; detail sistem disembunyikan.",
            )
        )
        return PrivacyEvidence(declared_mode, False, False, (), "UNKNOWN", tuple(findings))
    if root_result.returncode != 0:
        findings.append(
            GovernanceFinding(
                "PRIV-GIT-UNAVAILABLE",
                "REVIEW",
                "Folder proyek bukan repository Git yang dapat diperiksa.",
            )
        )
        return PrivacyEvidence(declared_mode, True, False, (), "UNKNOWN", tuple(findings))

    git_root = Path(root_result.stdout.strip()).resolve()
    project = Path(project_root).resolve()
    try:
        tracked_result = subprocess.run(
            [
                git_executable,
                "-C",
                str(project),
                "ls-files",
                "--full-name",
                "-z",
                "--",
                ".",
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
    except (OSError, UnicodeError, subprocess.SubprocessError):
        findings.append(
            GovernanceFinding(
                "PRIV-GIT-UNAVAILABLE",
                "REVIEW",
                "Daftar file tracked tidak dapat dibaca; detail sistem disembunyikan.",
            )
        )
        return PrivacyEvidence(declared_mode, True, True, (), "UNKNOWN", tuple(findings))
    if tracked_result.returncode != 0:
        findings.append(
            GovernanceFinding(
                "PRIV-GIT-UNAVAILABLE",
                "REVIEW",
                "Git gagal membaca tracked-file state; hasil privasi tidak lengkap.",
            )
        )
        return PrivacyEvidence(declared_mode, True, True, (), "UNKNOWN", tuple(findings))

    tracked = []
    for repo_relative in tracked_result.stdout.split("\0"):
        if not repo_relative:
            continue
        tracked_absolute = git_root.joinpath(*PurePosixPath(repo_relative).parts)
        try:
            project_relative = tracked_absolute.relative_to(project)
        except ValueError:
            continue
        tracked.append(project_relative.as_posix())
    tracked = sorted(set(tracked), key=lambda path: path.encode("utf-8"))
    if declared_mode == "local-only" and tracked:
        findings.append(
            GovernanceFinding(
                "PRIV-LOCAL-TRACKED",
                "REVIEW",
                f"Mode local-only memiliki {len(tracked)} file tracked saat ini; Git tidak membuktikan riwayat remote.",
            )
        )
    return PrivacyEvidence(
        declared_mode, True, True, tuple(tracked), "UNKNOWN", tuple(findings)
    )
