# Panduan Integrasi AI Agent (Connect Mode, Launch Mode, dan Agent Adapter)

Web Plan Studio mendukung dua mode integrasi agent di atas satu kontrak komunikasi internal yang sama (`AgentAdapter` + `AgentToolService` + MCP JSON-RPC 2.0).

## 1. Connect Existing Agent (Direkomendasikan untuk Pemula & AI IDE)

Gunakan mode ini jika Anda sudah membuka **Antigravity**, **Cursor**, **Claude Code**, **OpenAI Codex**, atau **Gemini CLI**.

### Cara Kerja
1. Di halaman **Hubungkan AI Agent**, pilih tab **1. Connect Existing Agent**.
2. Studio menerbitkan token agent terikat satu sesi (`agent_token_hash` disimpan di SQLite, tidak pernah disimpan plaintext).
3. Studio menampilkan dua opsi konfigurasi MCP standar:
   - **MCP Streamable HTTP:** mengarah langsung ke `http://127.0.0.1:<port>/api/bridge/mcp` dengan header `Authorization: Bearer <token>` dan `X-WebPlan-Session: <session_id>`.
   - **MCP Stdio Bridge:** menjalankan `.venv\Scripts\python.exe -B -m web_plan_studio mcp-server --url ... --session ...` dengan token dikirim melalui environment variable `WEB_PLAN_AGENT_TOKEN`.
4. Pasang konfigurasi ke AI IDE/CLI Anda, lalu kirim **Pesan Pembuka** yang tersedia di UI.

---

## 2. Launch Agent (Subprocess Terkelola)

Gunakan mode ini jika agent CLI sudah terpasang **dan sudah terautentikasi** di komputer Anda.

### Keadaan Deteksi Nyata di Sistem
Adapter memeriksa kondisi nyata secara jujur:
- **`claude_code` (`ClaudeCodeAdapter`):**
  - Mendeteksi `claude` / `claude.exe` di `PATH` atau `%USERPROFILE%\.local\bin\claude.exe`.
  - Memeriksa versi (`claude --version`) serta status login (`claude auth status` atau `ANTHROPIC_API_KEY`).
  - Bila executable ada tetapi belum login (`"loggedIn": false`), status dilaporkan **`installed_unauthenticated`** dan tombol Launch dinonaktifkan dengan instruksi menjalankan `claude auth login`.
  - Saat dijalankan, Launch Mode menulis `--mcp-config` sementara di `.web-plan-studio/mcp-configs/`, mengizinkan hanya tool `mcp__web-plan-studio__*`, memblokir tool modifikasi kode/shell (`Bash,Edit,Write,NotebookEdit`), memakai `shell=False`, serta menyaring token/secret dari log.
- **`codex_cli` & `gemini_cli`:**
  - Mendeteksi keberadaan binary dan versi nyata. Bila belum terpasang, dilaporkan **`not_installed`**. Bila terpasang, dilaporkan untuk Connect Mode (MCP) tanpa mengklaim fitur yang belum diverifikasi.
- **`studio_test_agent`:**
  - Test double berbasis subprocess nyata hanya diaktifkan saat `--enable-test-agent` (atau `enable_test_agent=True`) untuk pengujian otomatis dua arah.

---

## 3. Daftar 10 Agent Tools (MCP)

| Tool | Fungsi | Batas Keamanan |
|---|---|---|
| `ask_user` | Mengirim pertanyaan ke browser & menunggu jawaban pengguna | Tidak jalan jika sesi `stopped` |
| `show_recommendation` | Menampilkan saran AI ke pengguna | Selalu berstatus `PROPOSED` |
| `request_confirmation` | Meminta persetujuan eksplisit atas ringkasan/draf | Menunggu klik manusia di UI |
| `update_project_state` | Memperbarui tahap & checkpoint ringkasan sesi | Tidak mengubah approval dokumen |
| `save_project_decision` | Mencatat usulan keputusan + event `PROPOSED` di `15-decision-log.md` | Agent dilarang menulis status `APPROVED` |
| `update_project_document` | Memperbarui file Markdown + `PROGRESS.md` | Agent dilarang set `DISETUJUI`; deteksi konflik 409 & blok secret |
| `get_project_context` | Mengambil konteks proyek, global context, & riwayat jawaban | Untuk pemulihan sesi/reconnect |
| `get_document_status` | Memeriksa status, placeholder, dan kelengkapan dokumen | Read-only |
| `request_validation` | Menjalankan validator, readiness, traceability, & lifecycle | Read-only via `CoreAdapter` |
| `request_handoff` | Pratinjau kesiapan handoff | Read-only; tidak pernah membuat paket tanpa aksi pengguna |

---

## 4. Menambah Adapter Agent Baru

Implementasikan subclass `AgentAdapter` di `web_plan_studio/agents/base.py`:
- `capabilities()`: nyatakan secara akurat `supports_connect`, `supports_launch`, `supports_tool_calling`, `supports_streaming`, `supports_interrupt`, `supports_resume`.
- `detect()`: lakukan deteksi nyata executable, versi, dan status autentikasi. Jangan memalsukan status `available`.
- `connect()`, `launch()`, `send_message()`, `receive_event()`, `interrupt()`, `close()`.
- Daftarkan adapter di `web_plan_studio/agents/registry.py`.
