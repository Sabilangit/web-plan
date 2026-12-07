"""REST routes for reading and updating `00-global-context/` preferences from Studio UI."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..security import StudioSecurityError
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/global-context", tags=["global-context"])


class GlobalContextCheckboxUpdate(BaseModel):
    line: int
    checked: bool
    other_value: str = ""


class GlobalContextFieldUpdate(BaseModel):
    line: int
    value: str = ""


class GlobalContextSaveRequest(BaseModel):
    checkboxes: Optional[list[GlobalContextCheckboxUpdate]] = None
    fields: Optional[list[GlobalContextFieldUpdate]] = None
    raw_content: Optional[str] = None
    mark_configured: bool = Field(default=True)


@router.get("")
def list_global_context(
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    structured = services.global_context.list_all()
    legacy = services.orchestrator.read_global_context()
    return {**legacy, **structured}


@router.put("/{filename}")
def save_global_context_file(
    filename: str,
    body: GlobalContextSaveRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        updated = services.global_context.update_file(
            filename,
            checkboxes=[c.model_dump() for c in body.checkboxes] if body.checkboxes is not None else None,
            fields=[f.model_dump() for f in body.fields] if body.fields is not None else None,
            raw_content=body.raw_content,
            mark_configured=body.mark_configured,
        )
        return {"item": updated}
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
