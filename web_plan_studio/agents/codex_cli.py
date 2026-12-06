"""Honest detection & MCP Connect adapters for Codex CLI and Gemini CLI."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent
from .mcp_connect import McpConnectAdapter


class _ExternalCliDetectAdapter(AgentAdapter):
    """Base adapter for CLI agents whose executable may or may not be installed."""

    cli_names: tuple[str, ...] = ()

    def __init__(self) -> None:
        self._events: dict[str, list[AgentEvent]] = {}

    def _find_exe(self) -> Optional[str]:
        for name in self.cli_names:
            found = shutil.which(name)
            if found:
                return found
        return None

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

        return AgentDetection(
            agent_id=self.agent_id,
            display_name=self.display_name,
            status="experimental",
            executable_path=exe,
            version=version,
            auth_status="unknown",
            capabilities=self.capabilities(),
            notes=f"{self.display_name} terdeteksi; disarankan terhubung via MCP Connect Mode.",
            limitations=["Launch otomatis penuh ditandai experimental; Connect Mode (MCP) lebih stabil."],
        )

    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        payload = McpConnectAdapter().connect({**config, "client_name": self.agent_id})
        payload["agent_id"] = self.agent_id
        return payload

    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError(
            f"Launch otomatis untuk {self.display_name} belum didukung secara penuh; gunakan Connect Mode (MCP)."
        )

    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        return {"delivered": False, "note": "Gunakan MCP Connect Mode."}

    def receive_event(self, session_id: str) -> list[AgentEvent]:
        return self._events.pop(session_id, [])

    def interrupt(self, session_id: str) -> dict[str, Any]:
        return {"interrupted": False}

    def close(self, session_id: Optional[str] = None) -> None:
        pass


class CodexCliAdapter(_ExternalCliDetectAdapter):
    agent_id = "codex_cli"
    display_name = "OpenAI Codex CLI"
    cli_names = ("codex", "codex.exe", "codex.cmd")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=False,
            supports_tool_calling=True,
            supports_streaming=False,
            supports_interrupt=False,
            supports_resume=True,
            requires_special_config=True,
            config_notes="Mendukung koneksi sebagai MCP client melalui konfigurasi Codex MCP.",
        )


class GeminiCliAdapter(_ExternalCliDetectAdapter):
    agent_id = "gemini_cli"
    display_name = "Gemini CLI"
    cli_names = ("gemini", "gemini.exe", "gemini.cmd")

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=True,
            supports_launch=False,
            supports_tool_calling=True,
            supports_streaming=False,
            supports_interrupt=False,
            supports_resume=True,
            requires_special_config=True,
            config_notes="Mendukung koneksi MCP melalui settings.json Gemini CLI.",
        )
