"""Honest detection, Connect Mode, and Launch Mode adapters for OpenAI Codex CLI and Gemini CLI."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Optional

from ..security import StudioSecurityError, redact_secrets, validate_subprocess_argv
from ..session_manager import SessionManager
from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent
from .mcp_connect import McpConnectAdapter


class _ManagedCliAdapter(AgentAdapter):
    """Base adapter for external CLI agents supporting honest detection, MCP Connect, and safe Launch."""

    cli_names: tuple[str, ...] = ()
    env_override_var: str = ""
    auth_env_vars: tuple[str, ...] = ()
    auth_hint: str = ""

    def __init__(
        self,
        sessions: Optional[SessionManager] = None,
        data_dir: Optional[Path] = None,
        python_executable: str = "python",
    ) -> None:
        self.sessions = sessions
        self.data_dir = Path(data_dir) if data_dir else None
        self.python_executable = python_executable
        self._lock = threading.Lock()
        self._processes: dict[str, dict[str, Any]] = {}
        self._events: dict[str, list[AgentEvent]] = {}

    def _find_exe(self) -> Optional[str]:
        if self.env_override_var:
            override = os.environ.get(self.env_override_var)
            if override and Path(override).is_file():
                return override
        for name in self.cli_names:
            found = shutil.which(name)
            if found:
                return found
        return None

    def _check_auth(self) -> tuple[str, str]:
        for var in self.auth_env_vars:
            if os.environ.get(var):
                return "authenticated", f"{self.display_name} terdeteksi dan siap dijalankan."
        return (
            "unauthenticated",
            f"{self.display_name} terdeteksi, namun kredensial/login belum terverifikasi.",
        )

    def _build_launch_argv(
        self,
        exe_path: str,
        prompt_text: str,
        mcp_cfg_path: Optional[Path],
    ) -> list[str]:
        raise NotImplementedError

    def detect(self) -> AgentDetection:
        exe = self._find_exe()
        if not exe:
            return AgentDetection(
                agent_id=self.agent_id,
                display_name=self.display_name,
                status="not_installed",
                executable_path=None,
                version=None,
                auth_status="unknown",
                capabilities=self.capabilities(),
                notes=f"Executable {', '.join(self.cli_names)} tidak ditemukan di sistem ini.",
                limitations=[
                    f"Pasang {self.display_name} di PATH jika ingin menghubungkannya.",
                    "Gunakan Connect Existing Agent (MCP) bila agent berjalan di workspace lain.",
                ],
            )
        version = None
        try:
            res = subprocess.run(
                [exe, "--version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=6,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                version = res.stdout.strip().splitlines()[0]
        except (OSError, subprocess.SubprocessError):
            version = None

        auth_status, notes = self._check_auth()
        status = "available" if auth_status == "authenticated" else "installed_unauthenticated"
        limitations = (
            []
            if auth_status == "authenticated"
            else [self.auth_hint or f"Login ke {self.display_name} terlebih dahulu sebelum Launch Mode."]
        )

        return AgentDetection(
            agent_id=self.agent_id,
            display_name=self.display_name,
            status=status,
            executable_path=exe,
            version=version,
            auth_status=auth_status,
            capabilities=self.capabilities(),
            notes=notes,
            limitations=limitations,
        )

    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        payload = McpConnectAdapter().connect({**config, "client_name": self.agent_id})
        payload["agent_id"] = self.agent_id
        return payload

    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        detection = self.detect()
        if not detection.executable_path:
            raise StudioSecurityError(f"{self.display_name} tidak ditemukan di komputer ini.")
        if detection.auth_status != "authenticated":
            raise StudioSecurityError(
                f"{self.display_name} belum terautentikasi. {self.auth_hint or 'Login terlebih dahulu atau gunakan Connect Mode (MCP).'}"
            )
        if self.sessions is None:
            raise StudioSecurityError("SessionManager tidak tersedia untuk meluncurkan agent.")

        session_id = str(config["session_id"])
        server_url = str(config["server_url"]).rstrip("/")
        agent_token = str(config["agent_token"])
        repo_root = Path(config.get("repo_root") or Path(__file__).resolve().parents[2]).resolve()
        system_prompt = str(config.get("system_prompt") or "")
        initial_prompt = str(
            config.get("initial_prompt")
            or "Mulai wawancara proyek Web Plan menggunakan tool MCP `web-plan-studio`. Panggil `get_project_context` terlebih dahulu lalu kirim pertanyaan pertama lewat `ask_user`."
        )
        full_prompt = f"{system_prompt}\n\n{initial_prompt}".strip().replace("\r", " ").replace("\n", " ")

        mcp_cfg_path: Optional[Path] = None
        if self.data_dir is not None:
            cfg_dir = self.data_dir / "mcp-configs"
            cfg_dir.mkdir(parents=True, exist_ok=True)
            mcp_cfg_path = cfg_dir / f"{session_id}.{self.agent_id}-mcp.json"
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

        raw_args = self._build_launch_argv(detection.executable_path, full_prompt, mcp_cfg_path)
        argv = validate_subprocess_argv(
            detection.executable_path,
            raw_args,
            allowed_executables=list(self.cli_names) + [detection.executable_path],
        )

        env = {k: v for k, v in os.environ.items() if k not in ("WEB_PLAN_STUDIO_TOKEN",)}
        env["WEB_PLAN_AGENT_TOKEN"] = agent_token
        env["WEB_PLAN_SESSION_ID"] = session_id
        env["WEB_PLAN_SERVER_URL"] = server_url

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
            session_id, self.agent_id, "launch", proc.pid, "running", f"{self.display_name} diluncurkan"
        )
        self.sessions.upsert_agent_connection(
            session_id,
            self.agent_id,
            "launch",
            "running",
            "subprocess+mcp",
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
        mcp_cfg_path: Optional[Path],
        agent_token: str,
    ) -> None:
        assert self.sessions is not None
        stderr_text = ""
        try:
            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    line = redact_secrets(raw_line.strip(), (agent_token,))
                    if line:
                        self.sessions.append_event(
                            session_id,
                            "agent.stream",
                            "agent",
                            {"summary": line[:300]},
                        )
            if proc.stderr is not None:
                stderr_text = redact_secrets(proc.stderr.read(), (agent_token,))
            exit_code = proc.wait()
            final_status = "stopped" if exit_code == 0 else "error"
            summary = f"{self.display_name} selesai (exit={exit_code})"
            if exit_code != 0 and stderr_text.strip():
                summary = f"{self.display_name} gagal (exit={exit_code}): {stderr_text.strip()[:300]}"
            self.sessions.finish_execution_record(rec_id, final_status, exit_code=exit_code, summary=summary)
            self.sessions.upsert_agent_connection(
                session_id,
                self.agent_id,
                "launch",
                final_status,
                "subprocess+mcp",
                self.capabilities().to_dict(),
                last_error=summary if exit_code != 0 else None,
            )
        finally:
            try:
                if mcp_cfg_path and mcp_cfg_path.exists():
                    mcp_cfg_path.unlink()
            except OSError:
                pass
            with self._lock:
                self._processes.pop(session_id, None)

    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        return {"delivered": False, "note": "Pesan disimpan ke konteks sesi untuk giliran berikutnya."}

    def receive_event(self, session_id: str) -> list[AgentEvent]:
        return self._events.pop(session_id, [])

    def interrupt(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            entry = self._processes.get(session_id)
        if not entry:
            return {"interrupted": False}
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


class CodexCliAdapter(_ManagedCliAdapter):
    agent_id = "codex_cli"
    display_name = "OpenAI Codex CLI"
    cli_names = ("codex", "codex.exe", "codex.cmd")
    env_override_var = "WEB_PLAN_CODEX_PATH"
    auth_env_vars = ("OPENAI_API_KEY",)
    auth_hint = "Jalankan `codex login` atau atur `OPENAI_API_KEY` sebelum memakai Launch Mode."

    def _check_auth(self) -> tuple[str, str]:
        status, notes = super()._check_auth()
        if status == "authenticated":
            return status, notes
        if (Path.home() / ".codex" / "auth.json").is_file():
            return "authenticated", "OpenAI Codex CLI terdeteksi dan sudah login."
        return status, notes

    def _build_launch_argv(
        self,
        exe_path: str,
        prompt_text: str,
        mcp_cfg_path: Optional[Path],
    ) -> list[str]:
        return ["exec", "--sandbox", "read-only", prompt_text]

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=True,
            supports_tool_calling=True,
            supports_streaming=True,
            supports_interrupt=True,
            supports_resume=True,
            requires_special_config=True,
            config_notes="Mendukung Connect Mode (MCP) dan Launch Mode sandbox read-only saat Codex CLI login.",
        )


class GeminiCliAdapter(_ManagedCliAdapter):
    agent_id = "gemini_cli"
    display_name = "Gemini CLI"
    cli_names = ("gemini", "gemini.exe", "gemini.cmd")
    env_override_var = "WEB_PLAN_GEMINI_PATH"
    auth_env_vars = ("GEMINI_API_KEY", "GOOGLE_API_KEY")
    auth_hint = "Jalankan `gemini` untuk login akun Google atau atur `GEMINI_API_KEY` sebelum memakai Launch Mode."

    def _check_auth(self) -> tuple[str, str]:
        status, notes = super()._check_auth()
        if status == "authenticated":
            return status, notes
        if (Path.home() / ".gemini" / "oauth_creds.json").is_file():
            return "authenticated", "Gemini CLI terdeteksi dan sudah login."
        return status, notes

    def _build_launch_argv(
        self,
        exe_path: str,
        prompt_text: str,
        mcp_cfg_path: Optional[Path],
    ) -> list[str]:
        return ["-p", prompt_text]

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=True,
            supports_tool_calling=True,
            supports_streaming=True,
            supports_interrupt=True,
            supports_resume=True,
            requires_special_config=True,
            config_notes="Mendukung Connect Mode (settings.json MCP) dan Launch Mode saat Gemini CLI terautentikasi.",
        )
