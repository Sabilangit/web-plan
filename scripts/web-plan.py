#!/usr/bin/env python3
"""Command-line entry point for Web Plan validation and integrity operations."""

import argparse
import json
import sys
from pathlib import Path

from web_plan_integrity import (
    IntegrityError,
    acknowledge_finding,
    build_manifest,
    format_changes,
    get_approval_state,
    safe_display_path,
    write_approval,
)
from web_plan_governance import (
    approve_conditional_declaration,
    collect_privacy_evidence,
    evaluate_conditional_requirement,
)
from web_plan_readiness import (
    evaluate_readiness,
    format_readiness_json,
    format_readiness_text,
)
from web_plan_traceability import (
    analyze_impact,
    analyze_traceability,
    format_impact_json,
    format_impact_text,
    format_traceability_json,
    format_traceability_text,
)
from web_plan_migration import MigrationError, migrate_project
from web_plan_project import ProjectInitError, confirm_and_initialize
from web_plan_lifecycle import (
    format_lifecycle_json,
    format_lifecycle_text,
    inspect_lifecycle,
)
from web_plan_review import (
    build_change_review,
    format_change_review_json,
    format_change_review_text,
)
from web_plan_handoff import (
    HandoffError,
    build_handoff_plan,
    create_handoff,
    format_handoff_plan_text,
    handoff_confirmation_phrase,
    verify_handoff_package,
)
from web_plan_validator import (
    PRIVACY_MODES,
    TIERS,
    format_json,
    format_text,
    validate_project,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and inspect Web Plan projects.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser(
        "init", help="preview and initialize a new project workspace"
    )
    init_parser.add_argument("name", help="safe project name")
    init_parser.add_argument("--tier", choices=TIERS, default="Standard")
    init_parser.add_argument(
        "--privacy-mode", choices=PRIVACY_MODES, default="local-only"
    )
    init_parser.add_argument(
        "--yes",
        action="store_true",
        help="confirm creation non-interactively after displaying the preview",
    )
    validate_parser = subparsers.add_parser("validate", help="validate one project folder")
    validate_parser.add_argument("project_path", type=Path, help="path to the project folder")
    validate_parser.add_argument("--stage", choices=("draft", "handoff"), default="handoff")
    validate_parser.add_argument("--format", choices=("text", "json"), default="text")
    validate_parser.add_argument(
        "--tier",
        choices=TIERS,
        help="tier override for a legacy project without .web-plan.json",
    )
    validate_parser.add_argument(
        "--privacy-mode",
        choices=PRIVACY_MODES,
        help="privacy mode override; required to inspect tracked state for legacy projects",
    )
    status_parser = subparsers.add_parser(
        "status", help="inspect current project approval state without modifying files"
    )
    status_parser.add_argument("project_path", type=Path)
    status_parser.add_argument("--format", choices=("text", "json"), default="text")
    changes_parser = subparsers.add_parser(
        "changes", help="compare project files with the approved manifest without writing"
    )
    changes_parser.add_argument("project_path", type=Path)
    changes_parser.add_argument("--format", choices=("text", "json"), default="text")
    review_parser = subparsers.add_parser(
        "review", help="review changed files and explain traceability impact without writing"
    )
    review_parser.add_argument("project_path", type=Path)
    review_parser.add_argument("--format", choices=("text", "json"), default="text")
    lifecycle_parser = subparsers.add_parser(
        "lifecycle", help="inspect decision and change-request lifecycle records"
    )
    lifecycle_parser.add_argument("project_path", type=Path)
    lifecycle_parser.add_argument("--format", choices=("text", "json"), default="text")
    handoff_parser = subparsers.add_parser(
        "handoff", help="preview and create a verified local handoff folder"
    )
    handoff_parser.add_argument("project_path", type=Path)
    handoff_parser.add_argument("destination", type=Path)
    handoff_parser.add_argument("--yes", action="store_true")
    handoff_parser.add_argument("--format", choices=("text", "json"), default="text")
    verify_handoff_parser = subparsers.add_parser(
        "verify-handoff", help="verify a handoff folder's file inventory and hashes"
    )
    verify_handoff_parser.add_argument("handoff_path", type=Path)
    verify_handoff_parser.add_argument(
        "--source", type=Path, help="also verify that the source project is still READY and unchanged"
    )
    verify_handoff_parser.add_argument("--format", choices=("text", "json"), default="text")
    approve_parser = subparsers.add_parser(
        "approve", help="explicitly approve the current project fingerprint"
    )
    approve_parser.add_argument("project_path", type=Path)
    acknowledge_parser = subparsers.add_parser(
        "acknowledge", help="explicitly acknowledge an eligible review finding"
    )
    acknowledge_parser.add_argument("project_path", type=Path)
    acknowledge_parser.add_argument("finding_id")
    conditional_parser = subparsers.add_parser(
        "approve-conditional", help="explicitly approve a pending conditional decision"
    )
    conditional_parser.add_argument("project_path", type=Path)
    conditional_parser.add_argument("decision_id")
    privacy_parser = subparsers.add_parser(
        "privacy", help="inspect declared privacy and local Git evidence without writing"
    )
    privacy_parser.add_argument("project_path", type=Path)
    privacy_parser.add_argument("--format", choices=("text", "json"), default="text")
    traceability_parser = subparsers.add_parser(
        "traceability", help="validate declared stable IDs and traceability edges"
    )
    traceability_parser.add_argument("project_path", type=Path)
    traceability_parser.add_argument("--format", choices=("text", "json"), default="text")
    impact_parser = subparsers.add_parser(
        "impact", help="show downstream IDs affected by a source ID"
    )
    impact_parser.add_argument("project_path", type=Path)
    impact_parser.add_argument("source_id")
    impact_parser.add_argument("--format", choices=("text", "json"), default="text")
    migration_parser = subparsers.add_parser(
        "migrate", help="preview or explicitly migrate legacy metadata schema v1"
    )
    migration_parser.add_argument("project_path", type=Path)
    migration_parser.add_argument(
        "--apply",
        action="store_true",
        help="apply the preview after typing its exact confirmation phrase",
    )
    arguments = parser.parse_args()

    if arguments.command == "init":
        try:
            plan = confirm_and_initialize(
                Path(__file__).resolve().parents[1],
                arguments.name,
                arguments.tier,
                privacy_mode=arguments.privacy_mode,
                assume_yes=arguments.yes,
            )
        except ProjectInitError as error:
            print(f"Project initialization error: {error}", file=sys.stderr)
            return 2
        print(f"Project initialized: projects/{plan.name} (Tier: {plan.tier})")
        return 0

    if arguments.command == "validate":
        try:
            report = validate_project(
                arguments.project_path,
                stage=arguments.stage,
                tier_override=arguments.tier,
                privacy_mode_override=arguments.privacy_mode,
            )
        except (OSError, RuntimeError) as error:
            print(
                f"Validator error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 3
        output = format_json(report) if arguments.format == "json" else format_text(report)
        print(output)
        return report.exit_code

    if arguments.command == "review":
        try:
            report = build_change_review(arguments.project_path)
        except (IntegrityError, OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Change review error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        output = (
            format_change_review_json(report)
            if arguments.format == "json"
            else format_change_review_text(report)
        )
        print(output)
        return 1 if report.findings or report.lifecycle.findings else 0

    if arguments.command == "lifecycle":
        try:
            validation = validate_project(arguments.project_path, stage="draft")
            report = inspect_lifecycle(arguments.project_path, validation.tier)
        except (OSError, RuntimeError) as error:
            print(
                f"Lifecycle error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 2
        output = (
            format_lifecycle_json(report)
            if arguments.format == "json"
            else format_lifecycle_text(report)
        )
        print(output)
        return 0 if report.state == "CLEAR" else 1

    if arguments.command == "handoff":
        try:
            plan = build_handoff_plan(arguments.project_path, arguments.destination)
            output = (
                json.dumps(plan.to_dict(), ensure_ascii=False, indent=2)
                if arguments.format == "json"
                else format_handoff_plan_text(plan)
            )
            print(output)
            if plan.readiness.state != "READY":
                print("Handoff not created: readiness is not READY.", file=sys.stderr)
                return 1
            if not arguments.yes:
                confirmation = input(
                    f"Ketik {handoff_confirmation_phrase(plan.destination.name)} untuk melanjutkan: "
                ).strip()
                if confirmation != handoff_confirmation_phrase(plan.destination.name):
                    print("Konfirmasi tidak cocok; handoff dibatalkan.", file=sys.stderr)
                    return 1
            verification = create_handoff(plan, confirmed=True)
        except HandoffError as error:
            print(f"Handoff error: {error}", file=sys.stderr)
            return 2
        except (OSError, RuntimeError):
            print(
                f"Handoff error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 2
        except EOFError:
            print("Input konfirmasi tidak tersedia; handoff dibatalkan.", file=sys.stderr)
            return 1
        print(
            f"Handoff verified: {safe_display_path(str(arguments.destination))} "
            f"({verification.file_count} files)"
        )
        return 0

    if arguments.command == "verify-handoff":
        try:
            verification = verify_handoff_package(
                arguments.handoff_path, source_project=arguments.source
            )
        except HandoffError as error:
            print(f"Handoff verification error: {error}", file=sys.stderr)
            return 2
        except (OSError, RuntimeError):
            print(
                f"Handoff verification error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 2
        if arguments.format == "json":
            print(json.dumps(verification.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(
                "Handoff verification: passed\n"
                f"Project: {verification.project}\n"
                f"Tier: {verification.tier}\n"
                f"Framework version: {verification.framework_version}\n"
                f"Source fingerprint: {verification.source_fingerprint}\n"
                f"Source project verified: {verification.source_verified if verification.source_verified is not None else 'not checked'}\n"
                f"Files verified: {verification.file_count}"
            )
        return 0

    if arguments.command in ("status", "changes"):
        if arguments.command == "status":
            try:
                report = evaluate_readiness(arguments.project_path)
            except (IntegrityError, OSError, RuntimeError) as error:
                message = str(error) if isinstance(error, IntegrityError) else (
                    f"Readiness error: {type(error).__name__}; detail disembunyikan."
                )
                print(message, file=sys.stderr)
                return 2
            output = (
                format_readiness_json(report)
                if arguments.format == "json"
                else format_readiness_text(report)
            )
            print(output)
            return 0 if report.state == "READY" else 1
        try:
            state = get_approval_state(arguments.project_path)
            current = state.current or build_manifest(arguments.project_path)
        except (IntegrityError, OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Integrity error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        payload = {
            "project": safe_display_path(arguments.project_path.name),
            "approval_state": state.state,
            "fingerprint": current.fingerprint,
            "added": [safe_display_path(path) for path in state.changes.added],
            "deleted": [safe_display_path(path) for path in state.changes.deleted],
            "modified": [safe_display_path(path) for path in state.changes.modified],
        }
        if arguments.format == "json":
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"Approval: {state.state}\n"
                f"Current fingerprint: {current.fingerprint}\n"
                f"{format_changes(state.changes)}"
            )
        return 1 if state.changes.changed or state.state != "CURRENT" else 0

    if arguments.command == "approve":
        try:
            state = get_approval_state(arguments.project_path)
            if state.state == "INVALID":
                print(state.message, file=sys.stderr)
                return 2
            current = state.current or build_manifest(arguments.project_path)
            print(f"Project: {safe_display_path(arguments.project_path.name)}")
            print(f"Fingerprint to approve: {current.fingerprint}")
            print(f"Files in manifest: {len(current.files)}")
            confirmation = input("Ketik fingerprint di atas untuk menyetujui: ").strip()
            if confirmation != current.fingerprint:
                print("Fingerprint tidak cocok; approval dibatalkan.", file=sys.stderr)
                return 1
            approved_by = input("Label pemberi persetujuan (opsional): ").strip()
            write_approval(
                arguments.project_path,
                expected_fingerprint=confirmation,
                approved_by=approved_by or None,
            )
        except (IntegrityError, OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Approval error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        except EOFError:
            print("Input konfirmasi tidak tersedia; approval dibatalkan.", file=sys.stderr)
            return 1
        print("Approval berhasil dicatat untuk fingerprint yang dikonfirmasi.")
        return 0

    if arguments.command == "acknowledge":
        try:
            report = evaluate_readiness(arguments.project_path)
            candidate = next(
                (
                    finding
                    for finding in report.findings
                    if finding.finding_id == arguments.finding_id
                    and finding.acknowledgeable
                    and finding.severity == "REVIEW"
                ),
                None,
            )
            if candidate is None or report.fingerprint is None:
                print(
                    "Finding tidak tersedia atau tidak dapat di-acknowledge.",
                    file=sys.stderr,
                )
                return 2
            print(
                f"Finding: {arguments.finding_id}\n"
                "Acknowledgment tidak mengubah evidence menjadi VERIFIED.\n"
                f"Fingerprint: {report.fingerprint}"
            )
            fingerprint_confirmation = input(
                "Ketik fingerprint di atas untuk melanjutkan: "
            ).strip()
            if fingerprint_confirmation != report.fingerprint:
                print("Fingerprint tidak cocok; acknowledgment dibatalkan.", file=sys.stderr)
                return 1
            phrase = input(f"Ketik ACK {arguments.finding_id} untuk mengakui finding: ").strip()
            if phrase != f"ACK {arguments.finding_id}":
                print("Konfirmasi tidak cocok; acknowledgment dibatalkan.", file=sys.stderr)
                return 1
            label = input("Label pemberi acknowledgment (opsional): ").strip()
            acknowledge_finding(
                arguments.project_path,
                expected_fingerprint=fingerprint_confirmation,
                finding_id=arguments.finding_id,
                acknowledged_by=label or None,
            )
        except (IntegrityError, OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Acknowledgment error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        except EOFError:
            print("Input konfirmasi tidak tersedia; acknowledgment dibatalkan.", file=sys.stderr)
            return 1
        print(
            "Acknowledgment dicatat. Evidence tetap UNKNOWN atau sesuai hasil lokal; "
            "perubahan project akan membatalkan approval."
        )
        return 0

    if arguments.command == "approve-conditional":
        try:
            metadata = json.loads(
                (arguments.project_path / ".web-plan.json").read_text(encoding="utf-8")
            )
            result = evaluate_conditional_requirement(arguments.project_path, metadata)
            if (
                result.state != "PENDING"
                or result.declaration is None
                or result.declaration.decision_id != arguments.decision_id
            ):
                print(
                    "Deklarasi conditional tidak ditemukan atau bukan pending.",
                    file=sys.stderr,
                )
                return 2
            manifest = build_manifest(arguments.project_path)
            print(
                f"Decision ID: {arguments.decision_id}\n"
                f"Current fingerprint: {manifest.fingerprint}\n"
                "Persetujuan ini mengubah Markdown; project approval perlu diperbarui setelahnya."
            )
            fingerprint_confirmation = input(
                "Ketik fingerprint di atas untuk menyetujui deklarasi: "
            ).strip()
            if fingerprint_confirmation != manifest.fingerprint:
                print("Fingerprint tidak cocok; persetujuan dibatalkan.", file=sys.stderr)
                return 1
            phrase = input(
                f"Ketik APPROVE {arguments.decision_id} untuk menyetujui: "
            ).strip()
            if phrase != f"APPROVE {arguments.decision_id}":
                print("Konfirmasi tidak cocok; persetujuan dibatalkan.", file=sys.stderr)
                return 1
            label = input("Label pemberi persetujuan (opsional): ").strip()
            approve_conditional_declaration(
                arguments.project_path,
                decision_id=arguments.decision_id,
                expected_fingerprint=fingerprint_confirmation,
                approved_by=label or None,
            )
        except (IntegrityError, OSError, RuntimeError, ValueError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Conditional approval error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        except EOFError:
            print("Input konfirmasi tidak tersedia; persetujuan dibatalkan.", file=sys.stderr)
            return 1
        print(
            "Deklarasi conditional disetujui. Jalankan `approve` untuk mengikat project "
            "approval ke fingerprint baru."
        )
        return 0

    if arguments.command == "privacy":
        try:
            report = evaluate_readiness(arguments.project_path)
            evidence = collect_privacy_evidence(
                arguments.project_path, report.privacy["declared_mode"]
            )
        except (IntegrityError, OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, IntegrityError) else (
                f"Privacy check error: {type(error).__name__}; detail disembunyikan."
            )
            print(message, file=sys.stderr)
            return 2
        payload = {
            "declared_mode": evidence.declared_mode,
            "git_available": evidence.git_available,
            "repository_found": evidence.repository_found,
            "tracked_files": [safe_display_path(path) for path in evidence.tracked_files],
            "remote_visibility": evidence.remote_visibility,
            "findings": [
                {
                    "rule_id": finding.rule_id,
                    "severity": finding.severity,
                    "message": finding.message,
                }
                for finding in evidence.findings
            ],
        }
        if arguments.format == "json":
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(
                f"Declared mode: {payload['declared_mode'] or 'unknown'}\n"
                f"Git available: {'yes' if payload['git_available'] else 'no'}\n"
                f"Repository found: {'yes' if payload['repository_found'] else 'no'}\n"
                f"Tracked files: {len(payload['tracked_files'])}\n"
                f"Remote visibility: {payload['remote_visibility']}"
            )
            for path in payload["tracked_files"]:
                print(f"Tracked: {path}")
            for finding in evidence.findings:
                print(f"[{finding.severity}] {finding.rule_id}: {finding.message}")
        return 0

    if arguments.command == "traceability":
        try:
            report = analyze_traceability(arguments.project_path)
        except (OSError, RuntimeError) as error:
            print(
                f"Traceability error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 2
        output = (
            format_traceability_json(report)
            if arguments.format == "json"
            else format_traceability_text(report)
        )
        print(output)
        return 0 if report.state in ("CLEAR", "NOT_APPLICABLE") else 1

    if arguments.command == "impact":
        try:
            report = analyze_impact(arguments.project_path, arguments.source_id)
        except (OSError, RuntimeError) as error:
            print(
                f"Impact analysis error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 2
        output = (
            format_impact_json(report)
            if arguments.format == "json"
            else format_impact_text(report)
        )
        print(output)
        return 0 if report.state in ("CLEAR", "NOT_APPLICABLE") else 1

    if arguments.command == "migrate":
        try:
            result = migrate_project(
                arguments.project_path,
                apply=arguments.apply,
            )
        except (MigrationError, IntegrityError) as error:
            print(f"Migration error: {error}", file=sys.stderr)
            return 2
        except (OSError, RuntimeError) as error:
            print(
                f"Migration error: {type(error).__name__}; detail disembunyikan.",
                file=sys.stderr,
            )
            return 3
        print(result.message)
        if result.backup_path:
            print(f"Backup: {safe_display_path(str(result.backup_path))}")
        return result.code

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
