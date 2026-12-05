"""Read-only validation for Web Plan project folders."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional, Tuple

from web_plan_integrity import (
    IntegrityError,
    _json_without_duplicate_keys,
    _validate_v2_approval,
)


FRAMEWORK_ROOT = Path(__file__).resolve().parents[1]
METADATA_FILE = ".web-plan.json"
SUPPORTED_SCHEMA_VERSION = 1
SUPPORTED_SCHEMA_VERSIONS = (1, 2)
TIERS = ("Lite", "Standard", "Full")
PRIVACY_MODES = ("local-only", "private-git", "public-git")
DOCUMENT_STATUSES = (
    "BELUM DIISI",
    "SEDANG DIBAHAS",
    "MENUNGGU PERSETUJUAN",
    "DISETUJUI",
    "DILEWATI (TIDAK RELEVAN)",
)
SKIPPED_STATUS = "DILEWATI (TIDAK RELEVAN)"

DOCUMENT_FILES = {
    1: "01-project-brief.md",
    2: "02-product-requirements.md",
    3: "03-user-personas.md",
    4: "04-user-flow.md",
    5: "05-feature-specification.md",
    6: "06-visual-direction.md",
    7: "07-page-specification.md",
    8: "08-design-system.md",
    9: "09-technical-architecture.md",
    10: "10-database-schema.md",
    11: "11-api-specification.md",
    12: "12-security-specification.md",
    13: "13-project-roadmap.md",
    14: "14-acceptance-criteria.md",
    15: "15-decision-log.md",
    16: "16-change-log.md",
    17: "17-coding-handoff.md",
}

# Each tier maps document numbers to Required, Optional, Conditional, or N/A.
TIER_MATRIX = {
    "Lite": {
        **{number: "Required" for number in (1, 3, 6, 7, 8, 14, 15, 17)},
        **{number: "Optional" for number in (2, 4, 5, 9, 13, 16)},
        **{number: "N/A" for number in (10, 11, 12)},
    },
    "Standard": {
        **{number: "Required" for number in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17)},
        11: "Conditional",
    },
    "Full": {number: "Required" for number in range(1, 18)},
}

SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
    r"(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
FINGERPRINT_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
DOC_STATUS_RE = re.compile(r"^\s*-\s+\*\*Status:\*\*\s*`([^`]+)`\s*$", re.MULTILINE)
PROGRESS_ROW_RE = re.compile(
    r"^\|\s*(\d{2})\s*\|\s*`([^`]+)`\s*\|[^|]*\|\s*`([^`]+)`\s*\|",
    re.MULTILINE,
)

PLACEHOLDER_PATTERNS = (
    re.compile(
        r"\[(?:Isi(?: [^\]]*)?|Nama Persona|Nama Halaman|Nama Fitur|"
        r"Nama Proyek|Nama proyek|Nama website/app|Role|Mobile/Desktop|Goal|"
        r"Hambatan|Keputusan desain|Lite / Standard / Full)\]",
        re.IGNORECASE,
    ),
    re.compile(r"^\s*(?:Jawaban:\s*)?\.{3}\s*$", re.IGNORECASE),
    re.compile(r"\|\s*(?:\.{3}|\[Isi\]|\[Nama[^\]]*\])\s*\|", re.IGNORECASE),
    re.compile(r":\s*\.{3}\s*$"),
    re.compile(r":\*\*\s*\.{3}\s*$"),
)

SECRET_PATTERNS = (
    (
        "private-key",
        re.compile(
            r"-----BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"
            r"\s*[A-Za-z0-9+/=]{20,}(?:\s+[A-Za-z0-9+/=]{20,})*\s*"
            r"-----END (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----",
            re.DOTALL,
        ),
    ),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("provider-token", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("stripe-key", re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{16,}\b")),
    (
        "credential-assignment",
        re.compile(
            r"""(?im)\b(?:api[_-]?key|secret[_-]?key|aws[_-]?secret[_-]?access[_-]?key|"""
            r"""access[_-]?token|auth[_-]?token|password)\b"""
            r"""\s*[:=]\s*(?:"([^"\r\n]{16,})"|'([^'\r\n]{16,})'|([A-Za-z0-9_+/=-]{24,}))"""
        ),
    ),
)
SECRET_INDICATOR_PATTERNS = (
    (
        "private-key-header",
        re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
    ("aws-access-key-id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)
PLACEHOLDER_SECRET_RE = re.compile(
    r"(?i)^(?:your[_-]|example|sample|placeholder|replace[_-]?me|change[_-]?me|"
    r"<[^>]+>|\$\{[^}]+\}|process\.env\.)"
)
BINARY_SUFFIXES = {
    ".7z", ".avif", ".bmp", ".class", ".dll", ".doc", ".docx", ".exe",
    ".gif", ".ico", ".jpeg", ".jpg", ".mp3", ".mp4", ".pdf", ".png",
    ".ppt", ".pptx", ".sqlite", ".webp", ".woff", ".woff2", ".xls",
    ".xlsx", ".zip",
}
SKIP_DIRECTORIES = {".git", ".venv", "__pycache__", "node_modules"}
MAX_TEXT_FILE_BYTES = 2 * 1024 * 1024
CONFIG_ERROR_RULES = {
    "PROJECT-NOT-DIRECTORY",
    "META-INVALID",
    "META-JSON-INVALID",
    "META-SCHEMA-UNSUPPORTED",
    "META-FIELD-INVALID",
    "META-FIELD-UNKNOWN",
    "META-TIER-OVERRIDE",
    "VERSION-MISSING",
    "VERSION-INVALID",
}


@dataclass(frozen=True)
class Finding:
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None
    line: Optional[int] = None


@dataclass
class ValidationReport:
    project: str
    stage: str
    tier: Optional[str]
    privacy_mode: Optional[str]
    legacy: bool
    framework_version: Optional[str]
    findings: List[Finding]

    @property
    def exit_code(self) -> int:
        if any(f.rule_id in CONFIG_ERROR_RULES for f in self.findings):
            return 2
        if any(f.severity == "ERROR" for f in self.findings):
            return 1
        return 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project": self.project,
            "stage": self.stage,
            "tier": self.tier,
            "privacy_mode": self.privacy_mode,
            "legacy": self.legacy,
            "framework_version": self.framework_version,
            "exit_code": self.exit_code,
            "findings": [asdict(finding) for finding in self.findings],
        }


def _severity(stage: str, blocker: bool = True) -> str:
    return "ERROR" if stage == "handoff" and blocker else "WARNING"


def _add(
    findings: List[Finding],
    rule_id: str,
    severity: str,
    message: str,
    path: Optional[str] = None,
    line: Optional[int] = None,
) -> None:
    findings.append(Finding(rule_id, severity, message, path, line))


def _read_json_metadata(
    project_path: Path, findings: List[Finding]
) -> Tuple[Optional[Dict[str, Any]], bool]:
    metadata_path = project_path / METADATA_FILE
    if not metadata_path.exists():
        _add(
            findings,
            "META-LEGACY",
            "WARNING",
            "Metadata tidak ditemukan; proyek diperiksa sebagai legacy tanpa migrasi.",
            METADATA_FILE,
        )
        return None, True

    try:
        raw = metadata_path.read_text(encoding="utf-8")
        metadata = json.loads(raw, object_pairs_hook=_json_without_duplicate_keys)
    except json.JSONDecodeError as error:
        _add(
            findings,
            "META-JSON-INVALID",
            "ERROR",
            "Metadata bukan JSON yang valid "
            f"(baris {error.lineno}, kolom {error.colno}); tidak diperlakukan sebagai legacy.",
            METADATA_FILE,
            error.lineno,
        )
        return None, False
    except IntegrityError:
        _add(
            findings,
            "META-JSON-INVALID",
            "ERROR",
            "Metadata memiliki field JSON duplikat dan tidak dapat diproses.",
            METADATA_FILE,
        )
        return None, False
    except (OSError, UnicodeError):
        _add(
            findings,
            "META-INVALID",
            "ERROR",
            "Metadata tidak dapat dibaca; detail sistem disembunyikan.",
            METADATA_FILE,
        )
        return None, False

    errors_before = len(findings)
    if not isinstance(metadata, dict):
        _add(findings, "META-INVALID", "ERROR", "Root metadata harus berupa object JSON.", METADATA_FILE)
        return None, False

    allowed = {
        "schema_version",
        "framework_version",
        "tier",
        "privacy",
        "approval",
        "extensions",
    }
    unknown = sorted(set(metadata) - allowed)
    if unknown:
        _add(
            findings,
            "META-FIELD-UNKNOWN",
            "ERROR",
            "Field root tidak dikenal; field tambahan hanya diizinkan dalam `extensions`: "
            + ", ".join(unknown)
            + ".",
            METADATA_FILE,
        )

    schema_version = metadata.get("schema_version")
    if type(schema_version) is not int:
        _add(findings, "META-FIELD-INVALID", "ERROR", "`schema_version` harus integer.", METADATA_FILE)
    elif schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        _add(
            findings,
            "META-SCHEMA-UNSUPPORTED",
            "ERROR",
            "Schema version tidak didukung; versi yang didukung: "
            + ", ".join(str(version) for version in SUPPORTED_SCHEMA_VERSIONS)
            + ".",
            METADATA_FILE,
        )

    framework_version = metadata.get("framework_version")
    if not isinstance(framework_version, str) or not SEMVER_RE.fullmatch(framework_version):
        _add(
            findings,
            "META-FIELD-INVALID",
            "ERROR",
            "`framework_version` harus string SemVer.",
            METADATA_FILE,
        )

    tier = metadata.get("tier")
    if tier not in TIERS:
        _add(
            findings,
            "META-FIELD-INVALID",
            "ERROR",
            "`tier` harus salah satu dari Lite, Standard, atau Full.",
            METADATA_FILE,
        )

    privacy = metadata.get("privacy")
    if not isinstance(privacy, dict):
        _add(findings, "META-FIELD-INVALID", "ERROR", "`privacy` harus berupa object.", METADATA_FILE)
    else:
        unknown_privacy = sorted(set(privacy) - {"mode"})
        if unknown_privacy:
            _add(
                findings,
                "META-FIELD-UNKNOWN",
                "ERROR",
                "Field `privacy` tidak dikenal: " + ", ".join(unknown_privacy) + ".",
                METADATA_FILE,
            )
        if privacy.get("mode") not in PRIVACY_MODES:
            _add(
                findings,
                "META-FIELD-INVALID",
                "ERROR",
                "`privacy.mode` harus local-only, private-git, atau public-git.",
                METADATA_FILE,
            )

    approval = metadata.get("approval")
    if "approval" in metadata and not isinstance(approval, dict):
        _add(findings, "META-FIELD-INVALID", "ERROR", "`approval` harus object jika disediakan.", METADATA_FILE)
    elif isinstance(approval, dict):
        if schema_version == 2:
            try:
                _validate_v2_approval(approval)
            except IntegrityError as error:
                _add(findings, "META-FIELD-INVALID", "ERROR", str(error), METADATA_FILE)
        else:
            unknown_approval = sorted(set(approval) - {"fingerprint"})
            if unknown_approval:
                _add(
                    findings,
                    "META-FIELD-UNKNOWN",
                    "ERROR",
                    "Field `approval` tidak dikenal pada Phase 1: "
                    + ", ".join(unknown_approval)
                    + ".",
                    METADATA_FILE,
                )
            if "fingerprint" in approval and (
                not isinstance(approval["fingerprint"], str)
                or not FINGERPRINT_RE.fullmatch(approval["fingerprint"])
            ):
                _add(
                    findings,
                    "META-FIELD-INVALID",
                    "ERROR",
                    "`approval.fingerprint` harus berbentuk sha256:<64 lowercase hex>.",
                    METADATA_FILE,
                )

    extensions = metadata.get("extensions")
    if "extensions" in metadata and not isinstance(extensions, dict):
        _add(findings, "META-FIELD-INVALID", "ERROR", "`extensions` harus object jika disediakan.", METADATA_FILE)

    if len(findings) != errors_before:
        return None, False
    return metadata, False


def _read_framework_version(framework_root: Path, findings: List[Finding]) -> Optional[str]:
    version_path = framework_root / "VERSION"
    try:
        version = version_path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        _add(findings, "VERSION-MISSING", "ERROR", "File root VERSION tidak ditemukan.", "VERSION")
        return None
    except (OSError, UnicodeError):
        _add(
            findings,
            "VERSION-INVALID",
            "ERROR",
            "VERSION tidak dapat dibaca; detail sistem disembunyikan.",
            "VERSION",
        )
        return None
    if not SEMVER_RE.fullmatch(version):
        _add(findings, "VERSION-INVALID", "ERROR", "VERSION harus berisi satu versi SemVer.", "VERSION")
        return None
    return version


def _conditional_api_active(
    project_path: Path,
    metadata: Optional[Dict[str, Any]],
    findings: List[Finding],
    stage: str,
) -> bool:
    if metadata is not None and metadata.get("schema_version") == 2:
        from web_plan_governance import evaluate_conditional_requirement

        result = evaluate_conditional_requirement(project_path, metadata)
        for item in result.findings:
            severity = _severity(stage) if item.severity == "ERROR" else "WARNING"
            _add(findings, item.rule_id, severity, item.message, item.path)
        return result.api_required is True

    if metadata is None:
        _add(
            findings,
            "TIER-CONDITIONAL-UNVERIFIED",
            "WARNING",
            "Tidak ada metadata terstruktur untuk memverifikasi trigger API; prosa tidak digunakan untuk mengaktifkan kewajiban.",
            METADATA_FILE,
        )
        return False

    extensions = metadata.get("extensions", {})
    web_plan = extensions.get("web_plan", {}) if isinstance(extensions, dict) else {}
    if not isinstance(web_plan, dict):
        _add(
            findings,
            "TIER-CONDITIONAL-UNVERIFIED",
            "WARNING",
            "`extensions.web_plan` bukan object; trigger API tidak diaktifkan.",
            METADATA_FILE,
        )
        return False

    declarations = web_plan.get("conditional_requirements")
    if declarations is None:
        declarations = []
    if not isinstance(declarations, list):
        _add(
            findings,
            "TIER-CONDITIONAL-UNVERIFIED",
            "WARNING",
            "`extensions.web_plan.conditional_requirements` harus berupa array; trigger API tidak diaktifkan.",
            METADATA_FILE,
        )
        return False

    valid_api_declarations = []
    for index, declaration in enumerate(declarations):
        path = f"{METADATA_FILE}:extensions.web_plan.conditional_requirements[{index}]"
        required_keys = {
            "document",
            "trigger",
            "evidence",
            "reason",
            "owner_approved",
        }
        if not isinstance(declaration, dict):
            _add(findings, "TIER-CONDITIONAL-UNVERIFIED", "WARNING", "Deklarasi conditional harus object.", path)
            continue
        if set(declaration) != required_keys:
            _add(
                findings,
                "TIER-CONDITIONAL-UNVERIFIED",
                "WARNING",
                "Deklarasi conditional memiliki field hilang/tidak dikenal; tidak diaktifkan.",
                path,
            )
            continue
        if declaration.get("document") != DOCUMENT_FILES[11]:
            _add(findings, "TIER-CONDITIONAL-UNVERIFIED", "WARNING", "Dokumen conditional tidak dikenal.", path)
            continue
        if declaration.get("trigger") != "external_api_or_integration":
            _add(findings, "TIER-CONDITIONAL-UNVERIFIED", "WARNING", "Trigger conditional tidak dikenal.", path)
            continue
        if (
            not isinstance(declaration.get("evidence"), str)
            or not declaration["evidence"].strip()
            or not isinstance(declaration.get("reason"), str)
            or not declaration["reason"].strip()
            or declaration.get("owner_approved") is not True
        ):
            _add(
                findings,
                "TIER-CONDITIONAL-UNVERIFIED",
                "WARNING",
                "Deklarasi harus memuat evidence, reason, dan owner_approved=true; tidak diaktifkan.",
                path,
            )
            continue
        valid_api_declarations.append(declaration)

    if len(valid_api_declarations) > 1:
        _add(
            findings,
            "TIER-CONDITIONAL-UNVERIFIED",
            "WARNING",
            "Deklarasi trigger API duplikat; kewajiban tidak diaktifkan sampai duplikasi dibereskan.",
            METADATA_FILE,
        )
        return False
    if not valid_api_declarations:
        _add(
            findings,
            "TIER-CONDITIONAL-UNVERIFIED",
            "WARNING",
            "Tidak ada deklarasi trigger API terstruktur yang disetujui; validator tidak menyimpulkan trigger dari prosa.",
            METADATA_FILE,
        )
        return False
    return True


def _read_project_text(
    path: Path, findings: List[Finding], rule_id: str = "FILE-READ-ERROR"
) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        _add(
            findings,
            rule_id,
            "WARNING",
            "File tidak dapat dibaca sebagai UTF-8; detail sistem disembunyikan.",
            path.name,
        )
        return None


def _status_in_document(
    project_path: Path,
    document_number: int,
    findings: List[Finding],
    stage: str,
    is_required: bool,
) -> Optional[str]:
    relative_path = DOCUMENT_FILES[document_number]
    path = project_path / relative_path
    if not path.is_file():
        return None
    content = _read_project_text(path, findings)
    if content is None:
        return None
    match = DOC_STATUS_RE.search(content)
    if not match:
        _add(
            findings,
            "DOC-STATUS-MISSING",
            _severity(stage, is_required),
            "Header status dokumen tidak ditemukan.",
            relative_path,
        )
        return None
    return match.group(1)


def _validate_progress_tracker(
    project_path: Path,
    document_statuses: Dict[int, Optional[str]],
    requirements: Dict[int, str],
    findings: List[Finding],
    stage: str,
) -> None:
    relative_path = "progress/PROGRESS.md"
    path = project_path / relative_path
    if not path.is_file():
        _add(findings, "DOC-PROGRESS-MISSING", "WARNING", "Tracker progress tidak ditemukan.", relative_path)
        return
    content = _read_project_text(path, findings)
    if content is None:
        return
    rows = list(PROGRESS_ROW_RE.finditer(content))
    if not rows:
        _add(
            findings,
            "DOC-PROGRESS-TRACKER",
            "WARNING",
            "Tidak menemukan baris status dokumen yang dapat dibaca di tracker.",
            relative_path,
        )
        return

    seen = set()
    for row in rows:
        number = int(row.group(1))
        filename = row.group(2)
        tracker_status = row.group(3)
        row_line = content.count("\n", 0, row.start()) + 1
        if number not in DOCUMENT_FILES or DOCUMENT_FILES.get(number) != filename:
            _add(
                findings,
                "DOC-PROGRESS-TRACKER",
                "WARNING",
                "Nomor dan nama dokumen pada tracker tidak cocok dengan kontrak 01–17.",
                relative_path,
                row_line,
            )
            continue
        if number in seen:
            _add(
                findings,
                "DOC-PROGRESS-TRACKER",
                "WARNING",
                f"Dokumen {number:02d} muncul lebih dari sekali di tracker.",
                relative_path,
                row_line,
            )
        seen.add(number)
        severity = _severity(stage, requirements.get(number) in ("Required", "Conditional"))
        if tracker_status not in DOCUMENT_STATUSES:
            _add(
                findings,
                "DOC-STATUS-INVALID",
                severity,
                "Status tracker bukan salah satu dari lima status dokumen baku.",
                relative_path,
                row_line,
            )
        document_status = document_statuses.get(number)
        if document_status and tracker_status in DOCUMENT_STATUSES and document_status != tracker_status:
            _add(
                findings,
                "DOC-STATUS-MISMATCH",
                "WARNING",
                f"Status tracker berbeda dari header dokumen {number:02d}.",
                relative_path,
                row_line,
            )
    missing_rows = sorted(set(DOCUMENT_FILES) - seen)
    if missing_rows:
        _add(
            findings,
            "DOC-PROGRESS-TRACKER",
            "WARNING",
            "Tracker tidak memiliki baris untuk dokumen: "
            + ", ".join(f"{number:02d}" for number in missing_rows)
            + ".",
            relative_path,
        )


def _placeholder_line(line: str) -> bool:
    return any(pattern.search(line) for pattern in PLACEHOLDER_PATTERNS)


def _validate_placeholders(
    project_path: Path,
    required_documents: List[int],
    findings: List[Finding],
    stage: str,
) -> None:
    for number in required_documents:
        relative_path = DOCUMENT_FILES[number]
        path = project_path / relative_path
        if not path.is_file():
            continue
        content = _read_project_text(path, findings)
        if content is None:
            continue
        hits = 0
        for line_number, line in enumerate(content.splitlines(), start=1):
            if _placeholder_line(line):
                hits += 1
                _add(
                    findings,
                    "DOC-PLACEHOLDER",
                    _severity(stage),
                    "Kemungkinan placeholder template belum diisi; tinjau baris ini.",
                    relative_path,
                    line_number,
                )
                if hits >= 20:
                    _add(
                        findings,
                        "DOC-PLACEHOLDER",
                        "WARNING",
                        "Temuan placeholder dibatasi pada 20 baris per dokumen.",
                        relative_path,
                    )
                    break


def _walk_project_files(project_path: Path, findings: List[Finding]) -> List[Path]:
    files = []

    def on_error(error: OSError) -> None:
        _add(
            findings,
            "FILE-INVENTORY-ERROR",
            "WARNING",
            "Sebagian folder tidak dapat diinventarisasi; detail sistem disembunyikan.",
        )

    for directory, directory_names, filenames in os.walk(
        project_path, topdown=True, onerror=on_error, followlinks=False
    ):
        base = Path(directory)
        directory_names[:] = sorted(
            name
            for name in directory_names
            if name not in SKIP_DIRECTORIES and not (base / name).is_symlink()
        )
        for filename in sorted(filenames):
            path = base / filename
            if path.is_symlink():
                _add(
                    findings,
                    "FILE-SYMLINK-SKIPPED",
                    "WARNING",
                    "File symlink dilewati untuk membatasi pemeriksaan pada folder proyek.",
                    path.relative_to(project_path).as_posix(),
                )
                continue
            if path.is_file():
                files.append(path)
    return files


def _scan_secrets(project_path: Path, findings: List[Finding], stage: str) -> None:
    for path in _walk_project_files(project_path, findings):
        relative_path = path.relative_to(project_path).as_posix()
        if path.suffix.lower() in BINARY_SUFFIXES:
            continue
        try:
            size = path.stat().st_size
        except OSError:
            _add(
                findings,
                "SEC-SCAN-SKIPPED",
                "WARNING",
                "Ukuran file tidak dapat dibaca; detail sistem disembunyikan.",
            )
            continue
        if size > MAX_TEXT_FILE_BYTES:
            _add(
                findings,
                "SEC-SCAN-SKIPPED",
                "WARNING",
                f"File lebih besar dari batas scan {MAX_TEXT_FILE_BYTES} byte; tidak diperiksa.",
                relative_path,
            )
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                if b"\x00" in path.read_bytes()[:4096]:
                    continue
            except OSError:
                _add(
                    findings,
                    "SEC-SCAN-SKIPPED",
                    "WARNING",
                    "File tidak dapat dibaca; detail sistem disembunyikan.",
                )
                continue
            _add(
                findings,
                "SEC-SCAN-SKIPPED",
                "WARNING",
                "File bukan UTF-8 yang dikenali sebagai teks; secret scan tidak lengkap.",
                relative_path,
            )
            continue
        except OSError:
            _add(
                findings,
                "SEC-SCAN-SKIPPED",
                "WARNING",
                "File tidak dapat dibaca; detail sistem disembunyikan.",
            )
            continue

        reported_lines = set()
        for rule_name, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(content):
                candidate = match.group(0)
                if rule_name == "credential-assignment":
                    candidate = next((value for value in match.groups() if value), "")
                    if PLACEHOLDER_SECRET_RE.search(candidate):
                        continue
                line_number = content.count("\n", 0, match.start()) + 1
                if line_number in reported_lines:
                    continue
                reported_lines.add(line_number)
                safe_path = relative_path.replace(candidate, "[redacted]") if candidate else relative_path
                _add(
                    findings,
                    "SEC-SECRET-HIGH-CONFIDENCE",
                    _severity(stage),
                    f"Pola credential berkeyakinan tinggi terdeteksi ({rule_name}); nilai disembunyikan.",
                    safe_path,
                    line_number,
                )
        indicator_lines = set()
        for rule_name, pattern in SECRET_INDICATOR_PATTERNS:
            for match in pattern.finditer(content):
                line_number = content.count("\n", 0, match.start()) + 1
                if line_number in reported_lines or line_number in indicator_lines:
                    continue
                indicator_lines.add(line_number)
                candidate = match.group(0)
                safe_path = relative_path.replace(candidate, "[redacted]") if candidate else relative_path
                _add(
                    findings,
                    "SEC-SECRET-INDICATOR",
                    "WARNING",
                    f"Indikator credential ditemukan ({rule_name}); keberadaan indikator saja tidak membuktikan secret.",
                    safe_path,
                    line_number,
                )


def _check_git_privacy(
    project_path: Path,
    privacy_mode: Optional[str],
    findings: List[Finding],
) -> None:
    git_executable = shutil.which("git")
    if not git_executable:
        _add(
            findings,
            "PRIV-GIT-UNAVAILABLE",
            "WARNING",
            "Git tidak tersedia; tracked-file state tidak dapat diverifikasi.",
        )
        return

    try:
        root_result = subprocess.run(
            [git_executable, "-C", str(project_path), "rev-parse", "--show-toplevel"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        _add(
            findings,
            "PRIV-GIT-UNAVAILABLE",
            "WARNING",
            "Git tracked-file state tidak dapat diverifikasi; detail sistem disembunyikan.",
        )
        return
    if root_result.returncode != 0:
        _add(
            findings,
            "PRIV-GIT-UNAVAILABLE",
            "WARNING",
            "Folder proyek tidak berada dalam repository Git; tracked-file state tidak dapat diverifikasi.",
        )
        return

    git_root = Path(root_result.stdout.strip()).resolve()
    try:
        result = subprocess.run(
            [
                git_executable,
                "-C",
                str(project_path),
                "ls-files",
                "--full-name",
                "--",
                ".",
            ],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
    except (OSError, subprocess.SubprocessError):
        _add(
            findings,
            "PRIV-GIT-UNAVAILABLE",
            "WARNING",
            "Daftar file tracked tidak dapat dibaca; detail sistem disembunyikan.",
        )
        return
    if result.returncode != 0:
        _add(
            findings,
            "PRIV-GIT-UNAVAILABLE",
            "WARNING",
            "Git gagal membaca tracked-file state; hasil privasi tidak lengkap.",
        )
        return
    if privacy_mode != "local-only":
        return

    project_resolved = project_path.resolve()
    tracked = []
    for repo_relative in result.stdout.splitlines():
        tracked_absolute = git_root.joinpath(*PurePosixPath(repo_relative).parts)
        try:
            project_relative = tracked_absolute.relative_to(project_resolved)
        except ValueError:
            continue
        tracked.append(project_relative.as_posix())
    if tracked:
        _add(
            findings,
            "PRIV-LOCAL-TRACKED",
            "WARNING",
            f"Mode local-only memiliki {len(tracked)} file tracked. "
            "Validator tidak mengubah Git index atau ignore.",
        )


def validate_project(
    project_path: Path,
    framework_root: Path = FRAMEWORK_ROOT,
    stage: str = "handoff",
    tier_override: Optional[str] = None,
    privacy_mode_override: Optional[str] = None,
) -> ValidationReport:
    """Validate a project without changing any project or Git files."""
    project_path = Path(project_path).resolve()
    framework_root = Path(framework_root).resolve()
    findings: List[Finding] = []
    legacy = False
    metadata: Optional[Dict[str, Any]] = None
    tier: Optional[str] = None
    privacy_mode: Optional[str] = None

    if stage not in ("draft", "handoff"):
        raise ValueError("stage must be 'draft' or 'handoff'")
    if not project_path.is_dir():
        _add(
            findings,
            "PROJECT-NOT-DIRECTORY",
            "ERROR",
            "Path proyek tidak ditemukan atau bukan folder.",
            str(project_path),
        )
        return ValidationReport(str(project_path), stage, None, None, False, None, findings)

    framework_version = _read_framework_version(framework_root, findings)
    metadata, legacy = _read_json_metadata(project_path, findings)
    if metadata is not None:
        tier = metadata["tier"]
        privacy_mode = metadata["privacy"]["mode"]
        if tier_override and tier_override != tier:
            _add(
                findings,
                "META-TIER-OVERRIDE",
                "ERROR",
                "`--tier` berbeda dari tier metadata; hapus override atau perbaiki metadata.",
                METADATA_FILE,
            )
            tier = None
        if privacy_mode_override:
            privacy_mode = privacy_mode_override
    else:
        if not legacy:
            tier_override = None
            privacy_mode_override = None
        tier = tier_override
        privacy_mode = privacy_mode_override
        if legacy and tier is None:
            _add(
                findings,
                "META-LEGACY-TIER-UNKNOWN",
                "WARNING",
                "Proyek legacy dapat diperiksa read-only; berikan --tier untuk pemeriksaan kelengkapan dokumen.",
                METADATA_FILE,
            )
        if legacy and privacy_mode is None:
            _add(
                findings,
                "PRIV-MODE-UNKNOWN",
                "WARNING",
                "Mode privasi tidak diketahui pada proyek legacy; berikan --privacy-mode untuk pemeriksaan tracked-file.",
                METADATA_FILE,
            )

    if tier_override and tier_override not in TIERS:
        _add(findings, "META-FIELD-INVALID", "ERROR", "`--tier` harus Lite, Standard, atau Full.")
        tier = None
    if privacy_mode_override and privacy_mode_override not in PRIVACY_MODES:
        _add(
            findings,
            "META-FIELD-INVALID",
            "ERROR",
            "`--privacy-mode` harus local-only, private-git, atau public-git.",
        )
        privacy_mode = None

    requirements = TIER_MATRIX[tier].copy() if tier in TIER_MATRIX else {}
    conditional_active = False
    if tier == "Standard":
        conditional_active = _conditional_api_active(
            project_path, metadata, findings, stage
        )
        if conditional_active:
            requirements[11] = "Required"

    document_statuses: Dict[int, Optional[str]] = {}
    required_documents: List[int] = []
    for number, filename in DOCUMENT_FILES.items():
        requirement = requirements.get(number)
        path = project_path / filename
        exists = path.is_file()
        if requirement == "Required":
            required_documents.append(number)
            if not exists:
                _add(
                    findings,
                    "TIER-REQUIRED-MISSING",
                    _severity(stage),
                    f"Dokumen Required {number:02d} tidak ditemukan.",
                    filename,
                )
                document_statuses[number] = None
                continue
        elif requirement == "Conditional" and not conditional_active:
            if exists:
                document_statuses[number] = _status_in_document(
                    project_path, number, findings, stage, False
                )
            else:
                document_statuses[number] = None
            continue
        elif requirement in ("Optional", "N/A") and not exists:
            document_statuses[number] = None
            continue
        elif requirement is None and tier is None:
            if exists:
                document_statuses[number] = _status_in_document(
                    project_path, number, findings, stage, False
                )
            else:
                document_statuses[number] = None
            continue
        elif requirement == "N/A" and not exists:
            document_statuses[number] = None
            continue

        if exists:
            status = _status_in_document(
                project_path,
                number,
                findings,
                stage,
                requirement == "Required",
            )
            document_statuses[number] = status
            if status is None:
                continue
            is_required = requirement == "Required"
            severity = _severity(stage, is_required)
            if status not in DOCUMENT_STATUSES:
                _add(
                    findings,
                    "DOC-STATUS-INVALID",
                    severity,
                    "Status dokumen bukan salah satu dari lima status baku.",
                    filename,
                )
            elif is_required and status == SKIPPED_STATUS:
                _add(
                    findings,
                    "DOC-REQUIRED-SKIPPED",
                    _severity(stage),
                    "Dokumen Required tidak boleh berstatus DILEWATI (TIDAK RELEVAN).",
                    filename,
                )
            elif requirement == "N/A" and status != SKIPPED_STATUS:
                _add(
                    findings,
                    "TIER-NA-STATUS",
                    "WARNING",
                    "Dokumen N/A yang tersedia sebaiknya berstatus DILEWATI (TIDAK RELEVAN).",
                    filename,
                )

    if tier is not None:
        _validate_progress_tracker(project_path, document_statuses, requirements, findings, stage)
        _validate_placeholders(project_path, required_documents, findings, stage)
    else:
        _add(
            findings,
            "TIER-UNKNOWN",
            "WARNING",
            "Pemeriksaan kelengkapan tier dilewati karena tier tidak dapat ditentukan.",
        )

    _scan_secrets(project_path, findings, stage)
    _check_git_privacy(project_path, privacy_mode, findings)

    return ValidationReport(
        project=str(project_path),
        stage=stage,
        tier=tier,
        privacy_mode=privacy_mode,
        legacy=legacy,
        framework_version=framework_version,
        findings=findings,
    )


def format_text(report: ValidationReport) -> str:
    lines = [
        "Web Plan Validator",
        f"Project: {report.project}",
        f"Stage: {report.stage}",
        f"Tier: {report.tier or 'unknown'}",
        f"Privacy mode: {report.privacy_mode or 'unknown'}",
        f"Legacy: {'yes' if report.legacy else 'no'}",
        f"Framework VERSION: {report.framework_version or 'unavailable'}",
        f"Exit code: {report.exit_code}",
        f"Findings: {len(report.findings)}",
    ]
    for finding in report.findings:
        location = finding.path or ""
        if finding.line is not None:
            location += f":{finding.line}"
        suffix = f" [{location}]" if location else ""
        lines.append(f"[{finding.severity}] {finding.rule_id}{suffix}: {finding.message}")
    return "\n".join(lines)


def format_json(report: ValidationReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
