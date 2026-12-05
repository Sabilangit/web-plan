"""Read-only change, traceability-impact, and lifecycle review reports."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from web_plan_integrity import IntegrityError, get_approval_state, safe_display_path
from web_plan_lifecycle import LifecycleReport, inspect_lifecycle
from web_plan_traceability import TraceabilityEdge, analyze_traceability


@dataclass(frozen=True)
class ReviewFinding:
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None


@dataclass(frozen=True)
class FileImpact:
    path: str
    kind: str
    source_ids: Tuple[str, ...]
    affected_ids: Tuple[str, ...]
    affected_documents: Tuple[str, ...]
    relationships: Tuple[Dict[str, str], ...]
    coverage: str


@dataclass(frozen=True)
class ChangeReviewReport:
    project: str
    approval_state: str
    baseline_available: bool
    fingerprint: Optional[str]
    added: Tuple[str, ...]
    deleted: Tuple[str, ...]
    modified: Tuple[str, ...]
    impacts: Tuple[FileImpact, ...]
    traceability_state: str
    lifecycle: LifecycleReport
    findings: Tuple[ReviewFinding, ...]

    def to_dict(self) -> Dict[str, object]:
        return {
            "project": self.project,
            "approval_state": self.approval_state,
            "baseline_available": self.baseline_available,
            "fingerprint": self.fingerprint,
            "added": list(self.added),
            "deleted": list(self.deleted),
            "modified": list(self.modified),
            "impacts": [asdict(item) for item in self.impacts],
            "traceability_state": self.traceability_state,
            "lifecycle": self.lifecycle.to_dict(),
            "findings": [asdict(item) for item in self.findings],
        }


def _impact_for_source(
    source_id: str,
    adjacency: Dict[str, List[TraceabilityEdge]],
) -> Tuple[Tuple[str, ...], Tuple[TraceabilityEdge, ...]]:
    pending = [source_id]
    visited = {source_id}
    traversed: List[TraceabilityEdge] = []
    while pending:
        current = pending.pop(0)
        for edge in adjacency.get(current, []):
            traversed.append(edge)
            if edge.target not in visited:
                visited.add(edge.target)
                pending.append(edge.target)
    return tuple(sorted(visited - {source_id})), tuple(traversed)


def build_change_review(project_root: Path) -> ChangeReviewReport:
    root = Path(project_root).resolve()
    findings: List[ReviewFinding] = []
    try:
        approval = get_approval_state(root)
    except IntegrityError:
        raise
    except OSError as error:
        raise IntegrityError("Project changes cannot be reviewed safely.") from error

    baseline_available = approval.state in {"CURRENT", "STALE"}
    if not baseline_available:
        severity = "BLOCKER" if approval.state == "INVALID" else "REVIEW"
        findings.append(
            ReviewFinding(
                "CHANGE-BASELINE-UNAVAILABLE",
                severity,
                "Approved file baseline is unavailable; changed paths cannot be compared reliably.",
                ".web-plan.json",
            )
        )

    traceability = analyze_traceability(root)
    for item in traceability.findings:
        findings.append(
            ReviewFinding(
                item.rule_id,
                "BLOCKER" if item.severity == "BLOCKER" else "REVIEW",
                item.message,
                safe_display_path(item.path) if item.path else None,
            )
        )
    nodes_by_path: Dict[str, List[str]] = {}
    path_by_id: Dict[str, str] = {}
    for node in traceability.nodes:
        nodes_by_path.setdefault(node.path, []).append(node.node_id)
        path_by_id[node.node_id] = node.path
    adjacency: Dict[str, List[TraceabilityEdge]] = {}
    for edge in traceability.edges:
        adjacency.setdefault(edge.source, []).append(edge)

    changes = approval.changes
    path_kinds = (
        [(path, "added") for path in changes.added]
        + [(path, "modified") for path in changes.modified]
        + [(path, "deleted") for path in changes.deleted]
    )
    impacts: List[FileImpact] = []
    for path, kind in path_kinds:
        source_ids = tuple(sorted(nodes_by_path.get(path, [])))
        affected_ids = set(source_ids)
        relationships: List[TraceabilityEdge] = []
        for source_id in source_ids:
            downstream, traversed = _impact_for_source(source_id, adjacency)
            affected_ids.update(downstream)
            relationships.extend(traversed)
        affected_documents = {path} if path.lower().endswith(".md") else set()
        affected_documents.update(
            path_by_id[node_id] for node_id in affected_ids if node_id in path_by_id
        )
        coverage = "COMPLETE"
        if kind in {"modified", "deleted"}:
            coverage = "PARTIAL"
            findings.append(
                ReviewFinding(
                    "CHANGE-HISTORICAL-IDS-UNAVAILABLE",
                    "REVIEW",
                    "The prior version's stable IDs are not stored in the fingerprint manifest; historical downstream impact may be incomplete.",
                    safe_display_path(path),
                )
            )
        if not source_ids and path.lower().endswith(".md") and kind != "deleted":
            coverage = "PARTIAL"
            findings.append(
                ReviewFinding(
                    "CHANGE-DOCUMENT-IDS-UNAVAILABLE",
                    "REVIEW",
                    "No current traceability IDs were found in this changed document.",
                    safe_display_path(path),
                )
            )
        if path == ".web-plan/traceability.json":
            coverage = "PARTIAL"
            findings.append(
                ReviewFinding(
                    "CHANGE-GRAPH-CHANGED",
                    "REVIEW",
                    "The traceability graph itself changed; only the current graph can be inspected.",
                    safe_display_path(path),
                )
            )
        unique_relationships = {
            (item.source, item.target, item.relation, item.reason): item
            for item in relationships
        }
        impacts.append(
            FileImpact(
                path=safe_display_path(path),
                kind=kind,
                source_ids=source_ids,
                affected_ids=tuple(sorted(affected_ids)),
                affected_documents=tuple(
                    sorted(safe_display_path(item) for item in affected_documents)
                ),
                relationships=tuple(
                    {
                        "from": edge.source,
                        "to": edge.target,
                        "relation": edge.relation,
                        "reason": edge.reason,
                    }
                    for _, edge in sorted(unique_relationships.items())
                ),
                coverage=coverage,
            )
        )

    lifecycle = inspect_lifecycle(root, None)
    return ChangeReviewReport(
        project=safe_display_path(root.name),
        approval_state=approval.state,
        baseline_available=baseline_available,
        fingerprint=approval.current.fingerprint if approval.current else None,
        added=tuple(safe_display_path(item) for item in changes.added),
        deleted=tuple(safe_display_path(item) for item in changes.deleted),
        modified=tuple(safe_display_path(item) for item in changes.modified),
        impacts=tuple(impacts),
        traceability_state=traceability.state,
        lifecycle=lifecycle,
        findings=tuple(findings),
    )


def format_change_review_text(report: ChangeReviewReport) -> str:
    lines = [
        "Web Plan Change Review",
        f"Project: {report.project}",
        f"Approval baseline: {report.approval_state}",
        f"Baseline available: {'yes' if report.baseline_available else 'no'}",
        f"Current fingerprint: {report.fingerprint or 'unavailable'}",
        f"Changed files: {len(report.added) + len(report.modified) + len(report.deleted)}",
        f"Traceability: {report.traceability_state}",
        f"Lifecycle: {report.lifecycle.state}",
    ]
    for impact in report.impacts:
        lines.append(
            f"[{impact.kind.upper()}] {impact.path} "
            f"(coverage: {impact.coverage}; source IDs: {', '.join(impact.source_ids) or 'none'})"
        )
        lines.append(
            "  Affected IDs: " + (", ".join(impact.affected_ids) or "unknown")
        )
        lines.append(
            "  Affected documents: "
            + (", ".join(impact.affected_documents) or "not mapped")
        )
        for relation in impact.relationships:
            lines.append(
                f"  {relation['from']} -[{relation['relation']}]-> {relation['to']}: "
                f"{relation['reason']}"
            )
    for finding in report.findings:
        location = f" [{finding.path}]" if finding.path else ""
        lines.append(f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}")
    for finding in report.lifecycle.findings:
        location = f" [{finding.path}]" if finding.path else ""
        lines.append(
            f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}"
        )
    return "\n".join(lines)


def format_change_review_json(report: ChangeReviewReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
