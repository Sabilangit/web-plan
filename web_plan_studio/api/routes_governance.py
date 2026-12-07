"""Core validation, readiness, traceability, review, governance, approval, and handoff routes."""

from __future__ import annotations

import html
import io
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, Response

from ..core_adapter import CoreAdapterError
from ..document_engine import DocumentPolicyError
from ..models import (
    AcknowledgeFindingRequest,
    ConditionalApproveRequest,
    CreateChangeRequestBody,
    DecisionReviewRequest,
    HandoffCreateRequest,
    HandoffPreviewRequest,
    HandoffVerifyRequest,
    ProjectApproveRequest,
    TransitionChangeRequestBody,
)
from ..security import (
    StudioSecurityError,
    safe_resolve_within,
    validate_handoff_folder_name,
    validate_project_slug,
)
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/projects/{slug}", tags=["governance"])


def _get_project(services: StudioServices, slug: str) -> tuple[dict[str, Any], Path]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")
    return project, Path(project["root_path"])


@router.get("/validate")
def validate(
    slug: str,
    stage: str = "handoff",
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    if stage not in ("draft", "handoff"):
        raise HTTPException(status_code=400, detail="Parameter stage harus 'draft' atau 'handoff'.")
    return services.core.validate(root, stage=stage)


@router.get("/readiness")
def readiness(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        report = services.core.readiness(root)
        approval = services.core.approval_status(root)
        conditional = services.core.conditional_status(root)
        return {**report, "approval_details": approval, "conditional": conditional}
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/traceability")
def traceability(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    return services.core.traceability(root)


@router.get("/lifecycle")
def lifecycle(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    return services.core.lifecycle(root)


@router.get("/review")
def review_changes(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    project, root = _get_project(services, slug)
    try:
        change_review = services.core.review(root)
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    decisions = services.sessions.list_decisions(project["id"])
    docs = services.docs.list_documents(slug)["documents"]
    assumptions: list[dict[str, Any]] = []
    for doc in docs:
        if doc["exists"]:
            full = services.docs.read_document(slug, doc["relative_path"])
            for item in full["classifications"]["assumed"] + full["classifications"]["proposed"]:
                assumptions.append({"relative_path": doc["relative_path"], **item})

    return {
        "change_review": change_review,
        "decisions": decisions,
        "assumptions": assumptions,
        "documents": docs,
        "conditional": services.core.conditional_status(root),
        "approval_details": services.core.approval_status(root),
    }


@router.post("/decisions/{decision_id}/review")
def review_decision(
    slug: str,
    decision_id: str,
    body: DecisionReviewRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    project, _ = _get_project(services, slug)
    dec = services.sessions.get_decision(decision_id)
    if not dec or dec["project_id"] != project["id"]:
        raise HTTPException(status_code=404, detail="Keputusan tidak ditemukan.")

    prev_state = dec["lifecycle_state"]
    if body.action == "approve":
        if prev_state == "APPROVED":
            return {"decision": dec, "already_approved": True}
        new_state = "APPROVED"
        info_status = "confirmed"
        approved_by = body.approved_by.strip() or "Pengguna"
        evidence = f"Disetujui oleh {approved_by} melalui Review & Approval"
    elif body.action == "reject":
        new_state = "REJECTED"
        info_status = "rejected"
        approved_by = None
        evidence = body.note.strip() or "Ditolak pengguna"
    else:
        # Request revision moves to UNDER_REVIEW if PROPOSED, or records note
        new_state = "UNDER_REVIEW" if prev_state == "PROPOSED" else prev_state
        info_status = "pending"
        approved_by = None
        evidence = body.note.strip() or "Pengguna meminta revisi"

    updated = services.sessions.update_decision_review(
        decision_id,
        lifecycle_state=new_state,
        info_status=info_status,
        approved_by=approved_by,
        approval_note=body.note.strip(),
    )

    # Sync valid transition to 15-decision-log.md only when state actually transitions cleanly
    lifecycle_sync = None
    if new_state != prev_state and prev_state in ("PROPOSED", "UNDER_REVIEW"):
        try:
            lifecycle_sync = services.docs.sync_decision_to_markdown(
                slug,
                decision_code=dec["decision_code"],
                topic=dec["topic"],
                proposal=dec["proposal"],
                rationale=body.note.strip() or dec["rationale"],
                affected_documents=dec["affected_documents"],
                impact=dec["impact"],
                from_state=prev_state,
                to_state=new_state,
                approval_evidence=evidence,
                approved_by=approved_by,
            )
        except DocumentPolicyError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    return {"decision": updated, "lifecycle_sync": lifecycle_sync}


@router.post("/approve")
def approve_project_fingerprint(
    slug: str,
    body: ProjectApproveRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        result = services.core.approve_project(
            root,
            expected_fingerprint=body.expected_fingerprint,
            approved_by=body.approved_by,
        )
        return result
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/acknowledge")
def acknowledge_privacy_finding(
    slug: str,
    body: AcknowledgeFindingRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        return services.core.acknowledge_privacy_finding(
            root,
            expected_fingerprint=body.expected_fingerprint,
            finding_id=body.finding_id,
            acknowledged_by=body.acknowledged_by,
        )
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/approve-conditional")
def approve_conditional(
    slug: str,
    body: ConditionalApproveRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        return services.core.approve_conditional(
            root,
            decision_id=body.decision_id,
            expected_fingerprint=body.expected_fingerprint,
            approved_by=body.approved_by,
        )
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/handoff/preview")
def preview_handoff(
    slug: str,
    body: HandoffPreviewRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        dest_name = validate_handoff_folder_name(body.destination_name)
        destination = (services.core.handoff_root / dest_name).resolve()
        return services.core.preview_handoff(root, destination)
    except (StudioSecurityError, CoreAdapterError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/handoff/create")
def create_handoff(
    slug: str,
    body: HandoffCreateRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        dest_name = validate_handoff_folder_name(body.destination_name)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    expected_phrase = f"CREATE HANDOFF {dest_name}"
    if not body.confirmed or body.confirmation_phrase.strip() != expected_phrase:
        raise HTTPException(
            status_code=400,
            detail=f"Konfirmasi pembuatan handoff harus persis '{expected_phrase}'.",
        )
    destination = (services.core.handoff_root / dest_name).resolve()
    try:
        return services.core.create_handoff_package(root, destination, confirmed=True)
    except CoreAdapterError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/handoff/verify")
def verify_handoff(
    slug: str,
    body: HandoffVerifyRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _, root = _get_project(services, slug)
    try:
        dest_name = validate_handoff_folder_name(body.destination_name)
        destination = (services.core.handoff_root / dest_name).resolve()
        return services.core.verify_handoff(
            destination, source_project=root if body.check_source else None
        )
    except (StudioSecurityError, CoreAdapterError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/handoff/download")
def download_handoff_zip(
    slug: str,
    destination_name: str = Query(...),
    services: StudioServices = Depends(require_human_auth),
) -> Response:
    _get_project(services, slug)
    try:
        dest_name = validate_handoff_folder_name(destination_name)
        destination = safe_resolve_within(services.core.handoff_root, dest_name)
        if not destination.is_dir():
            raise HTTPException(
                status_code=404,
                detail=f"Folder handoff '{dest_name}' belum dibuat. Buat paket handoff terlebih dahulu.",
            )
        # Only export verified handoff packages
        services.core.verify_handoff(destination, source_project=None)
    except HTTPException:
        raise
    except (StudioSecurityError, CoreAdapterError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(destination.rglob("*")):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(destination).as_posix()
            zf.write(path, arcname=f"{dest_name}/{rel}")

    return Response(
        content=buf.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{dest_name}.zip"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/handoff/kickoff-prompt")
def get_handoff_kickoff_prompt(
    slug: str,
    destination_name: str = Query(default=""),
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    project, root = _get_project(services, slug)
    dest_name = destination_name.strip() or f"{slug}-handoff"
    try:
        dest_name = validate_handoff_folder_name(dest_name)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    handoff_dir = services.core.handoff_root / dest_name
    handoff_exists = handoff_dir.is_dir()
    handoff_doc = root / "17-coding-handoff.md"
    has_handoff_doc = handoff_doc.is_file()

    prompt = (
        f"Halo! Saya sudah menyiapkan paket spesifikasi lengkap proyek **{project['display_name']}** "
        f"(Paket Tier `{project['tier']}`) menggunakan framework Web Plan.\n\n"
        f"Silakan baca dan ikuti dokumen master **`17-coding-handoff.md`** "
        f"(dan seluruh dokumen pendukung di dalam paket `{dest_name}/`) sebagai satu-satunya sumber kebenaran.\n\n"
        "Aturan kerja tahap coding:\n"
        "1. Mulai dengan membaca `17-coding-handoff.md` terlebih dahulu, lalu konfirmasi pemahaman arsitektur, "
        "ruang lingkup MUST vs NOT NOW, dan design system sebelum menulis kode.\n"
        "2. Jangan menambah fitur di luar ruang lingkup yang sudah disetujui dan jangan mengabaikan daftar anti-patterns.\n"
        "3. Bangun bertahap mengikuti roadmap & acceptance criteria (`14-acceptance-criteria.md`), "
        "serta verifikasi setiap tahap dengan test sebelum lanjut ke tahap berikutnya.\n"
        "4. Jika menemukan detail yang belum tertulis atau konflik antar dokumen, tanyakan ke saya dulu sebelum menebak."
    )
    return {
        "project": slug,
        "display_name": project["display_name"],
        "tier": project["tier"],
        "destination_name": dest_name,
        "handoff_exists": handoff_exists,
        "has_handoff_doc": has_handoff_doc,
        "prompt": prompt,
    }


@router.get("/changes")
def list_change_requests(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _get_project(services, slug)
    try:
        return services.docs.list_change_requests(slug)
    except (DocumentPolicyError, StudioSecurityError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/changes")
def create_change_request(
    slug: str,
    body: CreateChangeRequestBody,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _get_project(services, slug)
    try:
        return services.docs.create_change_request(
            slug,
            summary=body.summary,
            source_files=body.source_files,
            reason=body.reason,
            decision_id=body.decision_id,
        )
    except (DocumentPolicyError, StudioSecurityError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/changes/{change_id}/transition")
def transition_change_request(
    slug: str,
    change_id: str,
    body: TransitionChangeRequestBody,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    _get_project(services, slug)
    try:
        return services.docs.transition_change_request(
            slug,
            change_id,
            to_state=body.to_state,
            reason=body.reason,
            decision_id=body.decision_id,
        )
    except (DocumentPolicyError, StudioSecurityError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


def _render_simple_md_to_html(md: str) -> str:
    """Safe, dependency-free Markdown-to-HTML converter for printable stakeholder proposals."""
    out: list[str] = []
    in_code = False
    in_list = False
    for raw in md.splitlines():
        if raw.strip().startswith("```"):
            if in_list:
                out.append("</ul>")
                in_list = False
            if in_code:
                out.append("</code></pre>")
                in_code = False
            else:
                out.append("<pre><code>")
                in_code = True
            continue
        if in_code:
            out.append(html.escape(raw) + "\n")
            continue
        stripped = raw.strip()
        if not stripped:
            if in_list:
                out.append("</ul>")
                in_list = False
            continue
        if stripped.startswith("### "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h4>{html.escape(stripped[4:])}</h4>")
        elif stripped.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{html.escape(stripped[3:])}</h3>")
        elif stripped.startswith("# "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{html.escape(stripped[2:])}</h2>")
        elif stripped.startswith("- ") or stripped.startswith("* "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{html.escape(stripped[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{html.escape(stripped)}</p>")
    if in_list:
        out.append("</ul>")
    if in_code:
        out.append("</code></pre>")
    return "\n".join(out)


@router.get("/export/proposal")
def export_stakeholder_proposal(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> HTMLResponse:
    """Generate a self-contained printable HTML/PDF proposal for clients and stakeholders."""
    project, _ = _get_project(services, slug)
    docs_listing = services.docs.list_documents(slug)
    included_docs = [
        d
        for d in docs_listing["documents"]
        if d["exists"] and d["status"] != "DILEWATI (TIDAK RELEVAN)"
    ]
    toc_items: list[str] = []
    sections: list[str] = []
    for doc in included_docs:
        anchor = f"doc-{doc['number']:02d}"
        toc_items.append(
            f'<li><a href="#{anchor}">{html.escape(doc["title"])}</a> '
            f'<span class="pill">{html.escape(doc["status"])}</span></li>'
        )
        full = services.docs.read_document(slug, doc["relative_path"])
        body_html = _render_simple_md_to_html(full["content"])
        sections.append(
            f'<section id="{anchor}" class="doc-section">'
            f'<div class="doc-head"><span>{html.escape(doc["relative_path"])}</span>'
            f'<span class="pill">{html.escape(doc["status"])}</span></div>'
            f"{body_html}</section>"
        )

    title_safe = html.escape(project["display_name"])
    idea_safe = html.escape(project["idea_summary"] or "Ringkasan rencana website/aplikasi.")
    tier_safe = html.escape(project["tier"])
    html_doc = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Proposal Rencana — {title_safe}</title>
  <style>
    body {{ font-family: "Segoe UI", system-ui, -apple-system, sans-serif; color: #171715; background: #f7f5f0; margin: 0; padding: 28px 18px; line-height: 1.65; }}
    .sheet {{ max-width: 860px; margin: 0 auto; background: #fff; border: 1px solid #e4dfd4; border-radius: 14px; padding: 36px 40px; }}
    .toolbar {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; padding-bottom: 16px; border-bottom: 1px solid #e4dfd4; }}
    .btn-print {{ background: #0f6b63; color: #fff; border: none; border-radius: 8px; padding: 10px 18px; font-weight: 600; cursor: pointer; font-size: 14px; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; }}
    .meta {{ color: #66635c; font-size: 14px; margin-bottom: 20px; }}
    .toc {{ background: #f7f5f0; border-radius: 10px; padding: 16px 20px; margin-bottom: 28px; }}
    .toc ol {{ margin: 8px 0 0; padding-left: 20px; }}
    .toc li {{ margin-bottom: 6px; }}
    .toc a {{ color: #0f6b63; text-decoration: none; font-weight: 600; }}
    .pill {{ display: inline-block; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 999px; background: #eef8f6; color: #0f6b63; border: 1px solid #99d8cf; }}
    .doc-section {{ margin-top: 28px; padding-top: 20px; border-top: 1px solid #e4dfd4; page-break-inside: avoid; }}
    .doc-head {{ display: flex; justify-content: space-between; font-size: 12px; color: #66635c; margin-bottom: 8px; font-family: monospace; }}
    pre {{ background: #1e2421; color: #f5f5f0; padding: 12px 14px; border-radius: 8px; overflow-x: auto; font-size: 12px; }}
    @media print {{
      body {{ background: #fff; padding: 0; }}
      .sheet {{ border: none; padding: 0; max-width: none; }}
      .no-print {{ display: none !important; }}
      .doc-section {{ page-break-before: auto; }}
    }}
  </style>
</head>
<body>
  <article class="sheet">
    <div class="toolbar no-print">
      <strong>Web Plan Studio • Dokumen Presentasi Stakeholder</strong>
      <button class="btn-print" onclick="window.print()">Cetak / Simpan PDF</button>
    </div>
    <header>
      <h1>{title_safe}</h1>
      <div class="meta">Paket Perencanaan: <strong>{tier_safe}</strong> • {len(included_docs)} dokumen aktif</div>
      <p>{idea_safe}</p>
    </header>
    <nav class="toc">
      <strong>Daftar Isi Rencana</strong>
      <ol>{"".join(toc_items)}</ol>
    </nav>
    {"".join(sections)}
  </article>
</body>
</html>"""
    return HTMLResponse(
        content=html_doc,
        headers={
            "Content-Disposition": f'inline; filename="{slug}-proposal.html"',
            "X-Content-Type-Options": "nosniff",
        },
    )
