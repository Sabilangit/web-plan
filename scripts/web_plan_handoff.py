"""Safe, local handoff folder creation and package verification."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Tuple

from web_plan_integrity import (
    FINGERPRINT_RE,
    IntegrityError,
    RFC3339_UTC_RE,
    SEMVER_RE,
    _is_reparse_point,
    _json_without_duplicate_keys,
    _validate_metadata_envelope,
    build_manifest,
    safe_display_path,
)
from web_plan_readiness import ReadinessReport, evaluate_readiness, format_readiness_text
from web_plan_validator import (
    DOCUMENT_FILES,
    DOC_STATUS_RE,
    TIER_MATRIX,
    validate_project,
)
from web_plan_project import (
    ProjectInitError,
    _copy_file_exclusive,
    _remove_partial_target,
)


MANIFEST_NAME = "handoff-manifest.json"
README_NAME = "HANDOFF-README.md"
HUMAN_HANDOFF_NAME = "17-coding-handoff.md"
HANDOFF_SCHEMA_VERSION = 1
MANIFEST_FILE_RE = re.compile(r"^[^\\/]+(?:/[^\\/]+)*$")


class HandoffError(Exception):
    """A safe, user-actionable handoff error."""


@dataclass(frozen=True)
class HandoffPlan:
    project: str
    source: Path
    destination: Path
    tier: Optional[str]
    privacy_mode: Optional[str]
    fingerprint: Optional[str]
    readiness: ReadinessReport
    included: Tuple[str, ...]
    excluded: Tuple[str, ...]

    def to_dict(self) -> Dict[str, object]:
        findings = []
        for item in self.readiness.findings:
            finding = asdict(item)
            if finding.get("path"):
                finding["path"] = safe_display_path(finding["path"])
            findings.append(finding)
        return {
            "project": self.project,
            "destination": safe_display_path(str(self.destination)),
            "tier": self.tier,
            "privacy_mode": self.privacy_mode,
            "fingerprint": self.fingerprint,
            "readiness": self.readiness.state,
            "approval_state": self.readiness.approval_state,
            "included": [safe_display_path(item) for item in self.included],
            "excluded": [safe_display_path(item) for item in self.excluded],
            "findings": findings,
        }


@dataclass(frozen=True)
class HandoffVerification:
    verified: bool
    source_verified: Optional[bool]
    project: str
    framework_version: str
    tier: str
    source_fingerprint: str
    file_count: int

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def _check_physical_directory(path: Path, label: str) -> Path:
    absolute = Path(os.path.abspath(path))
    for candidate in (absolute, *absolute.parents):
        try:
            info = candidate.lstat()
        except OSError as error:
            raise HandoffError(f"{label} parent directory cannot be verified.") from error
        if not stat.S_ISDIR(info.st_mode) or _is_reparse_point(candidate, info):
            raise HandoffError(f"{label} path must not contain symlink or reparse directories.")
    return absolute.resolve(strict=True)


def _safe_regular_file(path: Path) -> None:
    try:
        info = path.lstat()
    except OSError as error:
        raise HandoffError("A handoff source file cannot be verified.") from error
    if not stat.S_ISREG(info.st_mode) or _is_reparse_point(path, info):
        raise HandoffError("Handoff sources must be regular files, not symlinks or special files.")


def _file_sha256(path: Path) -> str:
    _safe_regular_file(path)
    digest = hashlib.sha256()
    try:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
    except OSError as error:
        raise HandoffError("A handoff file cannot be read safely.") from error
    return digest.hexdigest()


def _document_status(path: Path) -> Optional[str]:
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    match = DOC_STATUS_RE.search(content)
    return match.group(1) if match else None


def _project_metadata(project_root: Path) -> Dict[str, object]:
    metadata_path = project_root / ".web-plan.json"
    try:
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
        return _validate_metadata_envelope(metadata)
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError) as error:
        raise HandoffError("Project metadata cannot be verified for handoff.") from error


def _candidate_paths(project_root: Path, tier: Optional[str]) -> Tuple[List[str], List[str]]:
    if tier not in TIER_MATRIX:
        return [], ["Project tier is unknown; no documents can be selected safely."]
    requirements = dict(TIER_MATRIX[tier])
    metadata = _project_metadata(project_root)
    if tier == "Standard":
        from web_plan_governance import evaluate_conditional_requirement

        conditional = evaluate_conditional_requirement(project_root, metadata)
        if conditional.api_required is True:
            requirements[11] = "Required"

    included: List[str] = []
    excluded: List[str] = []
    for number, filename in DOCUMENT_FILES.items():
        path = project_root / filename
        requirement = requirements.get(number)
        status = _document_status(path) if path.is_file() else None
        if requirement == "Required":
            if status == "DISETUJUI":
                included.append(filename)
            else:
                excluded.append(filename)
        elif requirement == "Optional":
            if status == "DISETUJUI":
                included.append(filename)
            else:
                excluded.append(filename)
        elif requirement == "Conditional":
            if status == "DISETUJUI":
                included.append(filename)
            else:
                excluded.append(filename)
        else:
            excluded.append(filename)

    progress = project_root / "progress" / "PROGRESS.md"
    if progress.is_file():
        included.append("progress/PROGRESS.md")
    else:
        excluded.append("progress/PROGRESS.md")

    try:
        source_manifest = build_manifest(project_root)
    except IntegrityError as error:
        raise HandoffError("Project inventory cannot be verified for handoff.") from error
    included.extend(
        entry.path
        for entry in source_manifest.files
        if entry.path.startswith("assets/")
    )

    traceability = project_root / ".web-plan" / "traceability.json"
    if traceability.is_file():
        included.append(".web-plan/traceability.json")

    included_set = set(included)
    excluded.extend(
        entry.path
        for entry in source_manifest.files
        if entry.path not in included_set and entry.path not in excluded
    )
    excluded.append(".web-plan.json (approval metadata is not copied)")
    excluded.append("references/ (excluded unless explicitly prepared for handoff)")
    return sorted(set(included)), sorted(set(excluded))


def build_handoff_plan(project_root: Path, destination: Path) -> HandoffPlan:
    raw_source = Path(project_root).absolute()
    _check_physical_directory(raw_source.parent, "Source project")
    try:
        source_info = raw_source.lstat()
    except OSError as error:
        raise HandoffError("Source project directory cannot be verified.") from error
    if not stat.S_ISDIR(source_info.st_mode) or _is_reparse_point(raw_source, source_info):
        raise HandoffError("Source project must be a physical directory.")
    source = raw_source.resolve(strict=True)

    raw_destination = Path(destination).expanduser()
    if not raw_destination.name or raw_destination.name in (".", ".."):
        raise HandoffError("Handoff destination must have a directory name.")
    parent = _check_physical_directory(raw_destination.parent, "Handoff destination")
    target = parent / raw_destination.name
    if target.exists() or target.is_symlink():
        raise HandoffError("Handoff destination already exists; it will not be overwritten.")
    try:
        target.relative_to(source)
    except ValueError:
        pass
    else:
        raise HandoffError("Handoff destination must be outside the source project.")

    readiness = evaluate_readiness(source)
    if readiness.state == "READY":
        included, excluded = _candidate_paths(source, readiness.tier)
    else:
        included = []
        excluded = ["No files selected because preflight is not READY."]
    return HandoffPlan(
        project=safe_display_path(source.name),
        source=source,
        destination=target,
        tier=readiness.tier,
        privacy_mode=readiness.privacy.get("declared_mode"),
        fingerprint=readiness.fingerprint,
        readiness=readiness,
        included=tuple(included),
        excluded=tuple(excluded),
    )


def format_handoff_plan_text(plan: HandoffPlan) -> str:
    lines = [
        "Web Plan Handoff Preview",
        f"Project: {plan.project}",
        f"Destination: {safe_display_path(str(plan.destination))}",
        f"Tier: {plan.tier or 'unknown'}",
        f"Readiness: {plan.readiness.state}",
        f"Approval: {plan.readiness.approval_state}",
        f"Privacy mode: {plan.privacy_mode or 'unknown'}",
        f"Source fingerprint: {plan.fingerprint or 'unavailable'}",
        f"Files to include: {len(plan.included)}",
    ]
    lines.extend(f"  INCLUDE {safe_display_path(path)}" for path in plan.included)
    lines.append(f"Files/policies excluded: {len(plan.excluded)}")
    lines.extend(f"  EXCLUDE {safe_display_path(path)}" for path in plan.excluded)
    lines.append("Preflight findings:")
    lines.extend(format_readiness_text(plan.readiness).splitlines()[1:])
    return "\n".join(lines)


def handoff_confirmation_phrase(destination_name: str) -> str:
    return f"CREATE HANDOFF {safe_display_path(destination_name)}"


def _write_text(path: Path, content: str) -> None:
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(content)
    except OSError as error:
        raise HandoffError("Handoff package files cannot be written safely.") from error


def _copy_file(source: Path, destination: Path) -> str:
    _safe_regular_file(source)
    try:
        return _copy_file_exclusive(source, destination)
    except (OSError, ProjectInitError) as error:
        raise HandoffError("A handoff source file could not be copied safely.") from error


def _package_files(root: Path) -> Dict[str, Tuple[str, Optional[str]]]:
    result: Dict[str, Tuple[str, Optional[str]]] = {}
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            children = sorted(os.scandir(directory), key=lambda entry: entry.name.casefold())
        except OSError as error:
            raise HandoffError("Handoff package contents cannot be inspected.") from error
        for child in children:
            path = Path(child.path)
            try:
                info = child.stat(follow_symlinks=False)
            except OSError as error:
                raise HandoffError("Handoff package entry cannot be inspected.") from error
            if _is_reparse_point(path, info):
                raise HandoffError("Handoff package contains a symlink or reparse point.")
            relative = path.relative_to(root).as_posix()
            if stat.S_ISDIR(info.st_mode):
                result[relative] = ("directory", None)
                pending.append(path)
            elif stat.S_ISREG(info.st_mode):
                result[relative] = ("file", _file_sha256(path))
            else:
                raise HandoffError("Handoff package contains an unsupported file type.")
    return result


def verify_handoff_package(
    package_path: Path, source_project: Optional[Path] = None
) -> HandoffVerification:
    root = Path(package_path).absolute()
    _check_physical_directory(root.parent, "Handoff package")
    try:
        info = root.lstat()
    except OSError as error:
        raise HandoffError("Handoff package directory cannot be verified.") from error
    if not stat.S_ISDIR(info.st_mode) or _is_reparse_point(root, info):
        raise HandoffError("Handoff package must be a physical directory.")

    manifest_path = root / MANIFEST_NAME
    _safe_regular_file(manifest_path)
    try:
        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError) as error:
        raise HandoffError("Handoff manifest is missing or invalid.") from error
    required_keys = {
        "schema_version",
        "project",
        "framework_version",
        "tier",
        "created_at",
        "source_fingerprint",
        "readiness",
        "readiness_evidence",
        "approval_state",
        "privacy_mode",
        "compatibility_evidence",
        "files",
    }
    if (
        not isinstance(manifest, dict)
        or set(manifest) != required_keys
        or manifest.get("schema_version") != HANDOFF_SCHEMA_VERSION
        or not isinstance(manifest.get("tier"), str)
        or manifest["tier"] not in TIER_MATRIX
        or not isinstance(manifest.get("project"), str)
        or not isinstance(manifest.get("framework_version"), str)
        or not SEMVER_RE.fullmatch(manifest["framework_version"])
        or not isinstance(manifest.get("created_at"), str)
        or not RFC3339_UTC_RE.fullmatch(manifest["created_at"])
        or not isinstance(manifest.get("source_fingerprint"), str)
        or not FINGERPRINT_RE.fullmatch(manifest["source_fingerprint"])
        or manifest.get("readiness") != "READY"
        or manifest.get("approval_state") != "CURRENT"
        or not isinstance(manifest.get("readiness_evidence"), dict)
        or manifest.get("privacy_mode") not in ("local-only", "private-git", "public-git")
        or not isinstance(manifest.get("files"), list)
    ):
        raise HandoffError("Handoff manifest does not satisfy its schema.")

    expected: Dict[str, str] = {}
    for entry in manifest["files"]:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"path", "sha256"}
            or not isinstance(entry["path"], str)
            or not MANIFEST_FILE_RE.fullmatch(entry["path"])
            or any(part in ("", ".", "..") for part in entry["path"].split("/"))
            or entry["path"] in {MANIFEST_NAME, ".web-plan.json"}
            or not isinstance(entry["sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])
            or entry["path"] in expected
        ):
            raise HandoffError("Handoff manifest contains an invalid file entry.")
        expected[entry["path"]] = entry["sha256"]
    if HUMAN_HANDOFF_NAME not in expected or README_NAME not in expected:
        raise HandoffError("Handoff package is missing its master handoff or README.")

    actual = _package_files(root)
    actual_files = {
        path: value[1]
        for path, value in actual.items()
        if value[0] == "file" and path != MANIFEST_NAME
    }
    if actual_files != expected:
        raise HandoffError("Handoff package file inventory or SHA-256 values do not match.")
    expected_directories = set()
    for path in expected:
        parent = PurePosixPath(path).parent
        while str(parent) != ".":
            expected_directories.add(parent.as_posix())
            parent = parent.parent
    if any(
        kind == "directory" and path not in expected_directories
        for path, (kind, _) in actual.items()
    ):
        raise HandoffError("Handoff package contains an unlisted directory.")

    evidence = manifest["compatibility_evidence"]
    if (
        not isinstance(evidence, dict)
        or evidence.get("repository_level") != "CLI/fixture-compatible"
        or evidence.get("agent_run_tested") != []
    ):
        raise HandoffError("Handoff compatibility evidence is invalid or overclaims agent testing.")
    readiness_evidence = manifest["readiness_evidence"]
    readiness_findings = readiness_evidence.get("findings")
    if (
        set(readiness_evidence)
        != {"state", "approval_state", "fingerprint", "findings"}
        or readiness_evidence.get("state") != "READY"
        or readiness_evidence.get("approval_state") != "CURRENT"
        or readiness_evidence.get("fingerprint") != manifest["source_fingerprint"]
        or not isinstance(readiness_findings, list)
    ):
        raise HandoffError("Handoff readiness evidence is invalid.")
    for finding in readiness_findings:
        if (
            not isinstance(finding, dict)
            or set(finding) != {"rule_id", "severity", "path"}
            or not isinstance(finding["rule_id"], str)
            or not isinstance(finding["severity"], str)
            or finding["severity"] not in ("INFO", "ACKNOWLEDGED")
            or (finding["path"] is not None and not isinstance(finding["path"], str))
        ):
            raise HandoffError("Handoff readiness evidence contains an invalid finding.")
    source_verified: Optional[bool] = None
    if source_project is not None:
        try:
            source_root = Path(source_project)
            source_report = evaluate_readiness(source_root)
            source_metadata = _project_metadata(source_root)
            source_verified = (
                build_manifest(Path(source_project)).fingerprint
                == manifest["source_fingerprint"]
                and source_report.state == "READY"
                and source_report.approval_state == "CURRENT"
                and source_report.tier == manifest["tier"]
                and source_report.privacy.get("declared_mode") == manifest["privacy_mode"]
                and source_metadata["framework_version"] == manifest["framework_version"]
            )
        except (IntegrityError, OSError, RuntimeError) as error:
            raise HandoffError("Source project fingerprint cannot be verified.") from error
        if not source_verified:
            raise HandoffError("Source project no longer matches the recorded handoff fingerprint.")
    return HandoffVerification(
        verified=True,
        source_verified=source_verified,
        project=safe_display_path(str(manifest["project"])),
        framework_version=manifest["framework_version"],
        tier=manifest["tier"],
        source_fingerprint=manifest["source_fingerprint"],
        file_count=len(expected),
    )


def create_handoff(plan: HandoffPlan, confirmed: bool = False) -> HandoffVerification:
    if not confirmed:
        raise HandoffError("Handoff creation requires explicit confirmation.")
    if plan.readiness.state != "READY":
        raise HandoffError("Handoff requires READY preflight; the source project was not copied.")
    if not plan.fingerprint or plan.readiness.approval_state != "CURRENT":
        raise HandoffError("Handoff requires a current, verifiable project approval.")

    source_manifest = build_manifest(plan.source)
    if source_manifest.fingerprint != plan.fingerprint:
        raise HandoffError("Project changed after preflight; handoff was cancelled.")
    current_plan = build_handoff_plan(plan.source, plan.destination)
    if (
        current_plan.readiness.state != "READY"
        or current_plan.fingerprint != plan.fingerprint
        or current_plan.included != plan.included
    ):
        raise HandoffError("Preflight changed; review the new preview before creating a handoff.")

    with tempfile.TemporaryDirectory(
        prefix=".web-plan-handoff-", dir=str(plan.destination.parent)
    ) as temporary:
        stage = Path(temporary) / "package"
        stage.mkdir()
        hashes: Dict[str, str] = {}
        for relative in plan.included:
            source = plan.source.joinpath(*PurePosixPath(relative).parts)
            hashes[relative] = _copy_file(source, stage.joinpath(*PurePosixPath(relative).parts))

        framework_version = _project_metadata(plan.source)["framework_version"]
        readme_lines = [
            "# Web Plan Coding Handoff",
            "",
            f"- Project: `{plan.project}`",
            f"- Tier: `{plan.tier}`",
            f"- Framework version: `{framework_version}`",
            "- Readiness: `READY`",
            "- Approval: `CURRENT` for the recorded source fingerprint.",
            "- Secret scanning found no configured high-confidence blocker; this does not prove that all secrets are absent.",
            "- External AI agent behavior was not tested as part of this package.",
            "",
            "## Included files",
        ]
        readme_lines.extend(f"- `{path}`" for path in plan.included)
        readme_lines.extend(
            (
                "",
                "The source project's `.web-plan.json`, Git data, caches, reports, backups, and `references/` are not copied. Prepared files under `assets/` are included.",
                "See `handoff-manifest.json` to verify package file hashes. Use `verify-handoff --source <project>` to also compare the current source fingerprint.",
                "",
            )
        )
        _write_text(stage / README_NAME, "\n".join(readme_lines))
        hashes[README_NAME] = _file_sha256(stage / README_NAME)

        manifest_data = {
            "schema_version": HANDOFF_SCHEMA_VERSION,
            "project": plan.project,
            "framework_version": framework_version,
            "tier": plan.tier,
            "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "source_fingerprint": plan.fingerprint,
            "readiness": "READY",
            "readiness_evidence": {
                "state": plan.readiness.state,
                "approval_state": plan.readiness.approval_state,
                "fingerprint": plan.readiness.fingerprint,
                "findings": [
                    {
                        "rule_id": finding.rule_id,
                        "severity": finding.severity,
                        "path": (
                            safe_display_path(finding.path)
                            if finding.path is not None
                            else None
                        ),
                    }
                    for finding in plan.readiness.findings
                ],
            },
            "approval_state": "CURRENT",
            "privacy_mode": plan.privacy_mode,
            "compatibility_evidence": {
                "repository_level": "CLI/fixture-compatible",
                "agent_run_tested": [],
                "scope_note": "Repository CLI and instruction fixtures do not prove external AI agent behavior.",
            },
            "files": [
                {"path": path, "sha256": digest}
                for path, digest in sorted(hashes.items())
            ],
        }
        _write_text(
            stage / MANIFEST_NAME,
            json.dumps(manifest_data, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        )
        verify_handoff_package(stage, plan.source)

        try:
            plan.destination.mkdir()
        except FileExistsError as error:
            raise HandoffError("Handoff destination already exists; it will not be overwritten.") from error
        except OSError as error:
            raise HandoffError("Handoff destination cannot be created.") from error
        destination_info = plan.destination.lstat()
        if not stat.S_ISDIR(destination_info.st_mode) or _is_reparse_point(
            plan.destination, destination_info
        ):
            raise HandoffError("Handoff destination changed to an unsafe directory.")
        destination_identity = (destination_info.st_dev, destination_info.st_ino)
        expected_tree: Dict[str, Tuple[str, Optional[str]]] = {}
        try:
            stage_tree = _package_files(stage)
            for relative, (kind, _) in sorted(
                stage_tree.items(), key=lambda item: (len(PurePosixPath(item[0]).parts), item[0])
            ):
                source = stage.joinpath(*PurePosixPath(relative).parts)
                destination = plan.destination.joinpath(*PurePosixPath(relative).parts)
                if kind == "directory":
                    destination.mkdir(parents=True, exist_ok=True)
                    expected_tree[relative] = ("directory", None)
                else:
                    digest = _copy_file(source, destination)
                    expected_tree[relative] = ("file", digest)
        except (HandoffError, OSError) as error:
            if not _remove_partial_target(
                plan.destination, destination_identity, expected_tree
            ):
                raise HandoffError(
                    "Handoff failed; partial output was preserved because it could not be safely removed."
                ) from error
            raise HandoffError("Handoff failed; partial package output was cleaned.") from error

    try:
        verification = verify_handoff_package(plan.destination, plan.source)
        if build_manifest(plan.source).fingerprint != plan.fingerprint:
            raise HandoffError("Source project changed during packaging; handoff is not current.")
    except (HandoffError, IntegrityError, OSError) as error:
        if not _remove_partial_target(
            plan.destination, destination_identity, expected_tree
        ):
            raise HandoffError(
                "Handoff verification failed; output was preserved because it may contain user data."
            ) from error
        if isinstance(error, HandoffError):
            raise
        raise HandoffError("Handoff verification failed; package output was removed.") from error
    return verification


def confirm_and_create_handoff(
    project_root: Path,
    destination: Path,
    assume_yes: bool = False,
    input_fn=input,
    output_fn=print,
) -> Tuple[HandoffPlan, Optional[HandoffVerification]]:
    plan = build_handoff_plan(project_root, destination)
    output_fn(format_handoff_plan_text(plan))
    if plan.readiness.state != "READY":
        return plan, None
    if not assume_yes:
        try:
            confirmation = input_fn(
                f"Ketik {handoff_confirmation_phrase(plan.destination.name)} untuk melanjutkan: "
            ).strip()
        except EOFError as error:
            raise HandoffError("Konfirmasi tidak tersedia; handoff dibatalkan.") from error
        if confirmation != handoff_confirmation_phrase(plan.destination.name):
            raise HandoffError("Konfirmasi tidak cocok; handoff dibatalkan.")
    return plan, create_handoff(plan, confirmed=True)
