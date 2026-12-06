"""Live localhost integration tests for Connect Mode (MCP stdio & HTTP) and Launch Mode (subprocess)."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

import httpx
import uvicorn

from web_plan_studio.api.app import create_app
from web_plan_studio.config import StudioConfig
from tests.studio.helpers import REPO_ROOT, cleanup_studio_env, make_studio_env


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _LiveStudioServer:
    def __init__(self, cfg: StudioConfig, token: str) -> None:
        self.port = _free_port()
        cfg.port = self.port
        self.app = create_app(cfg, studio_token=token)
        self.config = uvicorn.Config(self.app, host="127.0.0.1", port=self.port, log_level="warning")
        self.server = uvicorn.Server(self.config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def start(self) -> None:
        self.thread.start()
        deadline = time.time() + 10.0
        while time.time() < deadline:
            try:
                r = httpx.get(f"{self.base_url}/api/health", timeout=1.0)
                if r.status_code == 200:
                    return
            except httpx.HTTPError:
                time.sleep(0.1)
        raise RuntimeError("Live Studio server failed to start in time.")

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=6.0)


class StudioLiveIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, _, _, self.token = make_studio_env(
            enable_test_agent=True, question_timeout_seconds=20.0
        )
        self.srv = _LiveStudioServer(self.cfg, self.token)
        self.srv.start()
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def tearDown(self) -> None:
        self.srv.stop()
        cleanup_studio_env(self.tmp)

    def _create_project(self, slug: str) -> tuple[str, str]:
        r = httpx.post(
            f"{self.srv.base_url}/api/projects",
            headers=self.headers,
            json={
                "slug": slug,
                "display_name": f"Proyek {slug}",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Website katalog kue tradisional dengan pesanan WhatsApp",
                "confirmed": True,
                "confirmation_phrase": f"CREATE {slug}",
            },
            timeout=10.0,
        )
        self.assertEqual(r.status_code, 200, r.text)
        data = r.json()
        return data["project"]["slug"], data["session"]["id"]

    def test_connect_mode_real_mcp_stdio_bridge_two_way_flow(self) -> None:
        slug, sess_id = self._create_project("connect-stdio")
        prep = httpx.post(
            f"{self.srv.base_url}/api/agents/connect",
            headers=self.headers,
            json={"session_id": sess_id, "agent_id": "mcp_generic"},
            timeout=10.0,
        )
        self.assertEqual(prep.status_code, 200, prep.text)
        stdio_cfg = json.loads(prep.json()["setup"]["mcp_stdio_config_json"])["mcpServers"]["web-plan-studio"]

        env = dict(os.environ)
        env.update(stdio_cfg["env"])
        env["PYTHONPATH"] = str(REPO_ROOT)

        proc = subprocess.Popen(
            [sys.executable, *stdio_cfg["args"]],
            cwd=stdio_cfg["cwd"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
            shell=False,
        )
        try:
            assert proc.stdin and proc.stdout
            # 1. MCP initialize
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) + "\n")
            proc.stdin.flush()
            init_resp = json.loads(proc.stdout.readline())
            self.assertEqual(init_resp["result"]["serverInfo"]["name"], "web-plan-studio")

            # 2. Send ask_user via stdio MCP (blocks until browser answers)
            proc.stdin.write(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "ask_user",
                            "arguments": {
                                "question_type": "single_choice",
                                "topic": "target_pengguna",
                                "prompt": "Siapa pembeli utama kue Anda?",
                                "options": [{"id": "warga", "label": "Warga Sekitar"}],
                            },
                        },
                    }
                )
                + "\n"
            )
            proc.stdin.flush()

            # 3. Poll session from browser perspective until active_question appears
            active_q = None
            deadline = time.time() + 10.0
            while time.time() < deadline:
                snap = httpx.get(
                    f"{self.srv.base_url}/api/sessions/{sess_id}",
                    headers=self.headers,
                    timeout=5.0,
                ).json()
                if snap["active_question"]:
                    active_q = snap["active_question"]
                    break
                time.sleep(0.1)
            self.assertIsNotNone(active_q)
            self.assertEqual(active_q["prompt"], "Siapa pembeli utama kue Anda?")

            # 4. Submit answer from browser
            ans_resp = httpx.post(
                f"{self.srv.base_url}/api/sessions/{sess_id}/answers",
                headers=self.headers,
                json={
                    "question_id": active_q["id"],
                    "answer_kind": "choice",
                    "selected_options": ["Warga Sekitar"],
                    "free_text": "Ibu rumah tangga dan pekerja kantor",
                },
                timeout=5.0,
            )
            self.assertEqual(ans_resp.status_code, 200, ans_resp.text)

            # 5. Stdio MCP receives the exact browser answer
            tool_resp = json.loads(proc.stdout.readline())
            structured = tool_resp["result"]["structuredContent"]
            self.assertEqual(structured["selected_options"], ["Warga Sekitar"])
            self.assertEqual(structured["free_text"], "Ibu rumah tangga dan pekerja kantor")
        finally:
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
            proc.terminate()
            proc.wait(timeout=5)

    def test_launch_mode_real_subprocess_two_way_interview_and_document_write(self) -> None:
        slug, sess_id = self._create_project("launch-e2e")
        launch_resp = httpx.post(
            f"{self.srv.base_url}/api/agents/launch",
            headers=self.headers,
            json={"session_id": sess_id, "agent_id": "studio_test_agent", "confirmed": True},
            timeout=10.0,
        )
        self.assertEqual(launch_resp.status_code, 200, launch_resp.text)

        answered_count = 0
        deadline = time.time() + 20.0
        while time.time() < deadline:
            snap = httpx.get(
                f"{self.srv.base_url}/api/sessions/{sess_id}",
                headers=self.headers,
                timeout=5.0,
            ).json()
            q = snap["active_question"]
            if q:
                if q["question_type"] == "single_choice":
                    payload = {
                        "question_id": q["id"],
                        "answer_kind": "choice",
                        "selected_options": ["Pelanggan / Masyarakat Umum"],
                        "free_text": "",
                    }
                elif q["question_type"] == "text":
                    payload = {
                        "question_id": q["id"],
                        "answer_kind": "text",
                        "selected_options": [],
                        "free_text": "Menampilkan katalog kue dan tombol pesan WhatsApp",
                    }
                else:
                    payload = {
                        "question_id": q["id"],
                        "answer_kind": "confirm",
                        "selected_options": ["Setuju & Lanjutkan"],
                        "free_text": "Sudah sesuai",
                    }
                r_ans = httpx.post(
                    f"{self.srv.base_url}/api/sessions/{sess_id}/answers",
                    headers=self.headers,
                    json=payload,
                    timeout=5.0,
                )
                self.assertEqual(r_ans.status_code, 200)
                answered_count += 1

            if answered_count >= 3 and snap["connection"] and snap["connection"]["status"] == "stopped":
                break
            time.sleep(0.15)

        self.assertEqual(answered_count, 3)

        # Verify Markdown draft was written and agent execution record was closed cleanly
        doc = httpx.get(
            f"{self.srv.base_url}/api/projects/{slug}/documents/01-project-brief.md",
            headers=self.headers,
            timeout=5.0,
        ).json()
        self.assertEqual(doc["status"], "MENUNGGU PERSETUJUAN")
        self.assertIn("katalog kue dan tombol pesan WhatsApp", doc["content"])

        snap = httpx.get(
            f"{self.srv.base_url}/api/sessions/{sess_id}",
            headers=self.headers,
            timeout=5.0,
        ).json()
        self.assertTrue(len(snap["executions"]) >= 1)
        self.assertEqual(snap["executions"][0]["exit_code"], 0)


if __name__ == "__main__":
    unittest.main()
