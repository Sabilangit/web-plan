"""Central Agent Registry for detection, capabilities, and lifecycle management."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Optional

from ..config import StudioConfig
from ..session_manager import SessionManager
from .base import AgentAdapter, AgentDetection
from .claude_cli import ClaudeCodeAdapter
from .codex_cli import CodexCliAdapter, GeminiCliAdapter
from .mcp_connect import McpConnectAdapter
from .scripted_agent import ScriptedTestAgentAdapter


class AgentNotFoundError(Exception):
    """Raised when an unknown agent ID is requested."""


class AgentRegistry:
    """Manages registered agent adapters and safe shutdown."""

    def __init__(self, config: StudioConfig, sessions: SessionManager) -> None:
        self.config = config
        self.sessions = sessions
        self._adapters: dict[str, AgentAdapter] = {}

        data_dir = config.data_dir or (config.repo_root / ".web-plan-studio")
        self.register(McpConnectAdapter())
        self.register(
            ClaudeCodeAdapter(
                sessions=sessions,
                data_dir=data_dir,
                python_executable=sys.executable,
            )
        )
        self.register(
            CodexCliAdapter(
                sessions=sessions,
                data_dir=data_dir,
                python_executable=sys.executable,
            )
        )
        self.register(
            GeminiCliAdapter(
                sessions=sessions,
                data_dir=data_dir,
                python_executable=sys.executable,
            )
        )
        if config.enable_test_agent:
            self.register(ScriptedTestAgentAdapter(sessions=sessions, python_executable=sys.executable))

    def register(self, adapter: AgentAdapter) -> None:
        self._adapters[adapter.agent_id] = adapter

    def get(self, agent_id: str) -> AgentAdapter:
        adapter = self._adapters.get(agent_id)
        if not adapter:
            raise AgentNotFoundError(f"Adapter agent '{agent_id}' tidak terdaftar.")
        return adapter

    def detect_all(self) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for adapter in self._adapters.values():
            det: AgentDetection = adapter.detect()
            results.append(det.to_dict())
        return results

    def detect_one(self, agent_id: str) -> dict[str, Any]:
        return self.get(agent_id).detect().to_dict()

    def close_all(self, session_id: Optional[str] = None) -> None:
        for adapter in self._adapters.values():
            try:
                adapter.close(session_id)
            except Exception:
                pass
