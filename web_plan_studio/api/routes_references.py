"""REST routes for uploading, browsing, previewing, and deleting visual references."""

from __future__ import annotations

from typing import Optional
from urllib.parse import unquote

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..references_manager import ReferenceScope
from ..security import StudioSecurityError
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/references", tags=["references"])


class ReferenceNoteRequest(BaseModel):
    liked: str = ""
    avoid: str = ""
    notes: str = ""
    project_slug: Optional[str] = None


@router.get("")
def list_references(
    scope: ReferenceScope = Query(default="global"),
    project_slug: Optional[str] = Query(default=None),
    services: StudioServices = Depends(require_human_auth),
) -> dict:
    try:
        return services.references.list_references(scope=scope, project_slug=project_slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/upload")
async def upload_reference(
    request: Request,
    scope: ReferenceScope = Query(default="global"),
    filename: str = Query(default=""),
    project_slug: Optional[str] = Query(default=None),
    label: Optional[str] = Query(default=None),
    services: StudioServices = Depends(require_human_auth),
) -> dict:
    header_filename = request.headers.get("x-reference-filename")
    raw_name = unquote(header_filename) if header_filename else filename
    header_label = request.headers.get("x-reference-label")
    custom_label = unquote(header_label) if header_label else label

    body = await request.body()
    if len(body) > services.config.max_upload_bytes:
        max_mb = services.config.max_upload_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"Ukuran file melebihi batas maksimum {max_mb} MB.",
        )

    try:
        item = services.references.save_reference(
            scope=scope,
            raw_filename=raw_name,
            content=body,
            project_slug=project_slug,
            custom_label=custom_label,
        )
        return {"item": item}
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/file/{scope}/{filename}")
def get_reference_file(
    scope: ReferenceScope,
    filename: str,
    project_slug: Optional[str] = Query(default=None),
    services: StudioServices = Depends(require_human_auth),
) -> FileResponse:
    try:
        target, mime_type = services.references.get_reference_file(
            scope=scope,
            filename=filename,
            project_slug=project_slug,
        )
        disposition = "inline" if mime_type.startswith("image/") else "attachment"
        return FileResponse(
            path=str(target),
            media_type=mime_type,
            headers={
                "Content-Disposition": f'{disposition}; filename="{target.name}"',
                "X-Content-Type-Options": "nosniff",
            },
        )
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.put("/file/{scope}/{filename}/note")
def save_reference_note(
    scope: ReferenceScope,
    filename: str,
    body: ReferenceNoteRequest,
    project_slug: Optional[str] = Query(default=None),
    services: StudioServices = Depends(require_human_auth),
) -> dict:
    try:
        return services.references.upsert_reference_note(
            scope=scope,
            filename=filename,
            liked=body.liked,
            avoid=body.avoid,
            notes=body.notes,
            project_slug=body.project_slug or project_slug,
        )
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.delete("/file/{scope}/{filename}")
def delete_reference_file(
    scope: ReferenceScope,
    filename: str,
    project_slug: Optional[str] = Query(default=None),
    services: StudioServices = Depends(require_human_auth),
) -> dict:
    try:
        return services.references.delete_reference(
            scope=scope,
            filename=filename,
            project_slug=project_slug,
        )
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
