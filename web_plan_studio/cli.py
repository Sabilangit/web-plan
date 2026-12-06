"""CLI entry point for Web Plan Studio (`python -m web_plan_studio ...`)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Optional

import uvicorn

from . import __version__
from .api.app import create_app
from .agents.registry import AgentRegistry
from .config import StudioConfig
from .database import StudioDatabase
from .mcp_server import run_stdio_mcp_bridge
from .security import StudioSecurityError, generate_token, validate_bind_host
from .session_manager import SessionManager


def _port_is_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host if host not in ("0.0.0.0", "::") else "127.0.0.1", port)) != 0


def _pick_available_port(host: str, preferred_port: int) -> int:
    if preferred_port == 0:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind((host, 0))
            return int(sock.getsockname()[1])
    for offset in range(0, 20):
        candidate = preferred_port + offset
        if _port_is_free(host, candidate):
            return candidate
    raise RuntimeError(
        f"Port {preferred_port}–{preferred_port + 19} sedang dipakai. "
        "Gunakan `--port <angka>` untuk memilih port lain."
    )


def _check_dependencies(config: StudioConfig) -> tuple[bool, list[str]]:
    issues: list[str] = []
    for mod in ("fastapi", "uvicorn", "pydantic", "httpx"):
        if importlib.util.find_spec(mod) is None:
            issues.append(f"Package Python '{mod}' belum terpasang. Jalankan setup-studio terlebih dahulu.")
    if not (config.repo_root / "02-project-template").is_dir():
        issues.append(f"Folder master template tidak ditemukan di {config.repo_root / '02-project-template'}.")
    if not (config.repo_root / "scripts" / "web-plan.py").is_file():
        issues.append("Core script scripts/web-plan.py tidak ditemukan.")
    if not config.dev_mode and not (config.static_dir / "index.html").is_file():
        issues.append(
            "Build frontend (web_plan_studio/static/index.html) belum dibuat. "
            "Jalankan `npm run build` di folder `studio-ui/` atau jalankan script setup."
        )
    return len(issues) == 0, issues


def _write_pid_file(config: StudioConfig, host: str, port: int) -> None:
    config.ensure_runtime_dirs()
    payload = {
        "pid": os.getpid(),
        "host": host,
        "port": port,
        "url": f"http://{host}:{port}",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    config.pid_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _remove_pid_file(config: StudioConfig) -> None:
    try:
        if config.pid_file.is_file():
            data = json.loads(config.pid_file.read_text(encoding="utf-8"))
            if data.get("pid") == os.getpid():
                config.pid_file.unlink()
    except (OSError, ValueError):
        pass


def cmd_doctor(config: StudioConfig) -> int:
    ok, issues = _check_dependencies(config)
    db = StudioDatabase(config.db_path)
    sessions = SessionManager(db)
    registry = AgentRegistry(config, sessions)
    agents = registry.detect_all()

    print(f"Web Plan Studio v{__version__}")
    print(f"Repository root: {config.repo_root}")
    print(f"Workspace projects: {config.workspace_root}")
    print(f"Handoff output: {config.handoff_root}")
    print(f"Database SQLite: {config.db_path} (schema v{db.current_schema_version()})")
    print(f"Frontend build: {'TERSEDIA' if (config.static_dir / 'index.html').is_file() else 'BELUM ADA'}")
    print("Deteksi AI Agent:")
    for item in agents:
        ver = f" ({item['version']})" if item.get("version") else ""
        print(f"  - {item['display_name']} [{item['agent_id']}]: {item['status']}{ver} | {item['notes']}")
    if issues:
        print("\nMasalah ditemukan:")
        for issue in issues:
            print(f"  * {issue}")
        return 1
    print("\nSemua pemeriksaan kesiapan dasar lulus.")
    return 0


def cmd_stop(config: StudioConfig) -> int:
    if not config.pid_file.is_file():
        print("Web Plan Studio tidak sedang berjalan (file PID tidak ditemukan).")
        return 0
    try:
        data = json.loads(config.pid_file.read_text(encoding="utf-8"))
        pid = int(data["pid"])
    except (OSError, ValueError, KeyError) as error:
        print(f"File PID tidak valid: {error}", file=sys.stderr)
        return 1

    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                capture_output=True,
                check=False,
            )
        else:
            os.kill(pid, signal.SIGTERM)
        print(f"Web Plan Studio (PID {pid}) telah dihentikan.")
    except OSError as error:
        print(f"Gagal menghentikan proses {pid}: {error}", file=sys.stderr)
        return 1
    finally:
        try:
            config.pid_file.unlink(missing_ok=True)
        except OSError:
            pass
    return 0


def cmd_status(config: StudioConfig) -> int:
    if not config.pid_file.is_file():
        print("Status: TIDAK BERJALAN")
        return 1
    try:
        data = json.loads(config.pid_file.read_text(encoding="utf-8"))
        print(f"Status: BERJALAN (PID {data.get('pid')}) di {data.get('url')}")
        return 0
    except (OSError, ValueError):
        print("Status: TIDAK DIKETAHUI (file PID rusak)")
        return 1


def cmd_start(config: StudioConfig) -> int:
    try:
        validate_bind_host(
            config.host,
            allow_lan=config.allow_lan,
            i_understand_lan_risk=config.i_understand_lan_risk,
        )
    except StudioSecurityError as error:
        print(f"Error keamanan: {error}", file=sys.stderr)
        return 2

    ok, issues = _check_dependencies(config)
    if not ok:
        print("Web Plan Studio belum siap dijalankan:", file=sys.stderr)
        for issue in issues:
            print(f"  - {issue}", file=sys.stderr)
        return 2

    try:
        port = _pick_available_port(config.host, config.port)
    except RuntimeError as error:
        print(f"Error port: {error}", file=sys.stderr)
        return 2

    if port != config.port and config.port != 0:
        print(f"Port {config.port} sedang dipakai; beralih otomatis ke port {port}.")
    config.port = port

    studio_token = generate_token(32)
    app = create_app(config, studio_token=studio_token)
    display_host = "127.0.0.1" if config.host == "0.0.0.0" else config.host
    launch_url = f"http://{display_host}:{port}/?bootstrap={studio_token}"
    base_url = f"http://{display_host}:{port}"

    print("=" * 64)
    print(f"Web Plan Studio v{__version__} aktif!")
    print(f"Buka di browser: {launch_url}")
    print(f"Workspace proyek: {config.workspace_root}")
    print(f"Tekan Ctrl+C atau jalankan `python -m web_plan_studio stop` untuk berhenti.")
    print("=" * 64)

    _write_pid_file(config, display_host, port)

    if config.open_browser and not config.dev_mode:
        def _open() -> None:
            time.sleep(0.8)
            try:
                webbrowser.open(launch_url)
            except Exception:
                pass

        threading.Thread(target=_open, daemon=True).start()

    try:
        uvicorn.run(
            app,
            host=config.host,
            port=port,
            log_level="info" if config.dev_mode else "warning",
        )
    finally:
        _remove_pid_file(config)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="web_plan_studio",
        description="Web Plan Studio — Aplikasi lokal perencanaan proyek berbasis AI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    start_p = sub.add_parser("start", help="Jalankan server localhost Web Plan Studio")
    start_p.add_argument("--host", default="127.0.0.1")
    start_p.add_argument("--port", type=int, default=8765)
    start_p.add_argument("--repo-root", type=Path, default=None)
    start_p.add_argument("--workspace-root", type=Path, default=None)
    start_p.add_argument("--handoff-root", type=Path, default=None)
    start_p.add_argument("--data-dir", type=Path, default=None)
    start_p.add_argument("--no-browser", action="store_true", help="Jangan buka browser otomatis")
    start_p.add_argument("--dev", action="store_true", help="Aktifkan mode developer (izinkan origin Vite 5173)")
    start_p.add_argument("--enable-test-agent", action="store_true", help="Aktifkan agent test-double untuk QA")
    start_p.add_argument("--allow-lan", action="store_true")
    start_p.add_argument("--i-understand-lan-risk", action="store_true")

    stop_p = sub.add_parser("stop", help="Hentikan server Web Plan Studio yang berjalan")
    stop_p.add_argument("--repo-root", type=Path, default=None)
    stop_p.add_argument("--data-dir", type=Path, default=None)

    status_p = sub.add_parser("status", help="Periksa status server Web Plan Studio")
    status_p.add_argument("--repo-root", type=Path, default=None)
    status_p.add_argument("--data-dir", type=Path, default=None)

    doc_p = sub.add_parser("doctor", help="Periksa dependensi, build frontend, dan agent yang terpasang")
    doc_p.add_argument("--repo-root", type=Path, default=None)
    doc_p.add_argument("--enable-test-agent", action="store_true")

    mcp_p = sub.add_parser("mcp-server", help="Jalankan stdio MCP bridge untuk agent lokal")
    mcp_p.add_argument("--url", required=True, help="Base URL Web Plan Studio, mis. http://127.0.0.1:8765")
    mcp_p.add_argument("--session", required=True, help="Session ID target")

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    default_root = Path(__file__).resolve().parents[1]

    if args.command == "mcp-server":
        return run_stdio_mcp_bridge(args.url, args.session)

    repo_root = getattr(args, "repo_root", None) or default_root
    config = StudioConfig(
        repo_root=repo_root,
        workspace_root=getattr(args, "workspace_root", None),
        handoff_root=getattr(args, "handoff_root", None),
        data_dir=getattr(args, "data_dir", None),
        host=getattr(args, "host", "127.0.0.1"),
        port=getattr(args, "port", 8765),
        allow_lan=getattr(args, "allow_lan", False),
        i_understand_lan_risk=getattr(args, "i_understand_lan_risk", False),
        dev_mode=getattr(args, "dev", False),
        open_browser=not getattr(args, "no_browser", False),
        enable_test_agent=getattr(args, "enable_test_agent", False),
    )

    if args.command == "doctor":
        return cmd_doctor(config)
    if args.command == "stop":
        return cmd_stop(config)
    if args.command == "status":
        return cmd_status(config)
    if args.command == "start":
        return cmd_start(config)
    return 2
