"""Project discovery, creation, overview, and document workspace routes."""

from __future__ import annotations

import difflib
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from ..core_adapter import CoreAdapterError
from ..document_engine import DocumentConflictError, DocumentPolicyError
from ..models import (
    ApproveDocumentRequest,
    ChangeTierRequest,
    CreateProjectRequest,
    RestoreSnapshotRequest,
    TierRecommendationRequest,
    UpdateDocumentRequest,
    UpdateProjectMetaRequest,
)
from ..security import StudioSecurityError, validate_project_slug
from ..session_manager import SessionNotFoundError
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("")
def list_projects(services: StudioServices = Depends(require_human_auth)) -> dict[str, Any]:
    # Also scan workspace_root for initialized Web Plan projects not yet indexed in SQLite
    workspace = services.config.workspace_root
    assert workspace is not None
    if workspace.is_dir():
        for child in sorted(workspace.iterdir(), key=lambda p: p.name.casefold()):
            if not child.is_dir() or child.is_symlink():
                continue
            meta = services.core.read_metadata(child)
            if not meta:
                continue
            try:
                slug = validate_project_slug(child.name)
            except StudioSecurityError:
                continue
            if not services.sessions.get_project_by_slug(slug):
                services.sessions.upsert_project(
                    slug=slug,
                    display_name=slug,
                    tier=meta.get("tier", "Standard"),
                    privacy_mode=(meta.get("privacy") or {}).get("mode", "local-only"),
                    root_path=str(child.resolve()),
                )

    projects = services.sessions.list_projects()
    enriched: list[dict[str, Any]] = []
    for proj in projects:
        if not Path(proj["root_path"]).is_dir():
            continue
        docs_info = services.docs.list_documents(proj["slug"])
        sessions_list = services.sessions.list_sessions_for_project(proj["id"])
        enriched.append(
            {
                **proj,
                "progress": docs_info["summary"],
                "latest_session": sessions_list[0] if sessions_list else None,
            }
        )
    return {
        "projects": enriched,
        "workspace_root": str(workspace),
    }


@router.post("/recommend-tier")
def recommend_tier(
    body: TierRecommendationRequest,
    services: StudioServices = Depends(require_human_auth),
) -> Any:
    return services.orchestrator.recommend_tier(body.idea_text)


