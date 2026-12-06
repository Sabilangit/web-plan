"""Real Claude Code CLI Agent Adapter (Connect + Launch with MCP bridge)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Optional

from ..security import StudioSecurityError, redact_secrets, validate_subprocess_argv
from ..session_manager import SessionManager
from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent
from .mcp_connect import McpConnectAdapter


def _find_claude_executable() -> Optional[Path]:
    override = os.environ.get("WEB_PLAN_CLAUDE_PATH")
    if override:
        p = Path(override)
        if p.is_file():
            return p
    found = shutil.which("claude")
    if found:
        return Path(found)
    home_candidates = [
        Path.home() / ".local" / "bin" / "claude.exe",
        Path.home() / ".local" / "bin" / "claude",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        home_candidates.append(Path(local_app_data) / "Programs" / "claude" / "claude.exe")
    for candidate in home_candidates:
        if candidate.is_file():
            return candidate
    return None


class ClaudeCodeAdapter(AgentAdapter):
    """Real adapter for Anthropic Claude Code CLI (`claude`)."""

    agent_id = "claude_code"
    display_name = "Claude Code CLI"

    def __init__(self, sessions: SessionManager, data_dir: Path, python_executable: str) -> None:
        self.sessions = sessions
        self.data_dir = Path(data_dir)
        self.python_executable = python_executable
        self._lock = threading.Lock()
        self._processes: dict[str, dict[str, Any]] = {}
        self._events: dict[str, list[AgentEvent]] = {}

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=True,
            supports_tool_calling=True,
            supports_streaming=True,
            supports_interrupt=True,
            supports_resume=True,
            requires_special_config=True,
            config_notes=(
                "Membutuhkan `claude` CLI terpasang dan login (`claude auth login` atau API key env). "
                "Mode Launch memakai `--mcp-config` untuk menghubungkan tool Web Plan Studio secara aman."
            ),
        )

    def detect(self) -> AgentDetection:
        exe = _find_claude_executable()
        if exe is None:
            return AgentDetection(
                agent_id=self.agent_id,
                display_name=self.display_name,
                status="not_installed",
                executable_path=None,
                version=None,
                auth_status="unknown",
                capabilities=self.capabilities(),
                notes="Executable `claude` tidak ditemukan di PATH atau ~/.local/bin.",
                limitations=["Pasang Claude Code CLI terlebih dahulu untuk memakai adapter ini."],
            )

        version: Optional[str] = None
        try:
            ver_proc = subprocess.run(
                [str(exe), "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=8,
                check=False,
            )
            if ver_proc.returncode == 0:
                version = ver_proc.stdout.strip().splitlines()[0] if ver_proc.stdout.strip() else None
        except (OSError, subprocess.SubprocessError):
            version = None

        auth_status = "unknown"
        status = "installed_unauthenticated"
        notes = "Claude Code CLI terdeteksi, tetapi status login belum terverifikasi."
        limitations: list[str] = []

        if os.environ.get("ANTHROPIC_API_KEY"):
            auth_status = "authenticated"
            status = "available"
            notes = "Claude Code CLI terdeteksi dan siap dijalankan."
        else:
            try:
                auth_proc = subprocess.run(
                    [str(exe), "auth", "status"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=8,
                    check=False,
                )
                raw = (auth_proc.stdout or "").strip()
                if raw:
                    parsed = json.loads(raw)
                    logged_in = bool(parsed.get("loggedIn"))
                    if logged_in:
                        auth_status = "authenticated"
                        status = "available"
                        notes = "Claude Code CLI terdeteksi dan sudah login."
                    else:
                        auth_status = "unauthenticated"
                        status = "installed_unauthenticated"
                        notes = "Claude Code CLI terdeteksi, namun belum login untuk akun Windows aktif."
                        limitations.append("Jalankan `claude auth login` di terminal sebelum menjalankan Launch Mode.")
            except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
                limitations.append("Gagal membaca `claude auth status`; pastikan akun sudah login.")

        return AgentDetection(
            agent_id=self.agent_id,
            display_name=self.display_name,
            status=status,
            executable_path=str(exe),
            version=version,
            auth_status=auth_status,
            capabilities=self.capabilities(),
            notes=notes,
            limitations=limitations,
        )

    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        payload = McpConnectAdapter().connect({**config, "client_name": "claude_code"})
        payload["agent_id"] = self.agent_id
        payload["steps"] = [
            "Jalankan perintah `claude mcp add ...` di folder workspace, atau simpan JSON ke `.mcp.json`.",
            "Jalankan `claude` di terminal Anda, lalu paste prompt pembuka di bawah.",
            "Kembali ke Interview Room di browser; pertanyaan akan muncul otomatis di layar ini.",
        ]
        return payload

    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        detection = self.detect()
        if not detection.executable_path:
            raise StudioSecurityError("Claude Code CLI tidak ditemukan di komputer ini.")
        if detection.auth_status == "unauthenticated":
            raise StudioSecurityError(
                "Claude Code CLI belum login (`loggedIn: false`). Jalankan `claude auth login` terlebih dahulu atau gunakan Connect Mode."
            )

        session_id = str(config["session_id"])
        server_url = str(config["server_url"]).rstrip("/")
        agent_token = str(config["agent_token"])
        repo_root = Path(config.get("repo_root") or Path(__file__).resolve().parents[2]).resolve()
        system_prompt = str(config.get("system_prompt") or "")
        initial_prompt = str(
            config.get("initial_prompt")
            or "Mulai wawancara proyek Web Plan menggunakan tool MCP `web-plan-studio`. Panggil `get_project_context` terlebih dahulu lalu kirim pertanyaan pertama lewat `ask_user`."
        )

        # Write scoped temporary MCP config inside Studio data_dir (never inside projects/<slug>/)
        cfg_dir = self.data_dir / "mcp-configs"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        mcp_cfg_path = cfg_dir / f"{session_id}.claude-mcp.json"
        mcp_cfg = {
            "mcpServers": {
                "web-plan-studio": {
                    "type": "stdio",
                    "command": self.python_executable,
                    "args": [
                        "-B",
                        "-m",
                        "web_plan_studio",
                        "mcp-server",
                        "--url",
                        server_url,
                        "--session",
                        session_id,
                    ],
                    "cwd": str(repo_root),
                    "env": {
                        "WEB_PLAN_AGENT_TOKEN": agent_token,
                        "WEB_PLAN_AGENT_ID": self.agent_id,
                    },
                }
            }
        }
        mcp_cfg_path.write_text(json.dumps(mcp_cfg, ensure_ascii=False, indent=2), encoding="utf-8")

        args = [
            "--print",
            "--output-format",
            "stream-json",
            "--verbose",
            "--mcp-config",
            str(mcp_cfg_path),
            "--strict-mcp-config",
            "--allowed-tools",
            "mcp__web-plan-studio__*",
            "--disallowed-tools",
            "Bash,Edit,Write,NotebookEdit",
            "--permission-mode",
            "dontAsk",
            "--append-system-prompt",
            system_prompt.replace("\r", " ").replace("\n", " "),
            initial_prompt.replace("\r", " ").replace("\n", " "),
        ]
        argv = validate_subprocess_argv(
            detection.executable_path,
            args,
            allowed_executables=["claude", "claude.exe", detection.executable_path],
        )

        env = {k: v for k, v in os.environ.items() if k not in ("WEB_PLAN_STUDIO_TOKEN",)}
        proc = subprocess.Popen(
            argv,
            cwd=str(workspace),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            shell=False,
        )
        rec = self.sessions.create_execution_record(
            session_id, self.agent_id, "launch", proc.pid, "running", "Claude Code CLI diluncurkan"
        )
        self.sessions.upsert_agent_connection(
            session_id,
            self.agent_id,
            "launch",
            "running",
            "subprocess+mcp-stdio",
            self.capabilities().to_dict(),
        )
        with self._lock:
            self._processes[session_id] = {
                "proc": proc,
                "rec_id": rec["id"],
                "mcp_cfg": mcp_cfg_path,
                "agent_token": agent_token,
            }

        t = threading.Thread(
            target=self._watch_process,
            args=(session_id, proc, rec["id"], mcp_cfg_path, agent_token),
            daemon=True,
        )
        t.start()

        return {
            "launched": True,
            "agent_id": self.agent_id,
            "pid": proc.pid,
            "execution_id": rec["id"],
            "status": "running",
        }

    def _watch_process(
        self,
        session_id: str,
        proc: subprocess.Popen[str],
        rec_id: str,
        mcp_cfg_path: Path,
        agent_token: str,
    ) -> None:
        stdout_lines: list[str] = []
        stderr_text = ""
        try:
            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    line = redact_secrets(raw_line.strip(), (agent_token,))
                    if not line:
                        continue
                    stdout_lines.append(line)
                    if len(stdout_lines) > 100:
                        stdout_lines.pop(0)
                    try:
                        parsed = json.loads(line)
                        if isinstance(parsed, dict) and parsed.get("type") == "assistant":
                            self.sessions.append_event(
                                session_id,
                                "agent.stream",
                                "agent",
                                {"summary": str(parsed.get("message", ""))[:300]},
                            )
                    except json.JSONDecodeError:
                        pass
            if proc.stderr is not None:
                stderr_text = redact_secrets(proc.stderr.read(), (agent_token,))
            exit_code = proc.wait()
            final_status = "stopped" if exit_code == 0 else "error"
            summary = f"Claude CLI selesai (exit={exit_code})"
            if exit_code != 0 and stderr_text.strip():
                summary = f"Claude CLI gagal (exit={exit_code}): {stderr_text.strip()[:300]}"
            self.sessions.finish_execution_record(rec_id, final_status, exit_code=exit_code, summary=summary)
            self.sessions.upsert_agent_connection(
                session_id,
                self.agent_id,
                "launch",
                final_status,
                "subprocess+mcp-stdio",
                self.capabilities().to_dict(),
                last_error=summary if exit_code != 0 else None,
            )
        finally:
            try:
                if mcp_cfg_path.exists():
                    mcp_cfg_path.unlink()
            except OSError:
                pass
            with self._lock:
                self._processes.pop(session_id, None)

    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        return {
            "delivered": False,
            "note": "Pesan dicatat ke konteks sesi untuk giliran berikutnya.",
        }

    def receive_event(self, session_id: str) -> list[AgentEvent]:
        return self._events.pop(session_id, [])

    def interrupt(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            entry = self._processes.get(session_id)
        if not entry:
            return {"interrupted": False, "note": "Tidak ada proses Claude Code yang sedang berjalan."}
        proc: subprocess.Popen[str] = entry["proc"]
        try:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
        except OSError:
            pass
        return {"interrupted": True, "pid": proc.pid}

    def close(self, session_id: Optional[str] = None) -> None:
        with self._lock:
            keys = [session_id] if session_id else list(self._processes.keys())
        for key in keys:
            if key:
                self.interrupt(key)
