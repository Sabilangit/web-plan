"""Read-only stable-ID traceability validation and change-impact analysis."""

from __future__ import annotations

import json
import re
import stat
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from web_plan_integrity import (
    IntegrityError,
    _is_reparse_point,
    _json_without_duplicate_keys,
    safe_display_path,
)
from web_plan_validator import (
    DOCUMENT_FILES,
    DOC_STATUS_RE,
    SECRET_PATTERNS,
    TIER_MATRIX,
)


GRAPH_PATH = ".web-plan/traceability.json"
GRAPH_SCHEMA_VERSION = 1
MAX_DOCUMENT_BYTES = 2 * 1024 * 1024
MAX_REASON_LENGTH = 4096
ID_RE = re.compile(r"^(REQ|FEAT|FLOW|PAGE|DATA|API|AC)-[0-9]+$")
NODE_SOURCES = {
    "REQ": (
        "02-product-requirements.md",
        re.compile(r"^\s*\|\s*`?(REQ-[0-9]+)`?\s*\|"),
    ),
    "FEAT": (
        "05-feature-specification.md",
        re.compile(r"^\s*###\s+`?(FEAT-[0-9]+)`?(?=\s|$)"),
    ),
    "FLOW": (
        "04-user-flow.md",
        re.compile(r"^\s*-\s*\*\*ID & Nama Alur:\*\*\s*`?(FLOW-[0-9]+)`?(?=\s|$)"),
    ),
    "PAGE": (
        "07-page-specification.md",
        re.compile(r"^\s*\|\s*`?(PAGE-[0-9]+)`?\s*\|"),
    ),
    "DATA": (
        "10-database-schema.md",
        re.compile(r"^\s*####\s+`?(DATA-[0-9]+)`?(?=\s|$)"),
    ),
    "API": (
        "11-api-specification.md",
        re.compile(r"^\s*\|\s*`?(API-[0-9]+)`?\s*\|"),
    ),
    "AC": (
        "14-acceptance-criteria.md",
        re.compile(r"^\s*\|\s*`?(AC-[0-9]+)`?\s*\|"),
    ),
}
RELATION_TYPES = {
    "implemented_by": ("REQ", "FEAT"),
    "realized_in": ("FEAT", "FLOW"),
    "navigates_to": ("FLOW", "PAGE"),
    "appears_on": ("FEAT", "PAGE"),
    "uses_data": ("FEAT", "DATA"),
    "exposed_by": ("DATA", "API"),
    "verified_by": ("REQ", "AC"),
}


@dataclass(frozen=True)
class TraceabilityNode:
    node_id: str
    kind: str
    path: str
    line: int


@dataclass(frozen=True)
class TraceabilityEdge:
    source: str
    target: str
    relation: str
    reason: str


@dataclass(frozen=True)
class TraceabilityFinding:
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None
    line: Optional[int] = None


@dataclass(frozen=True)
class TraceabilityReport:
    state: str
    nodes: Tuple[TraceabilityNode, ...]
    edges: Tuple[TraceabilityEdge, ...]
    findings: Tuple[TraceabilityFinding, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "nodes": [asdict(node) for node in self.nodes],
            "edges": [asdict(edge) for edge in self.edges],
            "findings": [asdict(finding) for finding in self.findings],
        }


@dataclass(frozen=True)
class ImpactReport:
    state: str
    source: str
    affected_ids: Tuple[str, ...]
    edges: Tuple[TraceabilityEdge, ...]
    findings: Tuple[TraceabilityFinding, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "source": self.source,
            "affected_ids": list(self.affected_ids),
            "edges": [asdict(edge) for edge in self.edges],
            "findings": [asdict(finding) for finding in self.findings],
        }


def _finding(
    findings: List[TraceabilityFinding],
    rule_id: str,
    severity: str,
    message: str,
    path: Optional[str] = None,
    line: Optional[int] = None,
) -> None:
    findings.append(
        TraceabilityFinding(
            rule_id,
            severity,
            message,
            safe_display_path(path) if path else None,
            line,
        )
    )


def _sanitize_reason(value: str) -> str:
    sanitized = value
    for rule_name, pattern in SECRET_PATTERNS:
        def redact(match: re.Match[str]) -> str:
            if rule_name == "credential-assignment":
                secret = next((group for group in match.groups() if group), "")
                return match.group(0).replace(secret, "[redacted]") if secret else "[redacted]"
            return "[redacted]"

        sanitized = pattern.sub(redact, sanitized)
    return "".join(
        f"\\x{ord(character):02x}"
        if ord(character) < 0x20 or 0x7f <= ord(character) < 0xa0
        else character
        for character in sanitized
    )


