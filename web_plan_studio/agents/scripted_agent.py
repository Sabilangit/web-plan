"""Explicit subprocess test-double agent for QA, integration, and E2E testing."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Optional

import httpx

from ..security import StudioSecurityError, redact_secrets, validate_subprocess_argv
from ..session_manager import SessionManager
from .base import AgentAdapter, AgentCapabilities, AgentDetection, AgentEvent


class ScriptedTestAgentAdapter(AgentAdapter):
    """Real subprocess test double that speaks real MCP JSON-RPC 2.0 over HTTP/stdio.

    Only registered when StudioConfig.enable_test_agent is True (used by automated QA tests).
    Never hides its identity as a test double.
    """

    agent_id = "studio_test_agent"
    display_name = "Studio Scripted Test Agent (QA Test Double)"

    def __init__(self, sessions: SessionManager, python_executable: str) -> None:
        self.sessions = sessions
        self.python_executable = python_executable
        self._lock = threading.Lock()
        self._processes: dict[str, dict[str, Any]] = {}

    def capabilities(self) -> AgentCapabilities:
        return AgentCapabilities(
            supports_connect=False,
            supports_launch=True,
            supports_tool_calling=True,
            supports_streaming=True,
            supports_interrupt=True,
            supports_resume=True,
            requires_special_config=False,
            config_notes="Test double khusus pengujian integrasi dua arah; tidak memakai LLM eksternal.",
        )

    def detect(self) -> AgentDetection:
        return AgentDetection(
            agent_id=self.agent_id,
            display_name=self.display_name,
            status="test_only",
            executable_path=self.python_executable,
            version="test-double-1.0",
            auth_status="not_applicable",
            capabilities=self.capabilities(),
            notes="Hanya aktif dalam mode uji coba (`enable_test_agent=True`).",
            limitations=["Bukan AI LLM nyata; menjalankan skenario wawancara deterministik untuk uji integrasi."],
        )

    def connect(self, config: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError("Test double hanya dipakai di Launch Mode untuk pengujian subprocess.")

    def launch(self, workspace: Path, config: dict[str, Any]) -> dict[str, Any]:
        session_id = str(config["session_id"])
        server_url = str(config["server_url"]).rstrip("/")
        agent_token = str(config["agent_token"])
        repo_root = Path(config.get("repo_root") or Path(__file__).resolve().parents[2]).resolve()

        args = [
            "-B",
            "-m",
            "web_plan_studio.agents.scripted_agent",
            "--url",
            server_url,
            "--session",
            session_id,
        ]
        argv = validate_subprocess_argv(
            self.python_executable,
            args,
            allowed_executables=[Path(self.python_executable).name, self.python_executable],
        )
        env = dict(os.environ)
        env["WEB_PLAN_AGENT_TOKEN"] = agent_token
        env["PYTHONPATH"] = str(repo_root)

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
            session_id, self.agent_id, "launch", proc.pid, "running", "Test agent diluncurkan"
        )
        self.sessions.upsert_agent_connection(
            session_id,
            self.agent_id,
            "launch",
            "running",
            "subprocess+mcp-http",
            self.capabilities().to_dict(),
        )
        with self._lock:
            self._processes[session_id] = {"proc": proc, "rec_id": rec["id"], "token": agent_token}

        t = threading.Thread(
            target=self._watch, args=(session_id, proc, rec["id"], agent_token), daemon=True
        )
        t.start()
        return {
            "launched": True,
            "agent_id": self.agent_id,
            "pid": proc.pid,
            "execution_id": rec["id"],
            "status": "running",
        }

    def _watch(self, session_id: str, proc: subprocess.Popen[str], rec_id: str, agent_token: str) -> None:
        _, err = proc.communicate()
        code = proc.returncode
        safe_err = redact_secrets(err or "", (agent_token,))
        status = "stopped" if code == 0 else "error"
        self.sessions.finish_execution_record(
            rec_id,
            status,
            exit_code=code,
            summary=f"Test agent selesai (exit={code})" if code == 0 else f"Test agent error: {safe_err[:200]}",
        )
        self.sessions.upsert_agent_connection(
            session_id,
            self.agent_id,
            "launch",
            status,
            "subprocess+mcp-http",
            self.capabilities().to_dict(),
            last_error=safe_err[:200] if code != 0 else None,
        )
        with self._lock:
            self._processes.pop(session_id, None)

    def send_message(self, session_id: str, message: str) -> dict[str, Any]:
        return {"delivered": True}

    def receive_event(self, session_id: str) -> list[AgentEvent]:
        return []

    def interrupt(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            entry = self._processes.get(session_id)
        if not entry:
            return {"interrupted": False}
        proc: subprocess.Popen[str] = entry["proc"]
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            try:
                proc.kill()
            except OSError:
                pass
        return {"interrupted": True, "pid": proc.pid}

    def close(self, session_id: Optional[str] = None) -> None:
        with self._lock:
            keys = [session_id] if session_id else list(self._processes.keys())
        for k in keys:
            if k:
                self.interrupt(k)


def _mcp_call(
    client: httpx.Client,
    url: str,
    headers: dict[str, str],
    req_id: int,
    tool_name: str,
    arguments: dict[str, Any],
) -> dict[str, Any]:
    resp = client.post(
        f"{url}/api/bridge/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        },
    )
    resp.raise_for_status()
    payload = resp.json()
    result = payload.get("result", {})
    if result.get("isError"):
        raise RuntimeError(str(result.get("content")))
    return result.get("structuredContent", {})


def _main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--session", required=True)
    args = parser.parse_args()

    token = os.environ.get("WEB_PLAN_AGENT_TOKEN", "")
    if not token:
        return 2
    base = args.url.rstrip("/")
    headers = {
        "Authorization": f"Bearer {token}",
        "X-WebPlan-Session": args.session,
        "Content-Type": "application/json",
    }

    with httpx.Client(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
        client.post(
            f"{base}/api/bridge/handshake",
            headers=headers,
            json={
                "agent_id": "studio_test_agent",
                "client_name": "scripted-test-agent",
                "client_version": "1.0",
                "transport": "mcp-http",
            },
        ).raise_for_status()

        ctx = _mcp_call(
            client, base, headers, 1, "get_project_context", {"include_global_context": True, "include_history": True}
        )
        proj = ctx["project"]
        slug = proj["slug"]
        name = proj["display_name"]

        # Question 1: single_choice
        ans1 = _mcp_call(
            client,
            base,
            headers,
            2,
            "ask_user",
            {
                "question_type": "single_choice",
                "topic": "target_pengguna",
                "prompt": f"Siapa pengunjung utama untuk {name}?",
                "helper_text": "Pilih satu kelompok paling dominan.",
                "options": [
                    {"id": "pelanggan", "label": "Pelanggan / Masyarakat Umum", "description": "Pengunjung luar yang mencari informasi"},
                    {"id": "tim", "label": "Tim Internal", "description": "Pegawai atau anggota komunitas"},
                ],
            },
        )

        # Show AI recommendation (non-approved proposal)
        _mcp_call(
            client,
            base,
            headers,
            3,
            "show_recommendation",
            {
                "title": "Arah Visual Hangat & Bersih",
                "summary": "Berdasarkan target pengguna, tampilan editorial terang dengan kontras tinggi direkomendasikan.",
                "recommended_option": "Tema Hangat Editorial (Alabaster + Teal)",
                "rationale": "Mudah dibaca di layar HP dan terasa terpercaya untuk pemula.",
                "alternatives": ["Minimalis Monokrom", "Gelap Modern"],
                "affected_documents": ["06-visual-direction.md", "08-design-system.md"],
            },
        )

        # Question 2: free text / correction test
        ans2 = _mcp_call(
            client,
            base,
            headers,
            4,
            "ask_user",
            {
                "question_type": "text",
                "topic": "ide_dan_tujuan",
                "prompt": "Apa tujuan utama yang harus langsung terlihat di halaman pertama?",
                "helper_text": "Tulis singkat dengan bahasa sehari-hari.",
            },
        )

        # Confirmation summary
        conf = _mcp_call(
            client,
            base,
            headers,
            5,
            "request_confirmation",
            {
                "title": "Konfirmasi Ringkasan Awal",
                "summary": "Mohon periksa ringkasan jawaban sebelum saya menulis draf dokumen.",
                "items": [
                    f"Target pengguna: {', '.join(ans1.get('selected_options', [])) or ans1.get('free_text', 'Umum')}",
                    f"Tujuan halaman utama: {ans2.get('free_text', 'Informasi utama')}",
                ],
                "confirmation_type": "summary",
            },
        )

        # Save decision proposal (strictly PROPOSED)
        _mcp_call(
            client,
            base,
            headers,
            6,
            "save_project_decision",
            {
                "topic": "Arah Visual Proyek",
                "proposal": "Tema Hangat Editorial",
                "rationale": "Ramah pembaca di perangkat mobile",
                "affected_documents": ["06-visual-direction.md", "08-design-system.md"],
                "info_status": "proposed",
            },
        )

        # Update 01-project-brief.md via Document Engine (never DISETUJUI!)
        brief_md = (
            "# 01 — Project Brief (Formulir Ide Proyek)\n\n"
            "- **Status:** `MENUNGGU PERSETUJUAN`\n"
            "- **Tier:** Wajib (`Lite`, `Standard`, `Full`)\n"
            "- **Terakhir diperbarui:** `2026-12-06`\n\n"
            "## Bagian A — Input Pengguna\n\n"
            f"- **Nama website/app:** {name}\n"
            f"- **Ide:** {proj.get('idea_summary') or ans2.get('free_text') or 'Website profil dan informasi layanan.'}\n"
            f"- **Konfirmasi Ringkasan:** {'Disetujui' if conf.get('confirmed') else 'Perlu revisi'}\n\n"
            "## Bagian B — Output Spesifikasi (Diisi AI)\n\n"
            f"- **Ringkasan Eksekutif:** `[FAKTA]` Website {name} dibangun untuk {ans2.get('free_text') or 'menyajikan layanan utama'}.\n"
            "- **Status Label:** `[REKOMENDASI AI]` Menggunakan struktur ringkas Tier Lite.\n"
        )
        _mcp_call(
            client,
            base,
            headers,
            7,
            "update_project_document",
            {
                "relative_path": "01-project-brief.md",
                "content": brief_md,
                "status": "MENUNGGU PERSETUJUAN",
                "summary": f"Draf project brief untuk {slug}",
            },
        )
        _mcp_call(
            client,
            base,
            headers,
            8,
            "update_project_state",
            {
                "current_stage": "Desain",
                "current_topic": "arah_visual",
                "summary": "Tahap Discovery selesai dan menunggu persetujuan pengguna.",
                "next_step": "Tinjau 01-project-brief.md dan setujui jika sudah sesuai.",
            },
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
