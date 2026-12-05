"""Validation of append-only decision and change lifecycle records."""

from __future__ import annotations

import json
import re
import stat
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from web_plan_integrity import _is_reparse_point


DECISION_STATES = {"PROPOSED", "UNDER_REVIEW", "APPROVED", "REJECTED", "SUPERSEDED"}
CHANGE_STATES = {
    "PROPOSED",
    "UNDER_REVIEW",
    "APPROVED",
    "REJECTED",
    "APPLIED",
    "CANCELLED",
    "CLOSED",
}
DECISION_TRANSITIONS = {
    "PROPOSED": {"UNDER_REVIEW", "APPROVED", "REJECTED", "SUPERSEDED"},
    "UNDER_REVIEW": {"APPROVED", "REJECTED", "SUPERSEDED"},
    "APPROVED": {"SUPERSEDED"},
    "REJECTED": {"SUPERSEDED"},
    "SUPERSEDED": set(),
}
CHANGE_TRANSITIONS = {
    "PROPOSED": {"UNDER_REVIEW", "CANCELLED"},
    "UNDER_REVIEW": {"APPROVED", "REJECTED", "CANCELLED"},
    "APPROVED": {"APPLIED", "CANCELLED"},
    "REJECTED": {"CLOSED"},
    "APPLIED": {"CLOSED"},
    "CANCELLED": {"CLOSED"},
    "CLOSED": set(),
}
DECISION_EVENT_HEADERS = (
    "Event ID",
    "Decision ID",
    "Date",
    "From",
    "To",
    "Context",
    "Reason",
    "Sources",
    "Impact",
    "Approval Evidence",
)
CHANGE_HEADERS = ("Change ID", "Created", "Summary", "Source Files")
CHANGE_EVENT_HEADERS = (
    "Event ID",
    "Change ID",
    "Date",
    "From",
    "To",
    "Reason / Evidence",
    "Decision ID",
)
DECISION_ID_RE = re.compile(r"^DEC-[0-9]+$")
CHANGE_ID_RE = re.compile(r"^CR-[0-9]+$")
DECISION_EVENT_ID_RE = re.compile(r"^DE-[0-9]+$")
CHANGE_EVENT_ID_RE = re.compile(r"^CE-[0-9]+$")
MAX_LOG_BYTES = 2 * 1024 * 1024


@dataclass(frozen=True)
class LifecycleFinding:
    rule_id: str
    severity: str
    message: str
    path: Optional[str] = None


@dataclass(frozen=True)
class LifecycleReport:
    state: str
    decisions: Dict[str, str]
    changes: Dict[str, str]
    findings: Tuple[LifecycleFinding, ...]

    def to_dict(self) -> Dict[str, object]:
        return {
            "state": self.state,
            "decisions": self.decisions,
            "changes": self.changes,
            "findings": [asdict(item) for item in self.findings],
        }


def _split_row(line: str) -> List[str]:
    stripped = line.strip()
    if not stripped.startswith("|") or not stripped.endswith("|"):
        raise ValueError("Invalid Markdown table row.")
    cells: List[str] = []
    current: List[str] = []
    escaped = False
    for character in stripped[1:-1]:
        if character == "|" and not escaped:
            cells.append("".join(current).strip().strip("`"))
            current = []
        else:
            current.append(character)
        if character == "\\" and not escaped:
            escaped = True
        else:
            escaped = False
    cells.append("".join(current).strip().strip("`"))
    return [cell.replace("\\|", "|") for cell in cells]


