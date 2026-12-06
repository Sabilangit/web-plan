"""Tests for AgentRegistry, honest detection, real Claude CLI probe, and MCP protocol."""

from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from web_plan_studio.agents.claude_cli import _find_claude_executable
from tests.studio.helpers import cleanup_studio_env, make_studio_env


class StudioAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp, self.cfg, self.app, self.client, self.token = make_studio_env()
        self.csrf = self.client.post("/api/auth/bootstrap", json={"token": self.token}).json()["csrf_token"]

    def tearDown(self) -> None:
        cleanup_studio_env(self.tmp, self.client)

    def test_honest_agent_detection_never_fakes_uninstalled_agents(self) -> None:
        res = self.client.get("/api/agents", headers={"Authorization": f"Bearer {self.token}"})
        self.assertEqual(res.status_code, 200)
        agents = {a["agent_id"]: a for a in res.json()["agents"]}

        self.assertIn("mcp_generic", agents)
        self.assertEqual(agents["mcp_generic"]["status"], "available")

        if shutil.which("codex") is None:
            self.assertEqual(agents["codex_cli"]["status"], "not_installed")
        if shutil.which("gemini") is None:
            self.assertEqual(agents["gemini_cli"]["status"], "not_installed")

        claude_exe = _find_claude_executable()
        if claude_exe is not None:
            self.assertIn(agents["claude_code"]["status"], ("available", "installed_unauthenticated"))
            self.assertIsNotNone(agents["claude_code"]["version"])
            # When unauthenticated, launching Claude MUST refuse clearly rather than claiming success
            if agents["claude_code"]["auth_status"] == "unauthenticated":
                proj_res = self.client.post(
                    "/api/projects",
                    headers={"X-CSRF-Token": self.csrf},
                    json={
                        "slug": "claude-probe",
                        "display_name": "Claude Probe",
                        "tier": "Lite",
                        "privacy_mode": "local-only",
                        "idea_summary": "Web portofolio",
                        "confirmed": True,
                        "confirmation_phrase": "CREATE claude-probe",
                    },
                )
                sess_id = proj_res.json()["session"]["id"]
                launch_res = self.client.post(
                    "/api/agents/launch",
                    headers={"X-CSRF-Token": self.csrf},
                    json={"session_id": sess_id, "agent_id": "claude_code", "confirmed": True},
                )
                self.assertEqual(launch_res.status_code, 400)
                self.assertIn("login", launch_res.json()["detail"].lower())

    def test_mcp_json_rpc_initialize_and_tools_list_and_request_validation(self) -> None:
        proj_res = self.client.post(
            "/api/projects",
            headers={"X-CSRF-Token": self.csrf},
            json={
                "slug": "mcp-proto",
                "display_name": "MCP Proto",
                "tier": "Lite",
                "privacy_mode": "local-only",
                "idea_summary": "Landing page",
                "confirmed": True,
                "confirmation_phrase": "CREATE mcp-proto",
            },
        )
        sess_id = proj_res.json()["session"]["id"]
        services = self.app.state.services
        agent_tok = services.sessions.rotate_agent_token(sess_id)
        headers = {"Authorization": f"Bearer {agent_tok}", "X-WebPlan-Session": sess_id}

        r_init = self.client.post(
            "/api/bridge/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"clientInfo": {"name": "unittest-mcp", "version": "1.0"}},
            },
        )
        self.assertEqual(r_init.status_code, 200)
        self.assertEqual(r_init.json()["result"]["serverInfo"]["name"], "web-plan-studio")

        r_list = self.client.post(
            "/api/bridge/mcp",
            headers=headers,
            json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        )
        tool_names = {t["name"] for t in r_list.json()["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {
                "ask_user",
                "show_recommendation",
                "request_confirmation",
                "update_project_state",
                "save_project_decision",
                "update_project_document",
                "get_project_context",
                "get_document_status",
                "request_validation",
                "request_handoff",
            },
        )

        # Call request_handoff via MCP -> returns read-only preview, does NOT create folder
        r_handoff = self.client.post(
            "/api/bridge/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "request_handoff", "arguments": {"destination_name": "mcp-out"}},
            },
        )
        self.assertEqual(r_handoff.status_code, 200)
        self.assertEqual(r_handoff.json()["result"]["structuredContent"]["readiness"], "BLOCKED")
        self.assertFalse((self.cfg.handoff_root / "mcp-out").exists())


if __name__ == "__main__":
    unittest.main()