def _read_nodes(
    root: Path, findings: List[TraceabilityFinding], tier: Optional[str]
) -> Tuple[TraceabilityNode, ...]:
    nodes: List[TraceabilityNode] = []
    seen: Dict[str, TraceabilityNode] = {}
    document_numbers = {filename: number for number, filename in DOCUMENT_FILES.items()}
    active_optional_statuses = {
        "SEDANG DIBAHAS",
        "MENUNGGU PERSETUJUAN",
        "DISETUJUI",
    }
    for kind, (relative_path, pattern) in NODE_SOURCES.items():
        path = root / relative_path
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        except OSError:
            _finding(
                findings,
                "TRACE-DOCUMENT-UNREADABLE",
                "REVIEW",
                "Dokumen traceability tidak dapat diperiksa; detail sistem disembunyikan.",
                relative_path,
            )
            continue
        if _is_reparse_point(path, info) or not stat.S_ISREG(info.st_mode):
            _finding(
                findings,
                "TRACE-DOCUMENT-UNSAFE",
                "BLOCKER",
                "Dokumen traceability bukan file reguler yang aman.",
                relative_path,
            )
            continue
        if info.st_size > MAX_DOCUMENT_BYTES:
            _finding(
                findings,
                "TRACE-DOCUMENT-TOO-LARGE",
                "REVIEW",
                "Dokumen traceability melampaui batas baca 2 MiB.",
                relative_path,
            )
            continue
        try:
            content = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            _finding(
                findings,
                "TRACE-DOCUMENT-UNREADABLE",
                "REVIEW",
                "Dokumen traceability tidak dapat dibaca sebagai UTF-8.",
                relative_path,
            )
            continue
        if tier in TIER_MATRIX:
            requirement = TIER_MATRIX[tier].get(document_numbers[relative_path])
            if requirement != "Required":
                status_match = DOC_STATUS_RE.search(content)
                if (
                    status_match is None
                    or status_match.group(1) not in active_optional_statuses
                ):
                    continue
        for line_number, line in enumerate(content.splitlines(), start=1):
            match = pattern.search(line)
            if not match:
                continue
            node_id = match.group(1)
            node = TraceabilityNode(node_id, kind, relative_path, line_number)
            if node_id in seen:
                previous = seen[node_id]
                _finding(
                    findings,
                    "TRACE-DUPLICATE-ID",
                    "BLOCKER",
                    f"ID {node_id} dideklarasikan lebih dari sekali ({previous.path}:{previous.line}).",
                    relative_path,
                    line_number,
                )
                continue
            seen[node_id] = node
            nodes.append(node)
    return tuple(sorted(nodes, key=lambda node: node.node_id))


def _metadata_tier(root: Path) -> Optional[str]:
    path = root / ".web-plan.json"
    try:
        metadata = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError):
        return None
    tier = metadata.get("tier") if isinstance(metadata, dict) else None
    if isinstance(tier, str) and tier in TIER_MATRIX:
        return tier
    return None