def _table_rows(
    content: str, heading: str, headers: Tuple[str, ...]
) -> Tuple[str, List[Dict[str, str]]]:
    lines = content.splitlines()
    heading_matches = [
        index
        for index, line in enumerate(lines)
        if re.fullmatch(r"##\s+" + re.escape(heading) + r"\s*", line.strip(), re.IGNORECASE)
    ]
    if not heading_matches:
        return "missing", []
    if len(heading_matches) != 1:
        return "invalid", []
    start = heading_matches[0] + 1
    end = next(
        (index for index in range(start, len(lines)) if re.match(r"^#{1,2}\s", lines[index])),
        len(lines),
    )
    section = lines[start:end]
    table_start = next(
        (index for index, line in enumerate(section) if line.strip().startswith("|")),
        None,
    )
    if table_start is None or table_start + 1 >= len(section):
        return "invalid", []
    try:
        actual_headers = _split_row(section[table_start])
        separators = _split_row(section[table_start + 1])
    except ValueError:
        return "invalid", []
    if tuple(actual_headers) != headers or len(separators) != len(headers):
        return "invalid", []
    if any(not re.fullmatch(r":?-{3,}:?", cell) for cell in separators):
        return "invalid", []

    rows: List[Dict[str, str]] = []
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
            cells = _split_row(line)
        except ValueError:
            return "invalid", []
        if len(cells) != len(headers):
            return "invalid", []
        if not any(cells):
            continue
        rows.append(dict(zip(headers, cells)))
    return "valid", rows


def _read_markdown(path: Path) -> Tuple[str, Optional[str]]:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return "missing", None
    except OSError:
        return "unreadable", None
    if (
        _is_reparse_point(path, info)
        or not stat.S_ISREG(info.st_mode)
        or info.st_size > MAX_LOG_BYTES
    ):
        return "unsafe", None
    try:
        return "valid", path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return "unreadable", None


def _date_is_valid(value: str) -> bool:
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _decision_states(
    rows: List[Dict[str, str]], findings: List[LifecycleFinding]
) -> Dict[str, str]:
    grouped: Dict[str, List[Dict[str, str]]] = {}
    seen_events = set()
    for row in rows:
        event_id = row["Event ID"]
        decision_id = row["Decision ID"]
        target = row["To"]
        if (
            not DECISION_EVENT_ID_RE.fullmatch(event_id)
            or event_id in seen_events
            or not DECISION_ID_RE.fullmatch(decision_id)
            or target not in DECISION_STATES
            or not _date_is_valid(row["Date"])
        ):
            findings.append(
                LifecycleFinding(
                    "DECISION-EVENT-INVALID",
                    "ERROR",
                    "Decision lifecycle berisi event ID, decision ID, status, atau tanggal yang tidak valid.",
                    "15-decision-log.md",
                )
            )
            continue
        seen_events.add(event_id)
        grouped.setdefault(decision_id, []).append(row)

    states: Dict[str, str] = {}
    for decision_id, events in grouped.items():
        current: Optional[str] = None
        previous_date: Optional[str] = None
        for event in events:
            source = event["From"]
            target = event["To"]
            valid = (
                source in ("", "-") and current is None and target == "PROPOSED"
                if current is None
                else source == current
                and target in DECISION_TRANSITIONS.get(current, set())
            )
            if (
                not valid
                or (previous_date is not None and event["Date"] < previous_date)
                or (
                    target == "APPROVED"
                    and event["Approval Evidence"].strip() in {"", "-"}
                )
            ):
                findings.append(
                    LifecycleFinding(
                        "DECISION-TRANSITION-INVALID",
                        "ERROR",
                        "Decision lifecycle memiliki urutan transisi atau approval evidence yang tidak valid.",
                        "15-decision-log.md",
                    )
                )
                current = None
                break
            current = target
            previous_date = event["Date"]
        if current is not None:
            states[decision_id] = current
    return states


