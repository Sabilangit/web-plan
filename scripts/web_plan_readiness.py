"""Deterministic readiness aggregation for a Web Plan project."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from web_plan_governance import (
    ConditionalResult,
    PrivacyEvidence,
    collect_privacy_evidence,
    evaluate_conditional_requirement,
)
from web_plan_integrity import (
    ApprovalState,
    FileChanges,
    IntegrityError,
    build_manifest,
    get_approval_state,
    safe_display_path,
)
from web_plan_validator import (
    DOCUMENT_FILES,
    DOCUMENT_STATUSES,
    DOC_STATUS_RE,
    SKIPPED_STATUS,
    TIER_MATRIX,
    ValidationReport,
    validate_project,
)
from web_plan_traceability import analyze_traceability
from web_plan_lifecycle import inspect_lifecycle


INFORMATIONAL_RULES = {
    "DOC-PROGRESS-MISSING",
}
REVIEW_RULES = {
    "DOC-PROGRESS-TRACKER",
    "DOC-STATUS-MISMATCH",
    "TIER-NA-STATUS",
    "SEC-SCAN-SKIPPED",
    "SEC-SECRET-INDICATOR",
    "FILE-INVENTORY-ERROR",
    "FILE-SYMLINK-SKIPPED",
    "FILE-READ-ERROR",
    "TIER-UNKNOWN",
    "META-LEGACY-TIER-UNKNOWN",
    "META-LEGACY",
}


@dataclass(frozen=True)
class ReadinessFinding:
    finding_id: str
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None
    acknowledgeable: bool = False


@dataclass(frozen=True)
class TraceabilityAssessment:
    state: str
    findings: Tuple[ReadinessFinding, ...] = ()


@dataclass(frozen=True)
class ReadinessReport:
    project: str
    state: str
    tier: Optional[str]
    fingerprint: Optional[str]
    approval_state: str
    conditional_state: Optional[str]
    traceability_state: str
    privacy: Dict[str, Any]
    findings: Tuple[ReadinessFinding, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project": self.project,
            "state": self.state,
            "tier": self.tier,
            "fingerprint": self.fingerprint,
            "approval_state": self.approval_state,
            "conditional_state": self.conditional_state,
            "traceability_state": self.traceability_state,
            "privacy": self.privacy,
            "findings": [asdict(finding) for finding in self.findings],
        }


def _read_metadata(project_root: Path) -> Optional[Dict[str, Any]]:
    try:
        from web_plan_integrity import _json_without_duplicate_keys

        value = json.loads(
            (project_root / ".web-plan.json").read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError):
        return None
    return value if isinstance(value, dict) else None


def _append(
    findings: List[ReadinessFinding],
    rule_id: str,
    severity: str,
    message: str,
    path: Optional[str] = None,
    acknowledgeable: bool = False,
) -> None:
    findings.append(
        ReadinessFinding(
            finding_id=rule_id,
            rule_id=rule_id,
            severity=severity,
            message=message,
            path=safe_display_path(path) if path else None,
            acknowledgeable=acknowledgeable,
        )
    )


def _convert_validation_findings(report: ValidationReport) -> List[ReadinessFinding]:
    converted: List[ReadinessFinding] = []
    for finding in report.findings:
        if finding.rule_id.startswith("PRIV-") or finding.rule_id.startswith("COND-"):
            continue
        if finding.severity == "ERROR":
            severity = "BLOCKER"
        elif finding.rule_id in INFORMATIONAL_RULES:
            severity = "INFO"
        elif finding.rule_id in REVIEW_RULES:
            severity = "REVIEW"
        else:
            severity = "REVIEW"
        _append(
            converted,
            finding.rule_id,
            severity,
            finding.message,
            safe_display_path(finding.path) if finding.path else None,
        )
    return converted


def _required_document_statuses(
    project_root: Path,
    tier: Optional[str],
    conditional: ConditionalResult,
    findings: List[ReadinessFinding],
) -> None:
    if tier not in TIER_MATRIX:
        return
    requirements = dict(TIER_MATRIX[tier])
    if conditional.api_required is True:
        requirements[11] = "Required"
    for number, requirement in requirements.items():
        if requirement != "Required":
            continue
        filename = DOCUMENT_FILES[number]
        path = project_root / filename
        if not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        match = DOC_STATUS_RE.search(content)
        if not match:
            continue
        status = match.group(1)
        if status in DOCUMENT_STATUSES and status not in ("DISETUJUI", SKIPPED_STATUS):
            _append(
                findings,
                "DOC-REQUIRES-APPROVAL",
                "REVIEW",
                "Dokumen Required belum berstatus DISETUJUI oleh pengguna.",
                filename,
            )


def _approval_acknowledgments(
    project_root: Path, approval_state: ApprovalState
) -> set:
    if approval_state.state != "CURRENT":
        return set()
    metadata = _read_metadata(project_root)
    if metadata is None:
        return set()
    approval = metadata.get("approval")
    if not isinstance(approval, dict):
        return set()
    acknowledgments = approval.get("acknowledged_findings", [])
    if not isinstance(acknowledgments, list):
        return set()
    return {
        entry.get("finding_id")
        for entry in acknowledgments
        if isinstance(entry, dict) and isinstance(entry.get("finding_id"), str)
    }


def evaluate_readiness(
    project_root: Path,
    framework_root: Optional[Path] = None,
    traceability_provider: Optional[
        Callable[[Path], TraceabilityAssessment]
    ] = None,
) -> ReadinessReport:
    project = Path(project_root).resolve()
    validation = validate_project(
        project,
        framework_root=framework_root
        if framework_root is not None
        else Path(__file__).resolve().parents[1],
        stage="handoff",
    )
    findings = _convert_validation_findings(validation)
    metadata = _read_metadata(project)
    fingerprint: Optional[str] = None
    approval = ApprovalState(
        "INVALID",
        None,
        FileChanges((), (), ()),
        "Approval belum diperiksa.",
    )
    try:
        manifest = build_manifest(project)
        fingerprint = manifest.fingerprint
        approval = get_approval_state(project)
    except IntegrityError:
        _append(
            findings,
            "INTEGRITY-UNVERIFIABLE",
            "BLOCKER",
            "Project inventory atau fingerprint tidak dapat diverifikasi.",
        )

    if validation.legacy:
        _append(
            findings,
            "META-LEGACY-UNVERIFIABLE",
            "REVIEW",
            "Metadata tidak tersedia; tier, privacy, dan approval perlu ditinjau.",
        )
    elif metadata is None:
        pass
    elif metadata.get("schema_version") != 2:
        _append(
            findings,
            "META-SCHEMA-LEGACY",
            "REVIEW",
            "Metadata schema v1 dapat dibaca, tetapi perlu migration eksplisit ke v2 sebelum READY.",
            ".web-plan.json",
        )

    if approval.state == "INVALID":
        _append(
            findings,
            "APPROVAL-INVALID",
            "BLOCKER",
            approval.message,
            ".web-plan.json",
        )
    elif approval.state != "CURRENT":
        _append(
            findings,
            "APPROVAL-" + approval.state,
            "REVIEW",
            approval.message,
            ".web-plan.json",
        )

    conditional: Optional[ConditionalResult] = None
    if validation.tier == "Standard":
        conditional = evaluate_conditional_requirement(project, metadata)
        for item in conditional.findings:
            severity = "BLOCKER" if item.severity == "ERROR" else "REVIEW"
            _append(findings, item.rule_id, severity, item.message, item.path)
    else:
        conditional = ConditionalResult("NOT_APPLICABLE", False, None, ())
    _required_document_statuses(project, validation.tier, conditional, findings)
    lifecycle = inspect_lifecycle(project, validation.tier)
    for item in lifecycle.findings:
        severity = "BLOCKER" if item.severity == "ERROR" else "REVIEW"
        _append(findings, item.rule_id, severity, item.message, item.path)

    privacy_evidence: PrivacyEvidence = collect_privacy_evidence(
        project, validation.privacy_mode
    )
    acknowledgments = _approval_acknowledgments(project, approval)
    for item in privacy_evidence.findings:
        if item.rule_id in acknowledgments and approval.state == "CURRENT":
            severity = "ACKNOWLEDGED"
            message = item.message + " Pengguna telah mengakui finding ini; status evidence tetap tidak terverifikasi."
        else:
            severity = "REVIEW"
            message = item.message
        _append(
            findings,
            item.rule_id,
            severity,
            message,
            item.path,
            acknowledgeable=item.rule_id
            in {
                "PRIV-LOCAL-TRACKED",
                "PRIV-GIT-UNAVAILABLE",
                "PRIV-MODE-UNKNOWN",
                "PRIV-REMOTE-UNKNOWN",
            },
        )

    traceability_state = "NOT_AVAILABLE"
    if traceability_provider is None:
        traceability = analyze_traceability(project, tier=validation.tier)
        traceability_state = traceability.state
        for item in traceability.findings:
            severity = "BLOCKER" if item.severity == "BLOCKER" else "REVIEW"
            _append(findings, item.rule_id, severity, item.message, item.path)
    else:
        assessment = traceability_provider(project)
        traceability_state = assessment.state
        if assessment.state == "BLOCKED":
            for item in assessment.findings:
                _append(findings, item.rule_id, "BLOCKER", item.message, item.path)
            if not assessment.findings:
                _append(
                    findings,
                    "TRACEABILITY-BLOCKED",
                    "BLOCKER",
                    "Traceability provider melaporkan blocker.",
                )
        elif assessment.state == "NEEDS_REVIEW":
            for item in assessment.findings:
                _append(findings, item.rule_id, "REVIEW", item.message, item.path)
            if not assessment.findings:
                _append(
                    findings,
                    "TRACEABILITY-REVIEW",
                    "REVIEW",
                    "Traceability provider memerlukan review.",
                )
        elif assessment.state not in ("CLEAR", "NOT_APPLICABLE"):
            _append(
                findings,
                "TRACEABILITY-PROVIDER-INVALID",
                "BLOCKER",
                "Traceability provider mengembalikan state yang tidak dikenal.",
            )

    if any(finding.severity == "BLOCKER" for finding in findings):
        state = "BLOCKED"
    elif any(finding.severity == "REVIEW" for finding in findings):
        state = "NEEDS REVIEW"
    else:
        state = "READY"
    return ReadinessReport(
        project=safe_display_path(project.name),
        state=state,
        tier=validation.tier,
        fingerprint=fingerprint,
        approval_state=approval.state,
        conditional_state=conditional.state if conditional is not None else None,
        traceability_state=traceability_state,
        privacy={
            "declared_mode": privacy_evidence.declared_mode,
            "git_available": privacy_evidence.git_available,
            "repository_found": privacy_evidence.repository_found,
            "tracked_file_count": len(privacy_evidence.tracked_files),
            "remote_visibility": privacy_evidence.remote_visibility,
        },
        findings=tuple(findings),
    )


def format_readiness_text(report: ReadinessReport) -> str:
    lines = [
        "Web Plan Readiness",
        f"Project: {report.project}",
        f"Readiness: {report.state}",
        f"Tier: {report.tier or 'unknown'}",
        f"Approval: {report.approval_state}",
        f"Fingerprint: {report.fingerprint or 'unavailable'}",
        f"Conditional API: {report.conditional_state or 'not evaluated'}",
        f"Traceability: {report.traceability_state}",
        f"Privacy mode: {report.privacy['declared_mode'] or 'unknown'}",
        f"Git available: {'yes' if report.privacy['git_available'] else 'no'}",
        f"Tracked files: {report.privacy['tracked_file_count']}",
        f"Remote visibility: {report.privacy['remote_visibility']}",
        f"Findings: {len(report.findings)}",
    ]
    for finding in report.findings:
        location = f" [{finding.path}]" if finding.path else ""
        lines.append(
            f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}"
        )
    return "\n".join(lines)


def format_readiness_json(report: ReadinessReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
