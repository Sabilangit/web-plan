"""FastAPI application factory with localhost security middleware, lifespan cleanup, and SPA serving."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .. import __version__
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
from ..security import (
    generate_token,
    is_allowed_host_header,
    is_allowed_origin,
    validate_bind_host,
)
from ..session_manager import SessionManager
from .deps import StudioServices
from .routes_agents import router as agents_router
from .routes_bridge import router as bridge_router
from .routes_global_context import router as global_context_router
from .routes_governance import router as governance_router
from .routes_projects import router as projects_router
from .routes_references import router as references_router
from .routes_sessions import router as sessions_router
from .routes_system import router as system_router


def create_app(
    config: Optional[StudioConfig] = None,
    *,
    studio_token: Optional[str] = None,
) -> FastAPI:
    cfg = config or StudioConfig.from_env()
    validate_bind_host(cfg.host, allow_lan=cfg.allow_lan, i_understand_lan_risk=cfg.i_understand_lan_risk)
    cfg.ensure_runtime_dirs()

    db = StudioDatabase(cfg.db_path)
    core = CoreAdapter(cfg.repo_root, cfg.workspace_root, cfg.handoff_root)
    sessions = SessionManager(db)
    docs = DocumentEngine(core, sessions)
    assert cfg.references_root is not None
    assert cfg.workspace_root is not None
    assert cfg.global_context_root is not None
    references = ReferencesManager(
        cfg.references_root,
        cfg.workspace_root,
        db=db,
        max_upload_bytes=cfg.max_upload_bytes,
    )
    global_context = GlobalContextManager(cfg.global_context_root)
    orchestrator = InterviewOrchestrator(
        cfg.repo_root,
        core,
        sessions,
        docs,
        references=references,
        global_context_root=cfg.global_context_root,
    )
    tools = AgentToolService(
        core=core,
        sessions=sessions,
        docs=docs,
        orchestrator=orchestrator,
        question_timeout_seconds=cfg.question_timeout_seconds,
    )
    mcp = McpServerHandler(tools)
    registry = AgentRegistry(cfg, sessions)
    token = studio_token or generate_token(32)

    services = StudioServices(
        config=cfg,
        db=db,
        core=core,
        sessions=sessions,
        docs=docs,
        references=references,
        global_context=global_context,
        orchestrator=orchestrator,
        tools=tools,
        mcp=mcp,
        registry=registry,
        studio_token=token,
        cookie_secret=generate_token(32),
        csrf_tokens={},
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
            registry.close_all()

    app = FastAPI(
        title="Web Plan Studio API",
        version=__version__,
        docs_url="/api/docs" if cfg.dev_mode else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.services = services

    dev_origins = ("http://127.0.0.1:5173", "http://localhost:5173") if cfg.dev_mode else ()

    @app.middleware("http")
    async def local_security_middleware(request: Request, call_next):
        host_header = request.headers.get("host")
        if not is_allowed_host_header(host_header, bound_host=cfg.host, allow_lan=cfg.allow_lan):
            return JSONResponse(
                status_code=403,
                content={"detail": "Host header ditolak oleh kebijakan keamanan localhost."},
            )

        origin = request.headers.get("origin")
        if origin and not is_allowed_origin(
            origin, server_port=cfg.port, allow_lan=cfg.allow_lan, dev_origins=dev_origins
        ):
            return JSONResponse(
                status_code=403,
                content={"detail": "Origin lintas domain ditolak oleh kebijakan keamanan localhost."},
            )

        content_length = request.headers.get("content-length")
        size_limit = (
            cfg.max_upload_bytes
            if request.url.path == "/api/references/upload"
            else cfg.max_request_bytes
        )
        if content_length and content_length.isdigit() and int(content_length) > size_limit:
            return JSONResponse(
                status_code=413,
                content={"detail": "Ukuran request melebihi batas maksimum yang diizinkan."},
            )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = (
            "no-store" if request.url.path.startswith("/api/") else response.headers.get("Cache-Control", "no-cache")
        )
        return response

    app.include_router(system_router)
    app.include_router(global_context_router)
    app.include_router(projects_router)
    app.include_router(references_router)
    app.include_router(sessions_router)
    app.include_router(agents_router)
    app.include_router(bridge_router)
    app.include_router(governance_router)

    static_dir = cfg.static_dir
    assets_dir = static_dir / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    index_html = static_dir / "index.html"

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Endpoint API tidak ditemukan."})
        if static_dir.is_dir():
            candidate = (static_dir / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and static_dir in candidate.parents
                and not candidate.is_symlink()
            ):
                return FileResponse(str(candidate))
        if index_html.is_file():
            return FileResponse(str(index_html))
        return JSONResponse(
            status_code=503,
            content={
                "detail": (
                    "Frontend production build belum ditemukan di web_plan_studio/static/. "
                    "Jalankan build frontend atau mode --dev."
                )
            },
        )

    return app