def _read_graph(
    root: Path, nodes: Tuple[TraceabilityNode, ...], findings: List[TraceabilityFinding]
) -> Tuple[TraceabilityEdge, ...]:
    directory = root / ".web-plan"
    try:
        directory_info = directory.lstat()
    except FileNotFoundError:
        directory_info = None
    except OSError:
        _finding(
            findings,
            "TRACE-GRAPH-UNREADABLE",
            "REVIEW",
            "Folder graph traceability tidak dapat diperiksa; detail sistem disembunyikan.",
            GRAPH_PATH,
        )
        return ()
    if directory_info is not None and (
        _is_reparse_point(directory, directory_info)
        or not stat.S_ISDIR(directory_info.st_mode)
    ):
        _finding(
            findings,
            "TRACE-GRAPH-UNSAFE",
            "BLOCKER",
            "Folder graph traceability bukan direktori fisik yang aman.",
            GRAPH_PATH,
        )
        return ()
    path = root / GRAPH_PATH
    try:
        info = path.lstat()
    except FileNotFoundError:
        if nodes:
            _finding(
                findings,
                "TRACE-GRAPH-MISSING",
                "REVIEW",
                "Stable ID ditemukan, tetapi graph .web-plan/traceability.json belum tersedia.",
                GRAPH_PATH,
            )
        return ()
    except OSError:
        _finding(
            findings,
            "TRACE-GRAPH-UNREADABLE",
            "REVIEW",
            "Graph traceability tidak dapat diperiksa; detail sistem disembunyikan.",
            GRAPH_PATH,
        )
        return ()
    if _is_reparse_point(path, info) or not stat.S_ISREG(info.st_mode):
        _finding(
            findings,
            "TRACE-GRAPH-UNSAFE",
            "BLOCKER",
            "Graph traceability bukan file reguler yang aman.",
            GRAPH_PATH,
        )
        return ()
    if info.st_size > MAX_DOCUMENT_BYTES:
        _finding(
            findings,
            "TRACE-GRAPH-TOO-LARGE",
            "BLOCKER",
            "Graph traceability melampaui batas ukuran 2 MiB.",
            GRAPH_PATH,
        )
        return ()
    try:
        graph = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_json_without_duplicate_keys,
        )
    except FileNotFoundError:
        _finding(
            findings,
            "TRACE-GRAPH-CHANGED",
            "REVIEW",
            "Graph traceability berubah saat dibaca; jalankan pemeriksaan ulang.",
            GRAPH_PATH,
        )
        return ()
    except (OSError, UnicodeError, json.JSONDecodeError, IntegrityError):
        _finding(
            findings,
            "TRACE-GRAPH-INVALID",
            "BLOCKER",
            "Graph traceability bukan JSON valid atau memiliki field duplikat.",
            GRAPH_PATH,
        )
        return ()
    if (
        not isinstance(graph, dict)
        or set(graph) != {"schema_version", "edges"}
        or type(graph.get("schema_version")) is not int
        or graph.get("schema_version") != GRAPH_SCHEMA_VERSION
        or not isinstance(graph.get("edges"), list)
    ):
        _finding(
            findings,
            "TRACE-GRAPH-SCHEMA-INVALID",
            "BLOCKER",
            "Graph traceability harus memakai schema_version 1 dengan field schema yang tepat.",
            GRAPH_PATH,
        )
        return ()

    node_map = {node.node_id: node for node in nodes}
    edges: List[TraceabilityEdge] = []
    seen_edges = set()
    for index, value in enumerate(graph["edges"], start=1):
        if not isinstance(value, dict) or set(value) != {
            "from",
            "to",
            "relation",
            "reason",
        }:
            _finding(
                findings,
                "TRACE-EDGE-INVALID",
                "BLOCKER",
                f"Edge nomor {index} memiliki bentuk atau field yang tidak valid.",
                GRAPH_PATH,
                index,
            )
            continue
        source = value["from"]
        target = value["to"]
        relation = value["relation"]
        reason = value["reason"]
        if (
            not isinstance(source, str)
            or not ID_RE.fullmatch(source)
            or not isinstance(target, str)
            or not ID_RE.fullmatch(target)
            or not isinstance(relation, str)
            or relation not in RELATION_TYPES
            or not isinstance(reason, str)
            or not reason.strip()
            or len(reason) > MAX_REASON_LENGTH
        ):
            _finding(
                findings,
                "TRACE-EDGE-INVALID",
                "BLOCKER",
                f"Edge nomor {index} memiliki ID, relation, atau reason yang tidak valid.",
                GRAPH_PATH,
                index,
            )
            continue
        edge_key = (source, target, relation)
        if edge_key in seen_edges:
            _finding(
                findings,
                "TRACE-DUPLICATE-EDGE",
                "BLOCKER",
                f"Edge nomor {index} menduplikasi hubungan yang sudah ada.",
                GRAPH_PATH,
                index,
            )
            continue
        seen_edges.add(edge_key)
        expected_types = RELATION_TYPES[relation]
        source_type = source.split("-", 1)[0]
        target_type = target.split("-", 1)[0]
        if (source_type, target_type) != expected_types:
            _finding(
                findings,
                "TRACE-RELATION-MISMATCH",
                "BLOCKER",
                f"Relation pada edge nomor {index} tidak cocok dengan jenis ID.",
                GRAPH_PATH,
                index,
            )
            continue
        missing = [node_id for node_id in (source, target) if node_id not in node_map]
        if missing:
            _finding(
                findings,
                "TRACE-REFERENCE-UNKNOWN",
                "BLOCKER",
                f"Edge nomor {index} merujuk ID yang tidak dideklarasikan: {', '.join(missing)}.",
                GRAPH_PATH,
                index,
            )
            continue
        edges.append(
            TraceabilityEdge(source, target, relation, _sanitize_reason(reason.strip()))
        )

    if nodes and not edges and not any(
        finding.rule_id.startswith("TRACE-GRAPH-") for finding in findings
    ):
        _finding(
            findings,
            "TRACE-EDGES-EMPTY",
            "REVIEW",
            "Stable ID ditemukan, tetapi graph belum memiliki hubungan.",
            GRAPH_PATH,
        )
    connected = {edge.source for edge in edges} | {edge.target for edge in edges}
    unlinked = [node.node_id for node in nodes if node.node_id not in connected]
    if unlinked:
        shown = ", ".join(unlinked[:50])
        suffix = " (daftar dipotong)." if len(unlinked) > 50 else "."
        _finding(
            findings,
            "TRACE-UNLINKED-NODES",
            "REVIEW",
            f"Stable ID belum terhubung ke edge: {shown}{suffix}",
        )
    return tuple(edges)


