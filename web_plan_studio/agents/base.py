"""Agent Adapter Interface and capability contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional


@dataclass(frozen=True)
class AgentCapabilities:
    supports_connect: bool
    supports_launch: bool
    supports_tool_calling: bool
    supports_streaming: bool
    supports_interrupt: bool
    supports_resume: bool
    requires_special_config: bool
    config_notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class AgentDetection:
    agent_id: str
    display_name: str
    status: str  # "available" | "installed_unauthenticated" | "not_installed" | "experimental" | "test_only"
    executable_path: Optional[str]
    version: Optional[str]
    auth_status: str  # "authenticated" | "unauthenticated" | "unknown" | "not_applicable"
    capabilities: AgentCapabilities
    notes: str = ""
    limitations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["capabilities"] = self.capabilities.to_dict()
        return data


@dataclass(frozen=True)
class AgentEvent:
    event_type: str
    payload: dict[str, Any]


class AgentAdapter(ABC):
    """Consistent contract for Connect Existing Agent and Launch Agent modes."""

    agent_id: str
    display_name: str

    @abstractmethod
    def capabilities(self) -> AgentCapabilities:
        """Declare exact supported capabilities without overclaiming."""

    @abstractmethod
    def detect(self) -> AgentDetection:
        """Probe the real local machine to check binary, version, and auth readiness."""

    @abstractmethod
    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        """Prepare or establish Connect Existing Agent configuration and instructions."""

    @abstractmethod
    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        """Launch agent subprocess in an approved workspace."""

    @abstractmethod
    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        """Deliver user input or resume instruction to an active agent."""

    @abstractmethod
    def receive_event(self, session_id: str) -> list[AgentEvent]:
        """Drain or inspect buffered agent events."""

    @abstractmethod
    def interrupt(self, session_id: str) -> dict[str, Any]:
        """Interrupt/cancel the currently running agent process for session_id."""

    @abstractmethod
    def close(self, session_id: Optional[str] = None) -> None:
        """Clean up subprocesses, temp configs, or connections."""