@router.post("/init-preview")
def init_preview(
    body: CreateProjectRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        slug = validate_project_slug(body.slug)
        return services.core.preview_project_init(slug, body.tier, privacy_mode=body.privacy_mode)
    except (StudioSecurityError, CoreAdapterError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("")
def create_project(
    body: CreateProjectRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        slug = validate_project_slug(body.slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    expected_phrase = f"CREATE {slug}"
    if not body.confirmed or body.confirmation_phrase.strip() != expected_phrase:
        raise HTTPException(
            status_code=400,
            detail=f"Konfirmasi pembuatan proyek wajib diisi tepat: '{expected_phrase}'.",
        )

    try:
        created = services.core.create_project_workspace(
            slug, body.tier, privacy_mode=body.privacy_mode, confirmed=True
        )
    except CoreAdapterError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    project = services.sessions.upsert_project(
        slug=slug,
        display_name=body.display_name.strip(),
        tier=body.tier,
        privacy_mode=body.privacy_mode,
        root_path=created["root_path"],
        idea_summary=body.idea_summary.strip(),
    )

    # Record initial brief draft note if idea was provided without bypassing approval
    if body.idea_summary.strip():
        try:
            brief = services.docs.read_document(slug, "01-project-brief.md")
            updated_brief = brief["content"].replace(
                "Jawaban: ...",
                f"Jawaban: {body.idea_summary.strip()}",
                1,
            )
            services.docs.write_document(
                slug,
                "01-project-brief.md",
                updated_brief,
                actor="user",
                status="SEDANG DIBAHAS",
                base_sha256=brief["sha256"],
                summary="Ide awal dari pembuatan proyek",
                allow_human_approval=False,
            )
        except (DocumentPolicyError, DocumentConflictError, StudioSecurityError):
            pass

    session, agent_token = services.sessions.create_session(project["id"], mode="connect")
    return {
        "project": project,
        "session": session,
        "init": created,
    }


@router.get("/{slug}/overview")
def project_overview(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")

    project_root = Path(project["root_path"])
    docs_data = services.docs.list_documents(slug)
    decisions = services.sessions.list_decisions(project["id"])
    sessions_list = services.sessions.list_sessions_for_project(project["id"])
    try:
        readiness = services.core.readiness(project_root)
    except CoreAdapterError as error:
        readiness = {"state": "BLOCKED", "findings": [{"rule_id": "CORE-ERR", "severity": "BLOCKER", "message": str(error)}]}

    pending_decisions = [d for d in decisions if d["lifecycle_state"] in ("PROPOSED", "UNDER_REVIEW")]
    incomplete_docs = [
        d for d in docs_data["documents"]
        if d["requirement"] == "Required" and d["status"] != "DISETUJUI"
    ]
    completed_docs = [
        d for d in docs_data["documents"]
        if d["requirement"] == "Required" and d["status"] == "DISETUJUI"
    ]
    return {
        "project": project,
        "summary": docs_data["summary"],
        "completed_documents": completed_docs,
        "incomplete_documents": incomplete_docs,
        "pending_decisions": pending_decisions,
        "decisions": decisions,
        "readiness": readiness,
        "sessions": sessions_list,
    }


@router.get("/{slug}/documents")
def list_documents(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        return services.docs.list_documents(slug)
    except (StudioSecurityError, DocumentPolicyError) as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/{slug}/documents/{relative_path:path}")
def read_document(
    slug: str,
    relative_path: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        return services.docs.read_document(slug, relative_path)
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except DocumentPolicyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.put("/{slug}/documents/{relative_path:path}")
def update_document(
    slug: str,
    relative_path: str,
    body: UpdateDocumentRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        return services.docs.write_document(
            slug,
            relative_path,
            body.content,
            actor="user",
            status=body.status,
            base_sha256=body.base_sha256,
            summary=body.summary or "Diedit manual oleh pengguna",
            allow_human_approval=False,
        )
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except DocumentConflictError as error:
        raise HTTPException(
            status_code=409,
            detail={
                "message": str(error),
                "relative_path": error.relative_path,
                "expected_sha256": error.expected_sha256,
                "actual_sha256": error.actual_sha256,
                "disk_content": error.disk_content,
            },
        ) from error
    except DocumentPolicyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/{slug}/documents/{relative_path:path}/approve")
def approve_document(
    slug: str,
    relative_path: str,
    body: ApproveDocumentRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        return services.docs.approve_document_by_human(
            slug,
            relative_path,
            approved_by=body.approved_by,
            expected_sha256=body.expected_sha256,
        )
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except DocumentConflictError as error:
        raise HTTPException(
            status_code=409,
            detail={
                "message": str(error),
                "relative_path": error.relative_path,
                "expected_sha256": error.expected_sha256,
                "actual_sha256": error.actual_sha256,
                "disk_content": error.disk_content,
            },
        ) from error
    except DocumentPolicyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.patch("/{slug}")
def update_project_meta(
    slug: str,
    body: UpdateProjectMetaRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        project = services.sessions.update_project_meta(
            slug,
            display_name=body.display_name,
            idea_summary=body.idea_summary,
            status=body.status,
        )
        return {"project": project}
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/{slug}/snapshots/{snapshot_id}")
def read_document_snapshot(
    slug: str,
    snapshot_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")
    snap = services.sessions.get_document_snapshot_by_id(project["id"], snapshot_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot dokumen tidak ditemukan.")
    current_content = ""
    try:
        current = services.docs.read_document(slug, snap["relative_path"])
        current_content = current["content"]
    except (DocumentPolicyError, StudioSecurityError):
        pass
    diff_lines = list(
        difflib.unified_diff(
            current_content.splitlines(),
            snap["content"].splitlines(),
            fromfile=f"{snap['relative_path']} (saat ini)",
            tofile=f"{snap['relative_path']} (snapshot {snap['created_at']})",
            lineterm="",
        )
    )
    return {
        "snapshot": snap,
        "diff": "\n".join(diff_lines),
        "has_diff": len(diff_lines) > 0,
    }


@router.post("/{slug}/snapshots/{snapshot_id}/restore")
def restore_document_snapshot(
    slug: str,
    snapshot_id: str,
    body: RestoreSnapshotRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")
    snap = services.sessions.get_document_snapshot_by_id(project["id"], snapshot_id)
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot dokumen tidak ditemukan.")
    try:
        result = services.docs.write_document(
            slug,
            snap["relative_path"],
            snap["content"],
            actor="user",
            status="MENUNGGU PERSETUJUAN",
            base_sha256=body.base_sha256,
            summary=body.summary.strip() or f"Dipulihkan dari snapshot {snap['created_at']}",
            allow_human_approval=False,
        )
        return {"restored": True, "document": result, "snapshot_id": snapshot_id}
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except DocumentConflictError as error:
        raise HTTPException(
            status_code=409,
            detail={
                "message": str(error),
                "relative_path": error.relative_path,
                "expected_sha256": error.expected_sha256,
                "actual_sha256": error.actual_sha256,
                "disk_content": error.disk_content,
            },
        ) from error
    except DocumentPolicyError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/{slug}/tier/preview")
def preview_project_tier_change(
    slug: str,
    body: ChangeTierRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
        return services.docs.preview_tier_change(slug, body.new_tier)
    except (StudioSecurityError, DocumentPolicyError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/{slug}/tier")
def apply_project_tier_change(
    slug: str,
    body: ChangeTierRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    expected = f"CHANGE TIER {slug} {body.new_tier}"
    if not body.confirmed or body.confirmation_phrase.strip() != expected:
        raise HTTPException(
            status_code=400,
            detail=f"Konfirmasi perubahan skala paket wajib diisi persis: '{expected}'.",
        )
    try:
        return services.docs.apply_tier_change(slug, body.new_tier)
    except (StudioSecurityError, DocumentPolicyError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