def _state_for(findings: List[TraceabilityFinding]) -> str:
    if any(finding.severity == "BLOCKER" for finding in findings):
        return "BLOCKED"
    if any(finding.severity == "REVIEW" for finding in findings):
        return "NEEDS_REVIEW"
    return "CLEAR"


def analyze_traceability(
    project_root: Path, tier: Optional[str] = None
) -> TraceabilityReport:
    root = Path(project_root).absolute()
    findings: List[TraceabilityFinding] = []
    try:
        info = root.lstat()
    except OSError:
        _finding(
            findings,
            "TRACE-PROJECT-UNAVAILABLE",
            "BLOCKER",
            "Folder proyek tidak dapat diperiksa.",
        )
        return TraceabilityReport("BLOCKED", (), (), tuple(findings))
    if _is_reparse_point(root, info) or not stat.S_ISDIR(info.st_mode):
        _finding(
            findings,
            "TRACE-PROJECT-UNSAFE",
            "BLOCKER",
            "Root proyek harus berupa direktori fisik yang aman.",
        )
        return TraceabilityReport("BLOCKED", (), (), tuple(findings))
    root = root.resolve(strict=True)
    active_tier = tier if isinstance(tier, str) and tier in TIER_MATRIX else _metadata_tier(root)
    nodes = _read_nodes(root, findings, active_tier)
    edges = _read_graph(root, nodes, findings)
    if not nodes and not edges and not findings:
        return TraceabilityReport("NOT_APPLICABLE", (), (), ())
    return TraceabilityReport(
        _state_for(findings),
        nodes,
        edges,
        tuple(findings),
    )


def analyze_impact(project_root: Path, source_id: str) -> ImpactReport:
    report = analyze_traceability(project_root)
    findings = list(report.findings)
    node_ids = {node.node_id for node in report.nodes}
    if not isinstance(source_id, str) or not ID_RE.fullmatch(source_id) or source_id not in node_ids:
        _finding(
            findings,
            "TRACE-IMPACT-SOURCE-MISSING",
            "BLOCKER",
            "ID sumber tidak ditemukan pada deklarasi traceability.",
        )
        return ImpactReport(
            _state_for(findings),
            source_id if isinstance(source_id, str) and ID_RE.fullmatch(source_id) else "[invalid]",
            (),
            (),
            tuple(findings),
        )

    adjacency: Dict[str, List[TraceabilityEdge]] = {}
    for edge in report.edges:
        adjacency.setdefault(edge.source, []).append(edge)
    for outgoing in adjacency.values():
        outgoing.sort(key=lambda edge: (edge.target, edge.relation, edge.reason))
    queue = deque([source_id])
    visited = {source_id}
    traversed: List[TraceabilityEdge] = []
    while queue:
        current = queue.popleft()
        for edge in adjacency.get(current, []):
            traversed.append(edge)
            if edge.target not in visited:
                visited.add(edge.target)
                queue.append(edge.target)
    return ImpactReport(
        report.state,
        source_id,
        tuple(sorted(visited - {source_id})),
        tuple(traversed),
        tuple(findings),
    )


def format_traceability_text(report: TraceabilityReport) -> str:
    lines = [
        "Web Plan Traceability",
        f"State: {report.state}",
        f"Declared IDs: {len(report.nodes)}",
        f"Edges: {len(report.edges)}",
    ]
    for node in report.nodes:
        lines.append(f"ID {node.node_id} ({node.kind}) [{node.path}:{node.line}]")
    for edge in report.edges:
        lines.append(
            f"{edge.source} -[{edge.relation}]-> {edge.target}: {edge.reason}"
        )
    for finding in report.findings:
        location = f" [{finding.path}:{finding.line}]" if finding.path else ""
        lines.append(
            f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}"
        )
    return "\n".join(lines)


def format_impact_text(report: ImpactReport) -> str:
    lines = [
        "Web Plan Change Impact",
        f"State: {report.state}",
        f"Source: {report.source}",
        f"Affected IDs: {len(report.affected_ids)}",
    ]
    lines.extend(f"Affected: {node_id}" for node_id in report.affected_ids)
    for edge in report.edges:
        lines.append(
            f"{edge.source} -[{edge.relation}]-> {edge.target}: {edge.reason}"
        )
    for finding in report.findings:
        location = f" [{finding.path}:{finding.line}]" if finding.path else ""
        lines.append(
            f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}"
        )
    return "\n".join(lines)


def format_traceability_json(report: TraceabilityReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def format_impact_json(report: ImpactReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