def _change_states(
    request_rows: List[Dict[str, str]],
    event_rows: List[Dict[str, str]],
    findings: List[LifecycleFinding],
) -> Dict[str, str]:
    requests: Dict[str, Dict[str, str]] = {}
    for row in request_rows:
        change_id = row["Change ID"]
        if (
            not CHANGE_ID_RE.fullmatch(change_id)
            or change_id in requests
            or not _date_is_valid(row["Created"])
            or not row["Summary"].strip()
            or not row["Source Files"].strip()
        ):
            findings.append(
                LifecycleFinding(
                    "CHANGE-REQUEST-INVALID",
                    "ERROR",
                    "Change request memiliki ID, tanggal, ringkasan, atau sumber yang tidak valid.",
                    "16-change-log.md",
                )
            )
            continue
        requests[change_id] = row

    grouped: Dict[str, List[Dict[str, str]]] = {}
    seen_events = set()
    for row in event_rows:
        event_id = row["Event ID"]
        change_id = row["Change ID"]
        target = row["To"]
        if (
            not CHANGE_EVENT_ID_RE.fullmatch(event_id)
            or event_id in seen_events
            or change_id not in requests
            or target not in CHANGE_STATES
            or not _date_is_valid(row["Date"])
            or (
                row["Decision ID"] not in ("", "-")
                and not DECISION_ID_RE.fullmatch(row["Decision ID"])
            )
        ):
            findings.append(
                LifecycleFinding(
                    "CHANGE-EVENT-INVALID",
                    "ERROR",
                    "Change lifecycle berisi event ID, request ID, status, tanggal, atau decision ID yang tidak valid.",
                    "16-change-log.md",
                )
            )
            continue
        seen_events.add(event_id)
        grouped.setdefault(change_id, []).append(row)

    states: Dict[str, str] = {}
    for change_id in requests:
        events = grouped.get(change_id, [])
        if not events:
            findings.append(
                LifecycleFinding(
                    "CHANGE-EVENT-MISSING",
                    "ERROR",
                    "Change request tidak memiliki event awal.",
                    "16-change-log.md",
                )
            )
            continue
        current: Optional[str] = None
        previous_date: Optional[str] = None
        for event in events:
            source = event["From"]
            target = event["To"]
            evidence = event["Reason / Evidence"].strip()
            valid = (
                source in ("", "-") and current is None and target == "PROPOSED"
                if current is None
                else source == current and target in CHANGE_TRANSITIONS.get(current, set())
            )
            if (
                not valid
                or (previous_date is not None and event["Date"] < previous_date)
                or (
                    target in {"APPROVED", "APPLIED"}
                    and evidence in {"", "-"}
                )
                or (
                    target == "APPROVED"
                    and not DECISION_ID_RE.fullmatch(event["Decision ID"])
                )
            ):
                findings.append(
                    LifecycleFinding(
                        "CHANGE-TRANSITION-INVALID",
                        "ERROR",
                        "Change lifecycle memiliki urutan transisi atau evidence yang tidak valid.",
                        "16-change-log.md",
                    )
                )
                current = None
                break
            current = target
            previous_date = event["Date"]
        if current is not None:
            states[change_id] = current
    orphaned = set(grouped) - set(requests)
    if orphaned:
        findings.append(
            LifecycleFinding(
                "CHANGE-ORPHAN-EVENT",
                "ERROR",
                "Change lifecycle memiliki event tanpa change request.",
                "16-change-log.md",
            )
        )
    return states


