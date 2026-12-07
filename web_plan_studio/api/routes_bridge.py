"""Agent Bridge endpoints: Streamable MCP HTTP endpoint, handshake, heartbeat, and REST tool calls."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from ..agent_tools import ToolExecutionError
from ..models import BridgeHandshakeRequest
from .deps import StudioServices, require_agent_auth

router = APIRouter(prefix="/api/bridge", tags=["bridge"])


@router.post("/handshake")
def bridge_handshake(
    body: BridgeHandshakeRequest,
    auth: tuple[StudioServices, str] = Depends(require_agent_auth),
) -> dict[str, Any]:
    services, session_id = auth
    session = services.sessions.get_session(session_id)
    conn = services.sessions.upsert_agent_connection(
        session_id,
        body.agent_id,
        "launch" if session["mode"] == "launch" else "connect",
        "connected",
        body.transport,
        {"client_name": body.client_name, "client_version": body.client_version},
    )
    if session["status"] == "waiting_agent":
        services.sessions.update_session(session_id, status="active", agent_id=body.agent_id)
    return {"connected": True, "session_id": session_id, "connection": conn}


@router.post("/heartbeat")
def bridge_heartbeat(
    auth: tuple[StudioServices, str] = Depends(require_agent_auth),
) -> dict[str, Any]:
    services, session_id = auth
    session = services.sessions.get_session(session_id)
    latest = services.sessions.get_latest_connection(session_id)
    agent_id = latest["agent_id"] if latest else (session.get("agent_id") or "mcp_generic")
    transport = latest["transport"] if latest else "http"
    mode = latest["mode"] if latest else ("launch" if session["mode"] == "launch" else "connect")
    conn = services.sessions.upsert_agent_connection(
        session_id, agent_id, mode, "connected", transport, latest["capabilities"] if latest else {}
    )
    return {"ok": True, "session_status": session["status"], "connection": conn}


@router.post("/mcp")
async def bridge_mcp_rpc(
    request: Request,
    auth: tuple[StudioServices, str] = Depends(require_agent_auth),
) -> Response:
    services, session_id = auth
    try:
        payload = await request.json()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Payload JSON-RPC tidak valid.") from error
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Payload JSON-RPC harus berupa objek.")

    # Auto-record active connection on initialize
    if payload.get("method") == "initialize":
        client_info = (payload.get("params") or {}).get("clientInfo") or {}
        session = services.sessions.get_session(session_id)
        services.sessions.upsert_agent_connection(
            session_id,
            session.get("agent_id") or "mcp_generic",
            "launch" if session["mode"] == "launch" else "connect",
            "connected",
            "mcp-http",
            client_info if isinstance(client_info, dict) else {},
        )
        if session["status"] == "waiting_agent":
            services.sessions.update_session(session_id, status="active")

    started = time.perf_counter()
    resp = await services.mcp.handle_message(session_id, payload)
    if payload.get("method") == "tools/call":
        duration_ms = int((time.perf_counter() - started) * 1000)
        tool_name = str((payload.get("params") or {}).get("name") or "unknown")
        is_err = bool(isinstance(resp, dict) and ((resp.get("result") or {}).get("isError") or resp.get("error")))
        services.sessions.append_event(
            session_id,
            "mcp.tool_call",
            "agent",
            {
                "tool": tool_name,
                "ok": not is_err,
                "duration_ms": duration_ms,
                "transport": "mcp-rpc",
            },
        )
    if resp is None:
        return Response(status_code=204)
    import json

    return Response(
        content=json.dumps(resp, ensure_ascii=False),
        media_type="application/json",
    )


@router.post("/tools/{tool_name}")
async def bridge_direct_tool(
    tool_name: str,
    request: Request,
    auth: tuple[StudioServices, str] = Depends(require_agent_auth),
) -> dict[str, Any]:
    services, session_id = auth
    try:
        args = await request.json()
    except ValueError as error:
        raise HTTPException(status_code=400, detail="Body JSON tidak valid.") from error
    if not isinstance(args, dict):
        raise HTTPException(status_code=400, detail="Argumen tool harus berupa objek JSON.")
    started = time.perf_counter()
    try:
        result = await services.tools.call_tool(session_id, tool_name, args)
        duration_ms = int((time.perf_counter() - started) * 1000)
        services.sessions.append_event(
            session_id,
            "mcp.tool_call",
            "agent",
            {"tool": tool_name, "ok": True, "duration_ms": duration_ms, "transport": "rest"},
        )
        return {"ok": True, "tool": tool_name, "result": result}
    except ToolExecutionError as error:
        duration_ms = int((time.perf_counter() - started) * 1000)
        services.sessions.append_event(
            session_id,
            "mcp.tool_call",
            "agent",
            {
                "tool": tool_name,
                "ok": False,
                "duration_ms": duration_ms,
                "transport": "rest",
                "error": str(error)[:200],
            },
        )
        raise HTTPException(status_code=400, detail=str(error)) from error
