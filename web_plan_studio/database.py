"""SQLite storage and schema migrations for Web Plan Studio."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


SCHEMA_VERSION = 2

MIGRATION_V1_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    tier TEXT NOT NULL CHECK(tier IN ('Lite', 'Standard', 'Full')),
    privacy_mode TEXT NOT NULL CHECK(privacy_mode IN ('local-only', 'private-git', 'public-git')),
    root_path TEXT NOT NULL,
    idea_summary TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    status TEXT NOT NULL CHECK(status IN ('created', 'waiting_agent', 'active', 'paused', 'stopped', 'completed', 'error')),
    mode TEXT NOT NULL CHECK(mode IN ('connect', 'launch', 'manual')),
    agent_id TEXT,
    current_topic TEXT NOT NULL DEFAULT 'ide_dan_tujuan',
    current_stage TEXT NOT NULL DEFAULT 'Discovery',
    questions_asked_count INTEGER NOT NULL DEFAULT 0,
    questions_answered_count INTEGER NOT NULL DEFAULT 0,
    summary_checkpoint TEXT NOT NULL DEFAULT '',
    agent_token_hash TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_connections (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL,
    mode TEXT NOT NULL CHECK(mode IN ('connect', 'launch')),
    status TEXT NOT NULL CHECK(status IN ('pending', 'connected', 'running', 'paused', 'disconnected', 'stopped', 'error')),
    transport TEXT NOT NULL,
    capabilities_json TEXT NOT NULL DEFAULT '{}',
    last_heartbeat_at TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS interview_questions (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    topic TEXT NOT NULL,
    question_type TEXT NOT NULL CHECK(question_type IN ('single_choice', 'multiple_choice', 'text', 'confirmation', 'recommendation', 'info')),
    prompt TEXT NOT NULL,
    helper_text TEXT NOT NULL DEFAULT '',
    options_json TEXT NOT NULL DEFAULT '[]',
    allow_free_text INTEGER NOT NULL DEFAULT 1,
    allow_dont_know INTEGER NOT NULL DEFAULT 1,
    allow_recommendation INTEGER NOT NULL DEFAULT 1,
    allow_other INTEGER NOT NULL DEFAULT 1,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL CHECK(status IN ('pending', 'answered', 'cancelled', 'timed_out')),
    created_at TEXT NOT NULL,
    answered_at TEXT
);

CREATE TABLE IF NOT EXISTS interview_answers (
    id TEXT PRIMARY KEY,
    question_id TEXT NOT NULL REFERENCES interview_questions(id) ON DELETE CASCADE,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    answer_kind TEXT NOT NULL CHECK(answer_kind IN ('choice', 'multiple', 'text', 'dont_know', 'request_recommendation', 'other', 'confirm', 'revise', 'reject')),
    selected_options_json TEXT NOT NULL DEFAULT '[]',
    free_text TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS conversation_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    actor TEXT NOT NULL,
    payload_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS project_decisions (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    session_id TEXT REFERENCES sessions(id) ON DELETE SET NULL,
    decision_code TEXT NOT NULL,
    topic TEXT NOT NULL,
    proposal TEXT NOT NULL,
    rationale TEXT NOT NULL DEFAULT '',
    impact TEXT NOT NULL DEFAULT '',
    affected_documents_json TEXT NOT NULL DEFAULT '[]',
    info_status TEXT NOT NULL CHECK(info_status IN ('confirmed', 'proposed', 'assumed', 'pending', 'rejected')),
    lifecycle_state TEXT NOT NULL CHECK(lifecycle_state IN ('PROPOSED', 'UNDER_REVIEW', 'APPROVED', 'REJECTED', 'SUPERSEDED')),
    approved_by TEXT,
    approval_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS document_snapshots (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    relative_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    status TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    actor TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_execution_records (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    agent_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    pid INTEGER,
    status TEXT NOT NULL,
    exit_code INTEGER,
    summary TEXT NOT NULL DEFAULT '',
    started_at TEXT NOT NULL,
    ended_at TEXT
);

CREATE INDEX IF NOT EXISTS idx_sessions_project ON sessions(project_id, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_questions_session ON interview_questions(session_id, sequence_no);
CREATE INDEX IF NOT EXISTS idx_events_session ON conversation_events(session_id, id);
CREATE INDEX IF NOT EXISTS idx_decisions_project ON project_decisions(project_id, created_at);
CREATE INDEX IF NOT EXISTS idx_snapshots_project_doc ON document_snapshots(project_id, relative_path, created_at DESC);
"""

MIGRATION_V2_SQL = """
CREATE TABLE IF NOT EXISTS reference_notes (
    scope TEXT NOT NULL CHECK(scope IN ('global', 'project')),
    project_slug TEXT NOT NULL DEFAULT '',
    filename TEXT NOT NULL,
    liked TEXT NOT NULL DEFAULT '',
    avoid TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    PRIMARY KEY (scope, project_slug, filename)
);
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


class StudioDatabase:
    """Thread-safe SQLite manager with versioned schema migrations."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 5000")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = self._connect()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def initialize(self) -> None:
        with self.connection() as conn:
            conn.executescript(MIGRATION_V1_SQL)
            conn.executescript(MIGRATION_V2_SQL)
            for ver in (1, SCHEMA_VERSION):
                row = conn.execute(
                    "SELECT version FROM schema_migrations WHERE version = ?",
                    (ver,),
                ).fetchone()
                if row is None:
                    conn.execute(
                        "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                        (ver, utc_now_iso()),
                    )

    def current_schema_version(self) -> int:
        with self.connection() as conn:
            row = conn.execute("SELECT MAX(version) AS v FROM schema_migrations").fetchone()
            return int(row["v"]) if row and row["v"] is not None else 0
