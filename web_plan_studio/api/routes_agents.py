"""Agent registry detection, Connect Mode setup, and Launch Mode lifecycle routes."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from ..agents.registry import AgentNotFoundError
from ..models import AgentConnectPrepareRequest, AgentLaunchRequest, WriteMcpConfigRequest
from ..security import StudioSecurityError, redact_secrets, safe_resolve_within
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


@router.post("/mcp-config/write")
def write_workspace_mcp_config(
    body: WriteMcpConfigRequest,
    request: Request,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    """Preview or safely merge `web-plan-studio` into allowlisted `.mcp.json` or `.cursor/mcp.json`."""
    try:
        session = services.sessions.get_session(body.session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    rel_target = ".mcp.json" if body.target == "mcp_json" else ".cursor/mcp.json"
    try:
        target_path = safe_resolve_within(services.config.repo_root, rel_target)
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error

    agent_token = services.sessions.rotate_agent_token(body.session_id)
    server_url = services.server_url(request)
    adapter = services.registry.get("mcp_generic")
    setup = adapter.connect(
        {
            "server_url": server_url,
            "session_id": body.session_id,
            "agent_token": agent_token,
            "repo_root": str(services.config.repo_root),
            "client_name": body.target,
        }
    )
    server_entry = json.loads(
        setup["mcp_http_config_json"] if body.transport == "http" else setup["mcp_stdio_config_json"]
    )["mcpServers"]["web-plan-studio"]

    existing_data: dict[str, Any] = {}
    if target_path.is_file():
        try:
            loaded = json.loads(target_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_data = loaded
        except (OSError, ValueError):
            existing_data = {}

    merged = dict(existing_data)
    servers = dict(merged.get("mcpServers") or {}) if isinstance(merged.get("mcpServers"), dict) else {}
    servers["web-plan-studio"] = server_entry
    merged["mcpServers"] = servers
    rendered = json.dumps(merged, ensure_ascii=False, indent=2) + "\n"

    if not body.confirmed:
        # Redact live token in preview output so preview doesn't leak secret needlessly
        redacted_preview = rendered.replace(agent_token, "<SESSION_AGENT_TOKEN>")
        return {
            "written": False,
            "target": rel_target,
            "existed": target_path.is_file(),
            "preview_json": redacted_preview,
        }

    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            prefix=".mcp-",
            suffix=".tmp",
            dir=str(target_path.parent),
            delete=False,
        ) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write(rendered)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(str(tmp_path), str(target_path))
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass

    services.sessions.update_session(
        body.session_id, mode="connect", agent_id=session.get("agent_id") or "mcp_generic", status="waiting_agent"
    )
    return {
        "written": True,
        "target": rel_target,
        "transport": body.transport,
        "kickoff_prompt": setup["kickoff_prompt"],
    }


@router.get("/mcp-logs/{session_id}")
def get_mcp_logs(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    events = services.sessions.list_events(session_id, after_id=0)
    calls = [
        {
            "id": ev["id"],
            "tool": str((ev.get("payload") or {}).get("tool", "")),
            "ok": bool((ev.get("payload") or {}).get("ok", True)),
            "duration_ms": int((ev.get("payload") or {}).get("duration_ms", 0)),
            "transport": str((ev.get("payload") or {}).get("transport", "mcp")),
            "error": (ev.get("payload") or {}).get("error"),
            "created_at": ev["created_at"],
        }
        for ev in events
        if ev.get("event_type") == "mcp.tool_call"
    ][-30:]
    return {
        "session_id": session_id,
        "session_status": session["status"],
        "connection": services.sessions.get_latest_connection(session_id),
        "calls": list(reversed(calls)),
    }


@router.post("/test-bridge/{session_id}")
def test_bridge_diagnostics(
    session_id: str,
    request: Request,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    has_token = bool(services.sessions.get_session_token_hash(session_id))
    conn = services.sessions.get_latest_connection(session_id)
    endpoint = f"{services.server_url(request)}/api/bridge/mcp"
    return {
        "ok": has_token and session["status"] != "stopped",
        "endpoint": endpoint,
        "session_status": session["status"],
        "token_configured": has_token,
        "tool_count": 10,
        "connection_status": conn["status"] if conn else "not_connected",
        "last_heartbeat_at": conn["last_heartbeat_at"] if conn else None,
        "message": (
            "Bridge MCP lokal aktif dan siap menerima koneksi agent."
            if has_token and session["status"] != "stopped"
            else "Sesi sedang dihentikan atau token belum dibuat; klik Buat Konfigurasi Koneksi."
        ),
    }
