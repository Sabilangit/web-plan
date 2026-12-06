"""Agent registry detection, Connect Mode setup, and Launch Mode lifecycle routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from ..agents.registry import AgentNotFoundError
from ..models import AgentConnectPrepareRequest, AgentLaunchRequest
from ..security import StudioSecurityError, redact_secrets
from ..session_manager import SessionNotFoundError
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("")
def list_agents(services: StudioServices = Depends(require_human_auth)) -> dict[str, Any]:
    return {"agents": services.registry.detect_all()}


@router.post("/connect")
def prepare_connect(
    body: AgentConnectPrepareRequest,
    request: Request,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.get_session(body.session_id)
        adapter = services.registry.get(body.agent_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except AgentNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    caps = adapter.capabilities()
    if not caps.supports_connect:
        raise HTTPException(status_code=400, detail=f"Agent '{body.agent_id}' tidak mendukung Connect Mode.")

    agent_token = services.sessions.rotate_agent_token(body.session_id)
    services.sessions.update_session(
        body.session_id, mode="connect", agent_id=body.agent_id, status="waiting_agent"
    )
    services.sessions.upsert_agent_connection(
        body.session_id,
        body.agent_id,
        "connect",
        "pending",
        "mcp-http-and-stdio",
        caps.to_dict(),
    )

    system_prompt = services.orchestrator.build_agent_system_prompt(body.session_id)
    payload = adapter.connect(
        {
            "server_url": services.server_url(request),
            "session_id": body.session_id,
            "agent_token": agent_token,
            "repo_root": str(services.config.repo_root),
            "client_name": body.client_name or body.agent_id,
            "system_prompt": system_prompt,
        }
    )
    return {
        "session_id": body.session_id,
        "connection": services.sessions.get_latest_connection(body.session_id),
        "setup": payload,
    }


@router.post("/launch")
def launch_agent(
    body: AgentLaunchRequest,
    request: Request,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    if not body.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Menjalankan agent CLI membutuhkan konfirmasi eksplisit Anda.",
        )
    try:
        session = services.sessions.get_session(body.session_id)
        adapter = services.registry.get(body.agent_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except AgentNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    caps = adapter.capabilities()
    if not caps.supports_launch:
        raise HTTPException(
            status_code=400,
            detail=f"Agent '{body.agent_id}' tidak mendukung Launch Mode otomatis. Gunakan Connect Mode.",
        )

    project = services.sessions.get_project_by_id(session["project_id"])
    assert project is not None
    workspace = Path(project["root_path"]).resolve()
    agent_token = services.sessions.rotate_agent_token(body.session_id)
    services.sessions.update_session(
        body.session_id, mode="launch", agent_id=body.agent_id, status="active"
    )
    system_prompt = services.orchestrator.build_agent_system_prompt(body.session_id)

    try:
        launch_result = adapter.launch(
            workspace,
            {
                "server_url": services.server_url(request),
                "session_id": body.session_id,
                "agent_token": agent_token,
                "repo_root": str(services.config.repo_root),
                "system_prompt": system_prompt,
                "initial_prompt": body.initial_prompt,
            },
        )
    except (StudioSecurityError, NotImplementedError, OSError) as error:
        safe_msg = redact_secrets(str(error), (agent_token, services.studio_token))
        services.sessions.upsert_agent_connection(
            body.session_id,
            body.agent_id,
            "launch",
            "error",
            "subprocess",
            caps.to_dict(),
            last_error=safe_msg,
        )
        raise HTTPException(status_code=400, detail=safe_msg) from error

    return {
        "session_id": body.session_id,
        "launch": launch_result,
        "connection": services.sessions.get_latest_connection(body.session_id),
    }


@router.post("/{agent_id}/interrupt/{session_id}")
def interrupt_agent(
    agent_id: str,
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        services.sessions.get_session(session_id)
        adapter = services.registry.get(agent_id)
    except (SessionNotFoundError, AgentNotFoundError) as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    result = adapter.interrupt(session_id)
    return result
