"""MCP JSON-RPC 2.0 Server (Streamable HTTP handler + stdio bridge)."""

from __future__ import annotations

import json
import os
import sys
from typing import Any, Optional

import httpx

from . import __version__
from .agent_tools import TOOL_SCHEMAS, AgentToolService, ToolExecutionError


MCP_PROTOCOL_VERSION = "2025-03-26"


class McpServerHandler:
    """In-process MCP JSON-RPC 2.0 dispatcher backed by AgentToolService."""

    def __init__(self, tool_service: AgentToolService) -> None:
        self.tool_service = tool_service

    async def handle_message(
        self, session_id: str, payload: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        msg_id = payload.get("id")
        method = payload.get("method")
        params = payload.get("params") or {}

        if not isinstance(method, str):
            return self._error(msg_id, -32600, "Invalid Request: missing method")

        # Notifications (no id) require no JSON-RPC response body
        if msg_id is None and method.startswith("notifications/"):
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": "web-plan-studio",
                        "version": __version__,
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {}}

        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"tools": TOOL_SCHEMAS},
            }

        if method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments") or {}
            if not isinstance(tool_name, str):
                return self._error(msg_id, -32602, "Invalid params: tool name required")
            try:
                result = await self.tool_service.call_tool(session_id, tool_name, arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(result, ensure_ascii=False, indent=2),
                            }
                        ],
                        "structuredContent": result,
                        "isError": False,
                    },
                }
            except ToolExecutionError as error:
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": {
                        "content": [{"type": "text", "text": str(error)}],
                        "isError": True,
                    },
                }

        return self._error(msg_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _error(msg_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {"code": code, "message": message},
        }


def run_stdio_mcp_bridge(
    server_url: str, session_id: str, agent_token: Optional[str] = None
) -> int:
    """Stdio MCP server process that proxies JSON-RPC 2.0 over authenticated localhost HTTP."""
    token = agent_token or os.environ.get("WEB_PLAN_AGENT_TOKEN", "")
    if not token:
        sys.stderr.write("WEB_PLAN_AGENT_TOKEN is required for mcp-server stdio bridge.\n")
        return 2

    base = server_url.rstrip("/")
    endpoint = f"{base}/api/bridge/mcp"
    headers = {
        "Authorization": f"Bearer {token}",
        "X-WebPlan-Session": session_id,
        "Content-Type": "application/json",
    }

    # Notify Studio that stdio bridge attached
    with httpx.Client(timeout=httpx.Timeout(1860.0, connect=10.0)) as client:
        try:
            client.post(
                f"{base}/api/bridge/handshake",
                headers=headers,
                json={
                    "agent_id": os.environ.get("WEB_PLAN_AGENT_ID", "mcp_stdio"),
                    "client_name": "mcp-stdio-bridge",
                    "client_version": __version__,
                    "transport": "stdio",
                },
            )
        except httpx.HTTPError:
            pass

        while True:
            line = sys.stdin.readline()
            if not line:
                break
            stripped = line.strip()
            if not stripped:
                continue
            try:
                msg = json.loads(stripped)
            except json.JSONDecodeError as error:
                err = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {error}"},
                }
                sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                continue

            try:
                resp = client.post(endpoint, headers=headers, json=msg)
                if resp.status_code == 204 or not resp.text.strip():
                    continue
                if resp.status_code >= 400:
                    err = {
                        "jsonrpc": "2.0",
                        "id": msg.get("id"),
                        "error": {
                            "code": -32000,
                            "message": f"Bridge HTTP {resp.status_code}: {resp.text[:300]}",
                        },
                    }
                    sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                    sys.stdout.flush()
                    continue
                sys.stdout.write(resp.text.strip() + "\n")
                sys.stdout.flush()
            except httpx.HTTPError as error:
                if msg.get("id") is not None:
                    err = {
                        "jsonrpc": "2.0",
                        "id": msg.get("id"),
                        "error": {"code": -32001, "message": f"Studio bridge error: {error}"},
                    }
                    sys.stdout.write(json.dumps(err, ensure_ascii=False) + "\n")
                    sys.stdout.flush()
    return 0
