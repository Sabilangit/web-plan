"""Agent adapters for Web Plan Studio."""

from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent
from .registry import AgentRegistry

__all__ = [
    "AgentAdapter",
    "AgentCapabilities",
    "AgentDetection",
    "AgentEvent",
    "AgentRegistry",
]
