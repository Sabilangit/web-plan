# Developer Setup & Arsitektur — Web Plan Studio

## Pemisahan Tanggung Jawab

| Lapisan | Lokasi | Tanggung Jawab |
|---|---|---|
| **Frontend UI** | `studio-ui/` | React + TypeScript + Vite SPA, tipe pertanyaan, SSE stream, state UI |
| **Backend API** | `web_plan_studio/api/` | FastAPI routes, middleware keamanan, auth bootstrap, bridge HTTP/MCP |
| **Session Manager** | `web_plan_studio/session_manager.py` | SQLite persistence, Q&A, EventBus SSE replay, recovery |
| **Agent Bridge & Adapters** | `web_plan_studio/mcp_server.py`, `agents/` | MCP JSON-RPC 2.0 (stdio & HTTP), Registry, Claude/Codex/Gemini/Connect/Test adapters |
| **Agent Tools** | `web_plan_studio/agent_tools.py` | 10 tool tervalidasi dengan batas otorisasi manusia vs AI |
| **Planning Orchestrator** | `web_plan_studio/orchestrator.py` | 15 topik wawancara sesuai tier, rekomendasi tier, recovery context |
| **Document Engine** | `web_plan_studio/document_engine.py` | Pembacaan/penulisan Markdown aman, `PROGRESS.md` & `15-decision-log.md` sync, deteksi konflik 409 |
| **Core Adapter** | `web_plan_studio/core_adapter.py` | Pemanggilan langsung modul `scripts/web_plan_*.py` tanpa duplikasi logika |
| **Security Layer** | `web_plan_studio/security.py` | Token, Host/Origin, path traversal/symlink guard, secret redactor, subprocess validator |

## Mode Pengembangan (Hot Reload)

Jalankan dua proses di terminal terpisah:

Terminal 1 (Backend FastAPI mode dev):
```powershell
.\.venv\Scripts\python.exe -B -m web_plan_studio start --dev --no-browser
```

Terminal 2 (Vite dev server):
```powershell
cd studio-ui
npm.cmd run dev
```

Lalu buka URL bootstrap dari output Terminal 1 atau proxy dev di `http://127.0.0.1:5173/?bootstrap=<TOKEN_DARI_TERMINAL_1>`.

## Menjalankan Seluruh Pengujian

```powershell
# 1. Regression Web Plan Core (pastikan TEMP & TMP resolved jika Windows 8.3 aktif)
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v

# 2. Studio Backend, Security, Integration & E2E
.\.venv\Scripts\python.exe -B -m unittest discover -s tests/studio -v

# 3. Frontend Typecheck, Build, dan Vitest
cd studio-ui
npm.cmd run typecheck
npm.cmd test -- --run
npm.cmd run build
```
