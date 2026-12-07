"""Connect Existing Agent adapter using standard MCP stdio and Streamable HTTP."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Optional

from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent


class McpConnectAdapter(AgentAdapter):
    """Generic & IDE-aware MCP connector for already-running AI agents."""

    agent_id = "mcp_generic"
    display_name = "AI Agent Eksternal via MCP (Antigravity / Cursor / Claude / Codex)"

    def __init__(self) -> None:
        self._events: dict[str, list[AgentEvent]] = {}

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=False,
            supports_tool_calling=True,
            supports_streaming=True,
            supports_interrupt=False,
            supports_resume=True,
            requires_special_config=True,
            config_notes=(
                "Menghubungkan AI agent yang sudah berjalan di IDE atau terminal melalui protokol MCP "
                "(Streamable HTTP atau stdio bridge)."
            ),
        )

    def detect(self) -> AgentDetection:
        return AgentDetection(
            agent_id=self.agent_id,
            display_name=self.display_name,
            status="available",
            executable_path=sys.executable,
            version="MCP JSON-RPC 2.0",
            auth_status="not_applicable",
            capabilities=self.capabilities(),
            notes=(
                "Selalu tersedia sebagai jalur Connect Mode jika AI IDE/CLI Anda mendukung MCP "
                "(Streamable HTTP atau stdio)."
            ),
            limitations=[
                "Aplikasi IDE yang berbeda memiliki lokasi konfigurasi MCP masing-masing.",
                "Token sesi tetap terikat pada satu proyek dan dikirim lewat header atau environment variable.",
            ],
        )

    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        server_url = str(config["server_url"]).rstrip("/")
        session_id = str(config["session_id"])
        agent_token = str(config["agent_token"])
        python_exe = str(config.get("python_executable") or sys.executable)
        repo_root = str(config.get("repo_root") or Path(__file__).resolve().parents[2])
        client_hint = str(config.get("client_name") or "generic")
        system_prompt = str(config.get("system_prompt") or "")

        http_endpoint = f"{server_url}/api/bridge/mcp"
        mcp_http_config = {
            "mcpServers": {
                "web-plan-studio": {
                    "type": "http",
                    "url": http_endpoint,
                    "headers": {
                        "Authorization": f"Bearer {agent_token}",
                        "X-WebPlan-Session": session_id,
                    },
                }
            }
        }
        mcp_stdio_config = {
            "mcpServers": {
                "web-plan-studio": {
                    "command": python_exe,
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
                    "cwd": repo_root,
                    "env": {
                        "WEB_PLAN_AGENT_TOKEN": agent_token,
                        "WEB_PLAN_AGENT_ID": client_hint,
                    },
                }
            }
        }

        claude_add_cmd = (
            f'claude mcp add --transport http web-plan-studio "{http_endpoint}" '
            f'--header "Authorization: Bearer {agent_token}" '
            f'--header "X-WebPlan-Session: {session_id}"'
        )

        ide_guides = [
            {
                "id": "antigravity",
                "name": "Antigravity / MCP HTTP",
                "config_path": "Pengaturan MCP Server (HTTP Streamable)",
                "recommended_format": "http",
                "snippet": json.dumps(mcp_http_config, ensure_ascii=False, indent=2),
                "tip": "Tempel konfigurasi JSON HTTP ini ke daftar MCP Server di Antigravity, lalu kirim Pesan Pembuka di chat.",
            },
            {
                "id": "cursor",
                "name": "Cursor",
                "config_path": ".cursor/mcp.json (atau ~/.cursor/mcp.json)",
                "recommended_format": "http",
                "snippet": json.dumps(mcp_http_config, ensure_ascii=False, indent=2),
                "tip": "Simpan ke file `.cursor/mcp.json` di workspace, muat ulang MCP di Settings → MCP, lalu kirim Pesan Pembuka.",
            },
            {
                "id": "claude_code",
                "name": "Claude Code CLI",
                "config_path": "Perintah terminal (atau .mcp.json)",
                "recommended_format": "cli",
                "snippet": claude_add_cmd,
                "tip": "Jalankan satu perintah ini di terminal folder proyek, buka `claude`, lalu tempel Pesan Pembuka.",
            },
            {
                "id": "codex_gemini",
                "name": "Codex / Gemini CLI",
                "config_path": "~/.gemini/settings.json atau konfigurasi MCP Codex (Stdio Bridge)",
                "recommended_format": "stdio",
                "snippet": json.dumps(mcp_stdio_config, ensure_ascii=False, indent=2),
                "tip": "Gunakan format Stdio Bridge jika CLI Anda memakai MCP berbasis proses lokal, lalu kirim Pesan Pembuka.",
            },
        ]

        steps = [
            "Pilih tab AI IDE/CLI yang Anda gunakan di bawah dan salin konfigurasinya ke pengaturan MCP.",
            "Kirim Pesan Pembuka di bawah ke chat agent Anda agar agent memanggil `get_project_context` dan mulai mewawancarai Anda di browser.",
            "Begitu agent terhubung, indikator koneksi di halaman ini akan otomatis berubah menjadi Terhubung.",
        ]

        kickoff_prompt = (
            "Mulai sesi perencanaan Web Plan Studio sekarang. Hubungi server MCP `web-plan-studio`, "
            "panggil `get_project_context`, lalu ajukan pertanyaan pertama menggunakan tool `ask_user` "
            "(jangan tulis pertanyaan di chat IDE saja).\n\n"
            + system_prompt
        ).strip()

        return {
            "agent_id": self.agent_id,
            "mode": "connect",
            "transport": "mcp-http-and-stdio",
            "http_endpoint": http_endpoint,
            "session_id": session_id,
            "mcp_http_config_json": json.dumps(mcp_http_config, ensure_ascii=False, indent=2),
            "mcp_stdio_config_json": json.dumps(mcp_stdio_config, ensure_ascii=False, indent=2),
            "claude_cli_command": claude_add_cmd,
            "ide_guides": ide_guides,
            "kickoff_prompt": kickoff_prompt,
            "steps": steps,
        }

    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("Connect adapter tidak menjalankan subprocess langsung.")

    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        return {
            "delivered": False,
            "note": "Pada Connect Mode, pesan catatan disimpan ke konteks sesi sehingga agent dapat membacanya via `get_project_context`.",
        }

    def receive_event(self, session_id: str) -> list[AgentEvent]:
        return self._events.pop(session_id, [])

    def interrupt(self, session_id: str) -> dict[str, Any]:
        return {
            "interrupted": False,
            "note": "Untuk menghentikan agent eksternal pada Connect Mode, hentikan giliran di IDE Anda atau klik Hentikan Sesi.",
        }

    def close(self, session_id: Optional[str] = None) -> None:
        if session_id:
            self._events.pop(session_id, None)
        else:
            self._events.clear()
