"""System, authentication bootstrap, and global context routes."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from .. import __version__
from ..models import BootstrapRequest
from ..security import StudioSecurityError, safe_resolve_within, validate_project_slug, verify_token
from .deps import StudioServices, get_services, require_human_auth

router = APIRouter(prefix="/api", tags=["system"])

_GLOSSARY_LINE_RE = re.compile(r"^\s*-\s+\*\*(.+?):\*\*\s*(.+)$")

_STUDIO_EXTRA_GLOSSARY: list[dict[str, str]] = [
    {
        "term": "MCP (Model Context Protocol)",
        "definition": "Jalur komunikasi standar yang menghubungkan AI IDE/CLI Anda (seperti Antigravity, Cursor, atau Claude Code) ke Web Plan Studio secara aman di komputer lokal.",
    },
    {
        "term": "Fingerprint (Sidik Jari Dokumen)",
        "definition": "Kode unik SHA-256 yang mewakili seluruh isi dokumen proyek saat Anda menyetujuinya. Jika ada file berubah, sidik jari ikut berubah agar persetujuan lama tidak berlaku diam-diam.",
    },
    {
        "term": "Traceability (Keterlacakan)",
        "definition": "Peta hubungan antara Tujuan Proyek, Fitur, Halaman, dan Kriteria Uji agar tidak ada fitur penting yang terlupa saat coding.",
    },
    {
        "term": "Snapshot",
        "definition": "Salinan riwayat versi dokumen setiap kali Anda atau AI menyimpan perubahan, sehingga Anda bisa melihat perbedaan (diff) atau memulihkan versi sebelumnya kapan saja.",
    },
]

_EXAMPLE_METADATA: dict[str, dict[str, str]] = {
    "kopi-senja": {
        "display_name": "Kopi Senja",
        "tier": "Lite",
        "summary": "Website profil kedai kopi lokal dengan katalog menu, jam buka, dan tombol pesan WhatsApp (8 dokumen inti).",
    },
    "kelaskita": {
        "display_name": "KelasKita",
        "tier": "Standard",
        "summary": "Aplikasi web manajemen kelas & tugas dengan login pengguna, dashboard, dan skema database (16 dokumen).",
    },
    "belilokal": {
        "display_name": "BeliLokal",
        "tier": "Full",
        "summary": "Platform e-commerce multi-role dengan checkout, webhook pembayaran, API, dan keamanan ketat (17 dokumen lengkap).",
    },
}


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


@router.get("/glossary")
def get_glossary(services: StudioServices = Depends(require_human_auth)) -> dict[str, Any]:
    glossary_file = services.config.repo_root / "03-quick-start" / "06-GLOSARIUM-SINGKAT.md"
    items: list[dict[str, str]] = []
    seen_terms: set[str] = set()
    if glossary_file.is_file():
        for line in glossary_file.read_text(encoding="utf-8", errors="replace").splitlines():
            match = _GLOSSARY_LINE_RE.match(line)
            if match:
                term = match.group(1).strip()
                definition = match.group(2).strip()
                items.append({"term": term, "definition": definition})
                seen_terms.add(term.casefold())
    for extra in _STUDIO_EXTRA_GLOSSARY:
        if extra["term"].casefold() not in seen_terms:
            items.append(extra)
    return {"items": items}


@router.get("/examples")
def list_examples(services: StudioServices = Depends(require_human_auth)) -> dict[str, Any]:
    examples_root = (services.config.repo_root / "examples").resolve()
    result: list[dict[str, Any]] = []
    if examples_root.is_dir():
        for child in sorted(examples_root.iterdir(), key=lambda p: p.name.casefold()):
            if not child.is_dir() or child.is_symlink():
                continue
            slug = child.name
            meta = _EXAMPLE_METADATA.get(
                slug,
                {
                    "display_name": slug.replace("-", " ").title(),
                    "tier": "Standard",
                    "summary": f"Contoh proyek Web Plan ({slug}).",
                },
            )
            docs: list[str] = []
            for fpath in sorted(child.glob("*.md"), key=lambda p: p.name.casefold()):
                if fpath.is_file() and not fpath.is_symlink():
                    docs.append(fpath.name)
            result.append(
                {
                    "slug": slug,
                    "display_name": meta["display_name"],
                    "tier": meta["tier"],
                    "summary": meta["summary"],
                    "documents": docs,
                }
            )
    return {"examples": result}


@router.get("/examples/{example_slug}/{doc_name}")
def read_example_document(
    example_slug: str,
    doc_name: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(example_slug)
        examples_root = (services.config.repo_root / "examples").resolve()
        example_dir = safe_resolve_within(examples_root, example_slug)
        target = safe_resolve_within(example_dir, doc_name)
    except StudioSecurityError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    if not target.is_file() or target.suffix.lower() != ".md":
        raise HTTPException(status_code=404, detail="Dokumen contoh tidak ditemukan.")
    return {
        "example_slug": example_slug,
        "doc_name": target.name,
        "content": target.read_text(encoding="utf-8", errors="replace"),
    }
