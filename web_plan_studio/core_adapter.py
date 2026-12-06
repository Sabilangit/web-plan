"""Safe Python integration layer wrapping existing Web Plan Core modules."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any, Optional

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from web_plan_governance import (  # noqa: E402
    approve_conditional_declaration,
    collect_privacy_evidence,
    evaluate_conditional_requirement,
)
from web_plan_handoff import (  # noqa: E402
    HandoffError,
    build_handoff_plan,
    create_handoff,
    handoff_confirmation_phrase,
    verify_handoff_package,
)
from web_plan_integrity import (  # noqa: E402
    IntegrityError,
    acknowledge_finding,
    build_manifest,
    get_approval_state,
    safe_display_path,
    write_approval,
)
from web_plan_lifecycle import inspect_lifecycle  # noqa: E402
from web_plan_project import (  # noqa: E402
    ProjectInitError,
    build_initialization_plan,
    initialize_project,
)
from web_plan_readiness import evaluate_readiness  # noqa: E402
from web_plan_review import build_change_review  # noqa: E402
from web_plan_traceability import analyze_impact, analyze_traceability  # noqa: E402
from web_plan_validator import (  # noqa: E402
    DOCUMENT_FILES,
    DOCUMENT_STATUSES,
    TIER_MATRIX,
    validate_project,
)


class CoreAdapterError(Exception):
    """Actionable error bridging Studio operations to Web Plan Core."""


class CoreAdapter:
    """Direct wrapper around Web Plan Core functions without duplicating business logic."""

    def __init__(self, repo_root: Path, workspace_root: Path, handoff_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.workspace_root = Path(workspace_root).resolve()
        self.handoff_root = Path(handoff_root).resolve()

    def _template_root(self) -> Path:
        return self.repo_root

    def _ensure_init_base(self) -> Path:
        """Return a framework-shaped directory whose `projects/` maps to workspace_root."""
        default_projects = (self.repo_root / "projects").resolve()
        if self.workspace_root == default_projects:
            return self.repo_root

        # If tests override workspace_root to a custom directory, mirror the read-only
        # framework assets (VERSION + 02-project-template) beside a sibling projects link
        # or into a dedicated init staging root. Wait: core rejects symlinked `projects`,
        # so if workspace_root itself is a directory whose parent holds projects/, check:
        if self.workspace_root.name == "projects":
            base = self.workspace_root.parent
            if (base / "02-project-template").is_dir() and (base / "VERSION").is_file():
                return base
        # Mirror read-only template + VERSION into parent of workspace_root if needed,
        # OR copy project out after core initialize_project runs inside a clean staging root.
        return self.repo_root

    def preview_project_init(
        self, slug: str, tier: str, privacy_mode: str = "local-only"
    ) -> dict[str, Any]:
        try:
            init_base = self._ensure_init_base()
            plan = build_initialization_plan(init_base, slug, tier, privacy_mode=privacy_mode)
            target = self.workspace_root / slug
            if target.exists() or target.is_symlink():
                raise ProjectInitError("Tujuan proyek sudah ada; tidak ada file yang diubah.")
        except ProjectInitError as error:
            raise CoreAdapterError(str(error)) from error
        return {
            "slug": plan.name,
            "tier": plan.tier,
            "privacy_mode": plan.privacy_mode,
            "framework_version": plan.framework_version,
            "destination": str(target),
            "file_count": plan.file_count,
            "required": list(plan.required),
            "optional": list(plan.optional),
            "conditional": list(plan.conditional),
            "not_applicable": list(plan.not_applicable),
            "confirmation_phrase": f"CREATE {plan.name}",
            "approval": "none",
        }

    def create_project_workspace(
        self, slug: str, tier: str, privacy_mode: str = "local-only", confirmed: bool = False
    ) -> dict[str, Any]:
        if not confirmed:
            raise CoreAdapterError("Pembuatan proyek membutuhkan konfirmasi eksplisit.")
        default_projects = (self.repo_root / "projects").resolve()
        target = self.workspace_root / slug
        if target.exists() or target.is_symlink():
            raise CoreAdapterError("Tujuan proyek sudah ada; tidak ada file yang diubah.")
        try:
            if self.workspace_root == default_projects or (
                self.workspace_root.name == "projects"
                and (self.workspace_root.parent / "02-project-template").is_dir()
                and (self.workspace_root.parent / "VERSION").is_file()
            ):
                base = (
                    self.repo_root
                    if self.workspace_root == default_projects
                    else self.workspace_root.parent
                )
                plan = initialize_project(
                    base, slug, tier, privacy_mode=privacy_mode, confirmed=True
                )
                created_path = plan.target
            else:
                # Staging initialization via canonical Web Plan Core initializer inside an isolated parent
                stage_base = self.workspace_root.parent / ".web-plan-init-stage"
                stage_base.mkdir(parents=True, exist_ok=True)
                try:
                    template_dest = stage_base / "02-project-template"
                    if template_dest.exists():
                        shutil.rmtree(template_dest)
                    shutil.copytree(self.repo_root / "02-project-template", template_dest)
                    shutil.copy2(self.repo_root / "VERSION", stage_base / "VERSION")
                    plan = initialize_project(
                        stage_base, slug, tier, privacy_mode=privacy_mode, confirmed=True
                    )
                    self.workspace_root.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(plan.target), str(target))
                    created_path = target
                    # Ensure N/A documents on the selected tier also have their own header synchronized with PROGRESS.md
                    self._sync_na_document_headers(created_path, tier)
                finally:
                    shutil.rmtree(stage_base, ignore_errors=True)
        except ProjectInitError as error:
            raise CoreAdapterError(str(error)) from error

        if created_path.is_dir():
            self._sync_na_document_headers(created_path, tier)

        return {
            "slug": slug,
            "tier": tier,
            "privacy_mode": privacy_mode,
            "framework_version": plan.framework_version,
            "root_path": str(created_path.resolve()),
            "file_count": plan.file_count,
        }

    def _sync_na_document_headers(self, project_root: Path, tier: str) -> None:
        """Align Markdown status header of tier-N/A documents to DILEWATI (TIDAK RELEVAN) matching PROGRESS.md."""
        requirements = TIER_MATRIX.get(tier, {})
        for number, req in requirements.items():
            if req != "N/A":
                continue
            doc_path = project_root / DOCUMENT_FILES[number]
            if not doc_path.is_file():
                continue
            text = doc_path.read_text(encoding="utf-8")
            updated = text.replace("- **Status:** `BELUM DIISI`", "- **Status:** `DILEWATI (TIDAK RELEVAN)`", 1)
            if updated != text:
                with doc_path.open("w", encoding="utf-8", newline="\n") as fh:
                    fh.write(updated)

    def read_metadata(self, project_path: Path) -> Optional[dict[str, Any]]:
        meta_path = project_path / ".web-plan.json"
        if not meta_path.is_file():
            return None
        try:
            return json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def validate(self, project_path: Path, stage: str = "handoff") -> dict[str, Any]:
        report = validate_project(project_path, framework_root=self.repo_root, stage=stage)
        return report.to_dict()

    def readiness(self, project_path: Path) -> dict[str, Any]:
        try:
            report = evaluate_readiness(project_path, framework_root=self.repo_root)
            return report.to_dict()
        except (IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def traceability(self, project_path: Path) -> dict[str, Any]:
        report = analyze_traceability(project_path)
        return report.to_dict()

    def impact(self, project_path: Path, source_id: str) -> dict[str, Any]:
        report = analyze_impact(project_path, source_id)
        return report.to_dict()

    def lifecycle(self, project_path: Path) -> dict[str, Any]:
        validation = validate_project(project_path, framework_root=self.repo_root, stage="draft")
        report = inspect_lifecycle(project_path, validation.tier)
        return report.to_dict()

    def review(self, project_path: Path) -> dict[str, Any]:
        try:
            report = build_change_review(project_path)
            return report.to_dict()
        except (IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def approval_status(self, project_path: Path) -> dict[str, Any]:
        try:
            state = get_approval_state(project_path)
            current = state.current or build_manifest(project_path)
            return {
                "project": safe_display_path(project_path.name),
                "approval_state": state.state,
                "message": state.message,
                "fingerprint": current.fingerprint,
                "file_count": len(current.files),
                "changes": {
                    "added": [safe_display_path(p) for p in state.changes.added],
                    "deleted": [safe_display_path(p) for p in state.changes.deleted],
                    "modified": [safe_display_path(p) for p in state.changes.modified],
                },
            }
        except (IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def approve_project(
        self, project_path: Path, expected_fingerprint: str, approved_by: str
    ) -> dict[str, Any]:
        try:
            manifest = write_approval(
                project_path,
                expected_fingerprint=expected_fingerprint,
                approved_by=approved_by,
            )
            return {
                "approved": True,
                "fingerprint": manifest.fingerprint,
                "file_count": len(manifest.files),
                "approved_by": approved_by,
            }
        except (IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def acknowledge_privacy_finding(
        self,
        project_path: Path,
        expected_fingerprint: str,
        finding_id: str,
        acknowledged_by: str,
    ) -> dict[str, Any]:
        try:
            acknowledge_finding(
                project_path,
                expected_fingerprint=expected_fingerprint,
                finding_id=finding_id,
                acknowledged_by=acknowledged_by,
            )
            return {"acknowledged": True, "finding_id": finding_id}
        except (IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def approve_conditional(
        self,
        project_path: Path,
        decision_id: str,
        expected_fingerprint: str,
        approved_by: str,
    ) -> dict[str, Any]:
        try:
            approve_conditional_declaration(
                project_path,
                decision_id=decision_id,
                expected_fingerprint=expected_fingerprint,
                approved_by=approved_by,
            )
            return {"approved": True, "decision_id": decision_id}
        except (IntegrityError, OSError, RuntimeError, ValueError) as error:
            raise CoreAdapterError(str(error)) from error

    def conditional_status(self, project_path: Path) -> dict[str, Any]:
        metadata = self.read_metadata(project_path)
        result = evaluate_conditional_requirement(project_path, metadata)
        return {
            "state": result.state,
            "api_required": result.api_required,
            "declaration": {
                "decision_id": result.declaration.decision_id,
                "document": result.declaration.document,
                "trigger": result.declaration.trigger,
                "state": result.declaration.state,
                "evidence": result.declaration.evidence,
                "reason": result.declaration.reason,
                "approval_status": result.declaration.approval_status,
                "approved_by": result.declaration.approved_by,
            }
            if result.declaration
            else None,
            "findings": [
                {"rule_id": f.rule_id, "severity": f.severity, "message": f.message, "path": f.path}
                for f in result.findings
            ],
        }

    def privacy_evidence(self, project_path: Path, declared_mode: Optional[str]) -> dict[str, Any]:
        ev = collect_privacy_evidence(project_path, declared_mode)
        return {
            "declared_mode": ev.declared_mode,
            "git_available": ev.git_available,
            "repository_found": ev.repository_found,
            "tracked_files": [safe_display_path(p) for p in ev.tracked_files],
            "remote_visibility": ev.remote_visibility,
            "findings": [
                {"rule_id": f.rule_id, "severity": f.severity, "message": f.message, "path": f.path}
                for f in ev.findings
            ],
        }

    def preview_handoff(self, project_path: Path, destination_path: Path) -> dict[str, Any]:
        try:
            plan = build_handoff_plan(project_path, destination_path)
            payload = plan.to_dict()
            payload["confirmation_phrase"] = handoff_confirmation_phrase(plan.destination.name)
            payload["full_destination"] = str(plan.destination)
            return payload
        except (HandoffError, IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def create_handoff_package(
        self, project_path: Path, destination_path: Path, confirmed: bool = False
    ) -> dict[str, Any]:
        if not confirmed:
            raise CoreAdapterError("Pembuatan handoff membutuhkan konfirmasi eksplisit.")
        try:
            plan = build_handoff_plan(project_path, destination_path)
            if plan.readiness.state != "READY":
                raise CoreAdapterError(
                    f"Handoff ditolak karena readiness proyek saat ini '{plan.readiness.state}', bukan 'READY'."
                )
            verification = create_handoff(plan, confirmed=True)
            result = verification.to_dict()
            result["destination"] = str(plan.destination)
            return result
        except (HandoffError, IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    def verify_handoff(
        self, handoff_path: Path, source_project: Optional[Path] = None
    ) -> dict[str, Any]:
        try:
            verification = verify_handoff_package(handoff_path, source_project=source_project)
            result = verification.to_dict()
            result["handoff_path"] = str(Path(handoff_path).resolve())
            return result
        except (HandoffError, IntegrityError, OSError, RuntimeError) as error:
            raise CoreAdapterError(str(error)) from error

    @staticmethod
    def tier_requirements(tier: str) -> dict[int, str]:
        return dict(TIER_MATRIX.get(tier, {}))

    @staticmethod
    def document_filenames() -> dict[int, str]:
        return dict(DOCUMENT_FILES)

    @staticmethod
    def valid_statuses() -> tuple[str, ...]:
        return DOCUMENT_STATUSES
