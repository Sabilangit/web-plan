"""FastAPI dependency container and authentication/CSRF/bridge guards."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException, Request

from ..agent_tools import AgentToolService
from ..agents.registry import AgentRegistry
from ..config import StudioConfig
from ..core_adapter import CoreAdapter
from ..database import StudioDatabase
from ..document_engine import DocumentEngine
from ..global_context_manager import GlobalContextManager
from ..mcp_server import McpServerHandler
from ..orchestrator import InterviewOrchestrator
from ..references_manager import ReferencesManager
from ..security import generate_token, verify_token, verify_token_hash
from ..session_manager import SessionManager, SessionNotFoundError


@dataclass
class StudioServices:
    config: StudioConfig
    db: StudioDatabase
    core: CoreAdapter
    sessions: SessionManager
    docs: DocumentEngine
    references: ReferencesManager
    global_context: GlobalContextManager
    orchestrator: InterviewOrchestrator
    tools: AgentToolService
    mcp: McpServerHandler
    registry: AgentRegistry
    studio_token: str
    cookie_secret: str
    csrf_tokens: dict[str, str]  # session_cookie -> csrf_token

    def server_url(self, request: Request) -> str:
        host = request.headers.get("host") or f"{self.config.host}:{self.config.port}"
        scheme = request.url.scheme or "http"
        return f"{scheme}://{host}"

    def issue_browser_session(self) -> tuple[str, str]:
        cookie_val = generate_token(32)
        csrf_val = generate_token(24)
        self.csrf_tokens[cookie_val] = csrf_val
        return cookie_val, csrf_val


def get_services(request: Request) -> StudioServices:
    return request.app.state.services


def require_human_auth(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> StudioServices:
    """Require either valid studio Bearer token OR authenticated browser cookie + CSRF on mutations."""
    services = get_services(request)

    if authorization and authorization.startswith("Bearer "):
        token = authorization[len("Bearer ") :].strip()
        if verify_token(token, services.studio_token):
            return services
        raise HTTPException(status_code=401, detail="Token Studio tidak valid.")

    cookie_val = request.cookies.get("wps_session")
    if not cookie_val or cookie_val not in services.csrf_tokens:
        raise HTTPException(
            status_code=401,
            detail="Sesi browser belum terautentikasi. Buka Studio melalui URL bootstrap dari terminal.",
        )

    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        expected_csrf = services.csrf_tokens.get(cookie_val)
        if not verify_token(x_csrf_token, expected_csrf):
            raise HTTPException(status_code=403, detail="CSRF token tidak cocok atau tidak ada.")

    return services


def require_agent_auth(
    request: Request,
    authorization: Optional[str] = Header(default=None),
    x_webplan_session: Optional[str] = Header(default=None, alias="X-WebPlan-Session"),
    session_query: Optional[str] = None,
) -> tuple[StudioServices, str]:
    """Authenticate an agent bridge call strictly scoped to a single session_id."""
    services = get_services(request)
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization Bearer token agent wajib diisi.")
    agent_token = authorization[len("Bearer ") :].strip()

    session_id = x_webplan_session or session_query or request.query_params.get("session_id")
    if not session_id:
        raise HTTPException(status_code=400, detail="Header X-WebPlan-Session atau query session_id wajib diisi.")

    try:
        services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    expected_hash = services.sessions.get_session_token_hash(session_id)
    if not verify_token_hash(agent_token, expected_hash):
        raise HTTPException(
            status_code=403,
            detail="Token agent tidak valid untuk sesi ini (isolasi antar sesi ditegakkan).",
        )
    return services, session_id
