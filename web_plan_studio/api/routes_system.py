"""System, authentication bootstrap, and global context routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .. import __version__
from ..models import BootstrapRequest
from ..security import verify_token
from .deps import StudioServices, get_services, require_human_auth

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health(request: Request) -> dict[str, object]:
    services = get_services(request)
    return {
        "status": "ok",
        "service": "web-plan-studio",
        "version": __version__,
        "host": services.config.host,
        "port": services.config.port,
        "schema_version": services.db.current_schema_version(),
    }


@router.post("/auth/bootstrap")
def bootstrap_session(
    body: BootstrapRequest,
    request: Request,
    response: Response,
) -> dict[str, object]:
    services = get_services(request)
    if not verify_token(body.token, services.studio_token):
        raise HTTPException(status_code=401, detail="Bootstrap token tidak valid.")
    cookie_val, csrf_token = services.issue_browser_session()
    response.set_cookie(
        key="wps_session",
        value=cookie_val,
        httponly=True,
        samesite="strict",
        path="/",
    )
    return {
        "authenticated": True,
        "csrf_token": csrf_token,
    }


@router.get("/auth/session")
def check_auth_session(request: Request) -> dict[str, object]:
    services = get_services(request)
    cookie_val = request.cookies.get("wps_session")
    if cookie_val and cookie_val in services.csrf_tokens:
        return {
            "authenticated": True,
            "csrf_token": services.csrf_tokens[cookie_val],
        }
    return {"authenticated": False, "csrf_token": None}


@router.get("/system/info")
def system_info(services: StudioServices = Depends(require_human_auth)) -> dict[str, object]:
    agents = services.registry.detect_all()
    return {
        "version": __version__,
        "repo_root": str(services.config.repo_root),
        "workspace_root": str(services.config.workspace_root),
        "handoff_root": str(services.config.handoff_root),
        "host": services.config.host,
        "port": services.config.port,
        "dev_mode": services.config.dev_mode,
        "test_agent_enabled": services.config.enable_test_agent,
        "agents": agents,
    }


@router.get("/global-context")
def get_global_context(services: StudioServices = Depends(require_human_auth)) -> dict[str, object]:
    return services.orchestrator.read_global_context()