def inspect_lifecycle(project_root: Path, tier: Optional[str]) -> LifecycleReport:
    root = Path(project_root)
    findings: List[LifecycleFinding] = []

    decision_path = root / "15-decision-log.md"
    decision_read_state, decision_content = _read_markdown(decision_path)
    if decision_read_state != "valid" or decision_content is None:
        findings.append(
            LifecycleFinding(
                "DECISION-LOG-UNAVAILABLE",
                "WARNING",
                "Decision lifecycle tidak dapat diperiksa.",
                "15-decision-log.md",
            )
        )
        decision_states: Dict[str, str] = {}
    else:
        decision_table_state, decision_rows = _table_rows(
            decision_content, "Decision Lifecycle", DECISION_EVENT_HEADERS
        )
        if decision_table_state != "valid":
            findings.append(
                LifecycleFinding(
                    "DECISION-LIFECYCLE-MISSING"
                    if decision_table_state == "missing"
                    else "DECISION-LIFECYCLE-INVALID",
                    "WARNING" if decision_table_state == "missing" else "ERROR",
                    "Decision lifecycle belum tersedia atau format tabelnya tidak valid.",
                    "15-decision-log.md",
                )
            )
            decision_states = {}
        else:
            decision_states = _decision_states(decision_rows, findings)

    change_path = root / "16-change-log.md"
    change_exists = change_path.exists() or change_path.is_symlink()
    change_states: Dict[str, str] = {}
    if change_exists:
        change_read_state, change_content = _read_markdown(change_path)
        if change_read_state != "valid" or change_content is None:
            findings.append(
                LifecycleFinding(
                    "CHANGE-LOG-UNAVAILABLE",
                    "WARNING",
                    "Change lifecycle tidak dapat diperiksa.",
                    "16-change-log.md",
                )
            )
        else:
            request_state, requests = _table_rows(
                change_content, "Change Requests", CHANGE_HEADERS
            )
            event_state, events = _table_rows(
                change_content, "Change Request Events", CHANGE_EVENT_HEADERS
            )
            if request_state != "valid" or event_state != "valid":
                findings.append(
                    LifecycleFinding(
                        "CHANGE-LIFECYCLE-MISSING"
                        if request_state == "missing" or event_state == "missing"
                        else "CHANGE-LIFECYCLE-INVALID",
                        "WARNING"
                        if request_state == "missing" or event_state == "missing"
                        else "ERROR",
                        "Change lifecycle belum tersedia atau format tabelnya tidak valid.",
                        "16-change-log.md",
                    )
                )
            else:
                change_states = _change_states(requests, events, findings)
    elif tier in ("Standard", "Full"):
        findings.append(
            LifecycleFinding(
                "CHANGE-LOG-UNAVAILABLE",
                "WARNING",
                "Change lifecycle tidak tersedia untuk tier yang mewajibkan change log.",
                "16-change-log.md",
            )
        )

    for decision_id, state in decision_states.items():
        if state in {"PROPOSED", "UNDER_REVIEW"}:
            findings.append(
                LifecycleFinding(
                    "DECISION-OPEN",
                    "WARNING",
                    f"Decision {decision_id} masih berstatus {state}.",
                    "15-decision-log.md",
                )
            )
    for change_id, state in change_states.items():
        if state in {"PROPOSED", "UNDER_REVIEW", "APPROVED", "APPLIED"}:
            findings.append(
                LifecycleFinding(
                    "CHANGE-OPEN",
                    "WARNING",
                    f"Change request {change_id} masih berstatus {state}.",
                    "16-change-log.md",
                )
            )

    if any(item.severity == "ERROR" for item in findings):
        state = "BLOCKED"
    elif findings:
        state = "NEEDS_REVIEW"
    else:
        state = "CLEAR"
    return LifecycleReport(
        state=state,
        decisions=decision_states,
        changes=change_states,
        findings=tuple(findings),
    )


def format_lifecycle_text(report: LifecycleReport) -> str:
    lines = [
        "Web Plan Lifecycle",
        f"State: {report.state}",
        f"Decisions: {len(report.decisions)}",
        f"Change requests: {len(report.changes)}",
    ]
    for decision_id, state in sorted(report.decisions.items()):
        lines.append(f"Decision {decision_id}: {state}")
    for change_id, state in sorted(report.changes.items()):
        lines.append(f"Change {change_id}: {state}")
    for finding in report.findings:
        location = f" [{finding.path}]" if finding.path else ""
        lines.append(f"[{finding.severity}] {finding.rule_id}{location}: {finding.message}")
    return "\n".join(lines)


def format_lifecycle_json(report: LifecycleReport) -> str:
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
