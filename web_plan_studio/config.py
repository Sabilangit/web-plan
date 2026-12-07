"""Runtime configuration for Web Plan Studio."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class StudioConfig:
    repo_root: Path
    workspace_root: Path | None = None
    handoff_root: Path | None = None
    references_root: Path | None = None
    global_context_root: Path | None = None
    data_dir: Path | None = None
    host: str = "127.0.0.1"
    port: int = 8765
    allow_lan: bool = False
    i_understand_lan_risk: bool = False
    dev_mode: bool = False
    open_browser: bool = True
    enable_test_agent: bool = False
    max_request_bytes: int = 2 * 1024 * 1024
    max_upload_bytes: int = 10 * 1024 * 1024
    question_timeout_seconds: float = 1800.0
    agent_timeout_seconds: float = 300.0
    static_dir: Path = field(default_factory=lambda: Path(__file__).resolve().parent / "static")

    def __post_init__(self) -> None:
        self.repo_root = Path(self.repo_root).resolve()
        if self.workspace_root is None:
            self.workspace_root = (self.repo_root / "projects").resolve()
        else:
            self.workspace_root = Path(self.workspace_root).resolve()

        if self.handoff_root is None:
            self.handoff_root = (self.repo_root / "handoffs").resolve()
        else:
            self.handoff_root = Path(self.handoff_root).resolve()

        if self.references_root is None:
            self.references_root = (self.repo_root / "references").resolve()
        else:
            self.references_root = Path(self.references_root).resolve()

        if self.global_context_root is None:
            self.global_context_root = (self.repo_root / "00-global-context").resolve()
        else:
            self.global_context_root = Path(self.global_context_root).resolve()

        if self.data_dir is None:
            self.data_dir = (self.repo_root / ".web-plan-studio").resolve()
        else:
            self.data_dir = Path(self.data_dir).resolve()

        self.static_dir = Path(self.static_dir).resolve()

    @property
    def db_path(self) -> Path:
        assert self.data_dir is not None
        return self.data_dir / "studio.sqlite3"

    @property
    def pid_file(self) -> Path:
        assert self.data_dir is not None
        return self.data_dir / "studio.pid.json"

    @property
    def log_dir(self) -> Path:
        assert self.data_dir is not None
        return self.data_dir / "logs"

    def ensure_runtime_dirs(self) -> None:
        assert self.workspace_root is not None
        assert self.handoff_root is not None
        assert self.references_root is not None
        assert self.data_dir is not None
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        self.handoff_root.mkdir(parents=True, exist_ok=True)
        self.references_root.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def from_env(cls, repo_root: Path | None = None) -> "StudioConfig":
        root = repo_root or Path(
            os.environ.get("WEB_PLAN_REPO_ROOT", str(Path(__file__).resolve().parents[1]))
        )
        return cls(
            repo_root=root,
            workspace_root=Path(os.environ["WEB_PLAN_WORKSPACE_ROOT"])
            if os.environ.get("WEB_PLAN_WORKSPACE_ROOT")
            else None,
            handoff_root=Path(os.environ["WEB_PLAN_HANDOFF_ROOT"])
            if os.environ.get("WEB_PLAN_HANDOFF_ROOT")
            else None,
            data_dir=Path(os.environ["WEB_PLAN_STUDIO_DATA_DIR"])
            if os.environ.get("WEB_PLAN_STUDIO_DATA_DIR")
            else None,
            host=os.environ.get("WEB_PLAN_STUDIO_HOST", "127.0.0.1"),
            port=int(os.environ.get("WEB_PLAN_STUDIO_PORT", "8765")),
            enable_test_agent=os.environ.get("WEB_PLAN_ENABLE_TEST_AGENT") == "1",
        )
