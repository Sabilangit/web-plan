"""Shared test harness helpers for Web Plan Studio tests."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Optional

from fastapi.testclient import TestClient

from web_plan_studio.api.app import create_app
from web_plan_studio.config import StudioConfig

REPO_ROOT = Path(__file__).resolve().parents[2]


def make_studio_env(
    *,
    enable_test_agent: bool = False,
    question_timeout_seconds: float = 15.0,
) -> tuple[Path, StudioConfig, object, TestClient, str]:
    tmp = Path(tempfile.mkdtemp(prefix="wps_test_"))
    workspace_root = tmp / "projects"
    handoff_root = tmp / "handoffs"
    references_root = tmp / "references"
    global_context_root = tmp / "00-global-context"
    data_dir = tmp / "studio_data"
    workspace_root.mkdir(parents=True, exist_ok=True)
    handoff_root.mkdir(parents=True, exist_ok=True)
    references_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(REPO_ROOT / "00-global-context", global_context_root)
    data_dir.mkdir(parents=True, exist_ok=True)

    token = "test-studio-secret-token-123456"
    cfg = StudioConfig(
        repo_root=REPO_ROOT,
        workspace_root=workspace_root,
        handoff_root=handoff_root,
        references_root=references_root,
        global_context_root=global_context_root,
        data_dir=data_dir,
        host="127.0.0.1",
        port=8765,
        open_browser=False,
        enable_test_agent=enable_test_agent,
        question_timeout_seconds=question_timeout_seconds,
    )
    app = create_app(cfg, studio_token=token)
    client = TestClient(app, base_url="http://127.0.0.1:8765")
    return tmp, cfg, app, client, token


def cleanup_studio_env(tmp: Path, client: Optional[TestClient] = None) -> None:
    if client is not None:
        client.close()
    shutil.rmtree(tmp, ignore_errors=True)
