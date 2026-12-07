"""Persistent session, Q&A, SSE EventBus, and recovery management."""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from typing import Any, Optional

from .database import StudioDatabase, json_dumps, utc_now_iso
from .security import generate_token, hash_token


class SessionNotFoundError(Exception):
    """Raised when a requested session or question cannot be found."""


class SessionStateError(Exception):
    """Raised when an operation violates session state rules."""


class SessionEventBus:
    """In-process async fan-out bus supporting SSE subscribers and question waiters."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue[dict[str, Any]]]]] = {}
        self._answer_waiters: dict[str, tuple[asyncio.AbstractEventLoop, asyncio.Future[dict[str, Any]]]] = {}

    def subscribe(
        self, session_id: str, loop: asyncio.AbstractEventLoop
    ) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=256)
        with self._lock:
            self._subscribers.setdefault(session_id, []).append((loop, queue))
        return queue

    def unsubscribe(
        self, session_id: str, queue: asyncio.Queue[dict[str, Any]]
    ) -> None:
        with self._lock:
            entries = self._subscribers.get(session_id, [])
            self._subscribers[session_id] = [(lp, q) for lp, q in entries if q is not queue]

    def publish(self, session_id: str, event: dict[str, Any]) -> None:
        with self._lock:
            entries = list(self._subscribers.get(session_id, []))
        for loop, queue in entries:
            if loop.is_closed():
                continue
            try:
                loop.call_soon_threadsafe(self._offer_nonblocking, queue, event)
            except RuntimeError:
                pass

    @staticmethod
    def _offer_nonblocking(
        queue: asyncio.Queue[dict[str, Any]], event: dict[str, Any]
    ) -> None:
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(event)
        except asyncio.QueueFull:
            pass

    def register_answer_waiter(
        self, question_id: str, loop: asyncio.AbstractEventLoop
    ) -> asyncio.Future[dict[str, Any]]:
        fut = loop.create_future()
        with self._lock:
            self._answer_waiters[question_id] = (loop, fut)
        return fut

    def resolve_answer_waiter(self, question_id: str, answer: dict[str, Any]) -> None:
        with self._lock:
            entry = self._answer_waiters.pop(question_id, None)
        if not entry:
            return
        loop, fut = entry
        if not loop.is_closed():
            try:
                loop.call_soon_threadsafe(self._set_result_safe, fut, answer)
            except RuntimeError:
                pass

    def cancel_session_waiters(self, question_ids: list[str], reason: str) -> None:
        with self._lock:
            entries = [
                (qid, self._answer_waiters.pop(qid, None))
                for qid in question_ids
            ]
        for _, entry in entries:
            if not entry:
                continue
            loop, fut = entry
            if not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(
                        self._set_exception_safe, fut, SessionStateError(reason)
                    )
                except RuntimeError:
                    pass

    @staticmethod
    def _set_result_safe(fut: asyncio.Future[dict[str, Any]], value: dict[str, Any]) -> None:
        if not fut.done():
            fut.set_result(value)

    @staticmethod
    def _set_exception_safe(fut: asyncio.Future[dict[str, Any]], exc: Exception) -> None:
        if not fut.done():
            fut.set_exception(exc)


class SessionManager:
    """Coordinates persistent projects, sessions, questions, answers, events, and decisions."""

    def __init__(self, db: StudioDatabase) -> None:
        self.db = db
        self.bus = SessionEventBus()

    # ---------- Projects ----------

    def upsert_project(
        self,
        slug: str,
        display_name: str,
        tier: str,
        privacy_mode: str,
        root_path: str,
        idea_summary: str = "",
        status: str = "active",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT * FROM projects WHERE slug = ?", (slug,)
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE projects
                    SET display_name = ?, tier = ?, privacy_mode = ?, root_path = ?,
                        idea_summary = COALESCE(NULLIF(?, ''), idea_summary),
                        status = ?, updated_at = ?
                    WHERE slug = ?
                    """,
                    (
                        display_name,
                        tier,
                        privacy_mode,
                        root_path,
                        idea_summary,
                        status,
                        now,
                        slug,
                    ),
                )
                row = conn.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
            else:
                project_id = f"proj_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO projects
                    (id, slug, display_name, tier, privacy_mode, root_path, idea_summary, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        slug,
                        display_name,
                        tier,
                        privacy_mode,
                        root_path,
                        idea_summary,
                        status,
                        now,
                        now,
                    ),
                )
                row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
        return dict(row)

    def get_project_by_slug(self, slug: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
            return dict(row) if row else None

    def get_project_by_id(self, project_id: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
            return dict(row) if row else None

    def list_projects(self) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
            return [dict(r) for r in rows]

    def update_project_meta(
        self,
        slug: str,
        *,
        display_name: Optional[str] = None,
        idea_summary: Optional[str] = None,
        status: Optional[str] = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        updates: list[str] = ["updated_at = ?"]
        params: list[Any] = [now]
        if display_name is not None:
            updates.append("display_name = ?")
            params.append(display_name.strip())
        if idea_summary is not None:
            updates.append("idea_summary = ?")
            params.append(idea_summary.strip())
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        params.append(slug)
        with self.db.connection() as conn:
            cur = conn.execute(
                f"UPDATE projects SET {', '.join(updates)} WHERE slug = ?",
                tuple(params),
            )
            if cur.rowcount == 0:
                raise SessionNotFoundError(f"Proyek '{slug}' tidak ditemukan.")
            row = conn.execute("SELECT * FROM projects WHERE slug = ?", (slug,)).fetchone()
        return dict(row)

    # ---------- Sessions ----------

    def create_session(
        self,
        project_id: str,
        mode: str = "connect",
        agent_id: Optional[str] = None,
    ) -> tuple[dict[str, Any], str]:
        """Create a new interview session and return (session_dict, raw_agent_token)."""
        session_id = f"sess_{uuid.uuid4().hex[:16]}"
        agent_token = generate_token(32)
        agent_token_hash = hash_token(agent_token)
        now = utc_now_iso()
        initial_status = "waiting_agent" if mode in ("connect", "launch") else "active"
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO sessions
                (id, project_id, status, mode, agent_id, current_topic, current_stage,
                 questions_asked_count, questions_answered_count, summary_checkpoint,
                 agent_token_hash, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'ide_dan_tujuan', 'Discovery', 0, 0, '', ?, ?, ?)
                """,
                (
                    session_id,
                    project_id,
                    initial_status,
                    mode,
                    agent_id,
                    agent_token_hash,
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        session = self._clean_session_row(dict(row))
        self.append_event(
            session_id,
            "session.created",
            "system",
            {"mode": mode, "agent_id": agent_id, "status": initial_status},
        )
        return session, agent_token

    @staticmethod
    def _clean_session_row(row: dict[str, Any]) -> dict[str, Any]:
        row.pop("agent_token_hash", None)
        return row

    def get_session(self, session_id: str) -> dict[str, Any]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if not row:
                raise SessionNotFoundError(f"Sesi '{session_id}' tidak ditemukan.")
            return self._clean_session_row(dict(row))

    def get_session_token_hash(self, session_id: str) -> Optional[str]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT agent_token_hash FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            return row["agent_token_hash"] if row else None

    def rotate_agent_token(self, session_id: str) -> str:
        agent_token = generate_token(32)
        token_hash = hash_token(agent_token)
        now = utc_now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                "UPDATE sessions SET agent_token_hash = ?, updated_at = ? WHERE id = ?",
                (token_hash, now, session_id),
            )
            if cur.rowcount == 0:
                raise SessionNotFoundError(f"Sesi '{session_id}' tidak ditemukan.")
        return agent_token

    def list_sessions_for_project(self, project_id: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM sessions WHERE project_id = ? ORDER BY updated_at DESC",
                (project_id,),
            ).fetchall()
            return [self._clean_session_row(dict(r)) for r in rows]

    def update_session(
        self,
        session_id: str,
        *,
        status: Optional[str] = None,
        mode: Optional[str] = None,
        agent_id: Optional[str] = None,
        current_topic: Optional[str] = None,
        current_stage: Optional[str] = None,
        summary_checkpoint: Optional[str] = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        updates: list[str] = ["updated_at = ?"]
        params: list[Any] = [now]
        if status is not None:
            updates.append("status = ?")
            params.append(status)
        if mode is not None:
            updates.append("mode = ?")
            params.append(mode)
        if agent_id is not None:
            updates.append("agent_id = ?")
            params.append(agent_id)
        if current_topic is not None:
            updates.append("current_topic = ?")
            params.append(current_topic)
        if current_stage is not None:
            updates.append("current_stage = ?")
            params.append(current_stage)
        if summary_checkpoint is not None:
            updates.append("summary_checkpoint = ?")
            params.append(summary_checkpoint)
        params.append(session_id)

        with self.db.connection() as conn:
            cur = conn.execute(
                f"UPDATE sessions SET {', '.join(updates)} WHERE id = ?",
                tuple(params),
            )
            if cur.rowcount == 0:
                raise SessionNotFoundError(f"Sesi '{session_id}' tidak ditemukan.")
            row = conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        session = self._clean_session_row(dict(row))
        self.append_event(
            session_id,
            "session.updated",
            "system",
            {
                "status": session["status"],
                "current_stage": session["current_stage"],
                "current_topic": session["current_topic"],
                "agent_id": session["agent_id"],
            },
        )
        return session

    def pause_session(self, session_id: str) -> dict[str, Any]:
        return self.update_session(session_id, status="paused")

    def resume_session(self, session_id: str) -> dict[str, Any]:
        return self.update_session(session_id, status="active")

    def stop_session(self, session_id: str, reason: str = "Dihentikan oleh pengguna") -> dict[str, Any]:
        with self.db.connection() as conn:
            pending = conn.execute(
                "SELECT id FROM interview_questions WHERE session_id = ? AND status = 'pending'",
                (session_id,),
            ).fetchall()
            pending_ids = [r["id"] for r in pending]
            if pending_ids:
                conn.execute(
                    "UPDATE interview_questions SET status = 'cancelled' WHERE session_id = ? AND status = 'pending'",
                    (session_id,),
                )
        self.bus.cancel_session_waiters(pending_ids, reason)
        session = self.update_session(session_id, status="stopped")
        self.append_event(session_id, "session.stopped", "user", {"reason": reason})
        return session

    # ---------- Agent Connections & Execution Records ----------

    def upsert_agent_connection(
        self,
        session_id: str,
        agent_id: str,
        mode: str,
        status: str,
        transport: str,
        capabilities: dict[str, Any],
        last_error: Optional[str] = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.db.connection() as conn:
            existing = conn.execute(
                "SELECT id FROM agent_connections WHERE session_id = ? AND agent_id = ? AND mode = ?",
                (session_id, agent_id, mode),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE agent_connections
                    SET status = ?, transport = ?, capabilities_json = ?,
                        last_heartbeat_at = ?, last_error = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        status,
                        transport,
                        json_dumps(capabilities),
                        now,
                        last_error,
                        now,
                        existing["id"],
                    ),
                )
                conn_id = existing["id"]
            else:
                conn_id = f"conn_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO agent_connections
                    (id, session_id, agent_id, mode, status, transport, capabilities_json, last_heartbeat_at, last_error, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        conn_id,
                        session_id,
                        agent_id,
                        mode,
                        status,
                        transport,
                        json_dumps(capabilities),
                        now,
                        last_error,
                        now,
                        now,
                    ),
                )
            row = conn.execute("SELECT * FROM agent_connections WHERE id = ?", (conn_id,)).fetchone()
        record = dict(row)
        record["capabilities"] = json.loads(record.pop("capabilities_json") or "{}")
        self.append_event(
            session_id,
            "agent.status",
            "system",
            {"agent_id": agent_id, "mode": mode, "status": status, "transport": transport, "last_error": last_error},
        )
        return record

    def get_latest_connection(self, session_id: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM agent_connections WHERE session_id = ? ORDER BY updated_at DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            if not row:
                return None
            record = dict(row)
            record["capabilities"] = json.loads(record.pop("capabilities_json") or "{}")
            return record

    def create_execution_record(
        self, session_id: str, agent_id: str, mode: str, pid: Optional[int], status: str, summary: str = ""
    ) -> dict[str, Any]:
        rec_id = f"exec_{uuid.uuid4().hex[:12]}"
        now = utc_now_iso()
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO agent_execution_records
                (id, session_id, agent_id, mode, pid, status, exit_code, summary, started_at, ended_at)
                VALUES (?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL)
                """,
                (rec_id, session_id, agent_id, mode, pid, status, summary, now),
            )
            row = conn.execute("SELECT * FROM agent_execution_records WHERE id = ?", (rec_id,)).fetchone()
        return dict(row)

    def finish_execution_record(
        self, rec_id: str, status: str, exit_code: Optional[int] = None, summary: Optional[str] = None
    ) -> None:
        now = utc_now_iso()
        with self.db.connection() as conn:
            conn.execute(
                """
                UPDATE agent_execution_records
                SET status = ?, exit_code = COALESCE(?, exit_code),
                    summary = COALESCE(?, summary), ended_at = ?
                WHERE id = ?
                """,
                (status, exit_code, summary, now, rec_id),
            )

    def list_execution_records(self, session_id: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM agent_execution_records WHERE session_id = ? ORDER BY started_at DESC",
                (session_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    # ---------- Events (with monotonic ID for SSE replay) ----------

    def append_event(
        self, session_id: str, event_type: str, actor: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                INSERT INTO conversation_events (session_id, event_type, actor, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, event_type, actor, json_dumps(payload), now),
            )
            event_id = cur.lastrowid
        event = {
            "id": event_id,
            "session_id": session_id,
            "event_type": event_type,
            "actor": actor,
            "payload": payload,
            "created_at": now,
        }
        self.bus.publish(session_id, event)
        return event

    def list_events(self, session_id: str, after_id: int = 0) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, session_id, event_type, actor, payload_json, created_at
                FROM conversation_events
                WHERE session_id = ? AND id > ?
                ORDER BY id ASC
                """,
                (session_id, after_id),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "session_id": r["session_id"],
                "event_type": r["event_type"],
                "actor": r["actor"],
                "payload": json.loads(r["payload_json"] or "{}"),
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # ---------- Questions & Answers ----------

    def create_question(
        self,
        session_id: str,
        *,
        question_type: str,
        prompt: str,
        topic: str,
        helper_text: str = "",
        options: Optional[list[dict[str, Any]]] = None,
        allow_free_text: bool = True,
        allow_dont_know: bool = True,
        allow_recommendation: bool = True,
        allow_other: bool = True,
        metadata: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        question_id = f"q_{uuid.uuid4().hex[:14]}"
        now = utc_now_iso()
        opts = options or []
        meta = metadata or {}
        with self.db.connection() as conn:
            session_row = conn.execute("SELECT status, questions_asked_count FROM sessions WHERE id = ?", (session_id,)).fetchone()
            if not session_row:
                raise SessionNotFoundError(f"Sesi '{session_id}' tidak ditemukan.")
            if session_row["status"] == "stopped":
                raise SessionStateError("Sesi sudah dihentikan dan tidak menerima pertanyaan baru.")
            seq = int(session_row["questions_asked_count"]) + 1
            conn.execute(
                """
                INSERT INTO interview_questions
                (id, session_id, sequence_no, topic, question_type, prompt, helper_text, options_json,
                 allow_free_text, allow_dont_know, allow_recommendation, allow_other, metadata_json,
                 status, created_at, answered_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, NULL)
                """,
                (
                    question_id,
                    session_id,
                    seq,
                    topic,
                    question_type,
                    prompt,
                    helper_text,
                    json_dumps(opts),
                    1 if allow_free_text else 0,
                    1 if allow_dont_know else 0,
                    1 if allow_recommendation else 0,
                    1 if allow_other else 0,
                    json_dumps(meta),
                    now,
                ),
            )
            conn.execute(
                """
                UPDATE sessions
                SET questions_asked_count = ?, current_topic = ?, status = CASE WHEN status = 'waiting_agent' THEN 'active' ELSE status END, updated_at = ?
                WHERE id = ?
                """,
                (seq, topic, now, session_id),
            )
            row = conn.execute("SELECT * FROM interview_questions WHERE id = ?", (question_id,)).fetchone()
        question = self._hydrate_question(dict(row))
        self.append_event(session_id, "question.asked", "agent", question)
        return question

    @staticmethod
    def _hydrate_question(row: dict[str, Any]) -> dict[str, Any]:
        row["options"] = json.loads(row.pop("options_json") or "[]")
        row["metadata"] = json.loads(row.pop("metadata_json") or "{}")
        row["allow_free_text"] = bool(row["allow_free_text"])
        row["allow_dont_know"] = bool(row["allow_dont_know"])
        row["allow_recommendation"] = bool(row["allow_recommendation"])
        row["allow_other"] = bool(row["allow_other"])
        return row

    def get_question(self, question_id: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM interview_questions WHERE id = ?", (question_id,)).fetchone()
            return self._hydrate_question(dict(row)) if row else None

    def get_active_question(self, session_id: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM interview_questions WHERE session_id = ? AND status = 'pending' ORDER BY sequence_no DESC LIMIT 1",
                (session_id,),
            ).fetchone()
            return self._hydrate_question(dict(row)) if row else None

    def list_qa_history(self, session_id: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            q_rows = conn.execute(
                "SELECT * FROM interview_questions WHERE session_id = ? ORDER BY sequence_no ASC",
                (session_id,),
            ).fetchall()
            a_rows = conn.execute(
                "SELECT * FROM interview_answers WHERE session_id = ? ORDER BY created_at ASC",
                (session_id,),
            ).fetchall()
        answers_by_q: dict[str, dict[str, Any]] = {}
        for a in a_rows:
            d = dict(a)
            d["selected_options"] = json.loads(d.pop("selected_options_json") or "[]")
            answers_by_q[d["question_id"]] = d
        history = []
        for q in q_rows:
            item = self._hydrate_question(dict(q))
            item["answer"] = answers_by_q.get(item["id"])
            history.append(item)
        return history

    def submit_answer(
        self,
        session_id: str,
        question_id: str,
        answer_kind: str,
        selected_options: Optional[list[str]] = None,
        free_text: str = "",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        answer_id = f"ans_{uuid.uuid4().hex[:14]}"
        sel = selected_options or []
        with self.db.connection() as conn:
            q_row = conn.execute(
                "SELECT * FROM interview_questions WHERE id = ? AND session_id = ?",
                (question_id, session_id),
            ).fetchone()
            if not q_row:
                raise SessionNotFoundError("Pertanyaan tidak ditemukan pada sesi ini.")
            if q_row["status"] != "pending":
                raise SessionStateError("Pertanyaan ini sudah dijawab atau dibatalkan.")
            conn.execute(
                """
                INSERT INTO interview_answers
                (id, question_id, session_id, answer_kind, selected_options_json, free_text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (answer_id, question_id, session_id, answer_kind, json_dumps(sel), free_text, now),
            )
            conn.execute(
                "UPDATE interview_questions SET status = 'answered', answered_at = ? WHERE id = ?",
                (now, question_id),
            )
            conn.execute(
                """
                UPDATE sessions
                SET questions_answered_count = questions_answered_count + 1, updated_at = ?
                WHERE id = ?
                """,
                (now, session_id),
            )
        answer = {
            "answer_id": answer_id,
            "question_id": question_id,
            "session_id": session_id,
            "answer_kind": answer_kind,
            "selected_options": sel,
            "free_text": free_text,
            "answered_at": now,
        }
        self.append_event(session_id, "question.answered", "user", answer)
        self.bus.resolve_answer_waiter(question_id, answer)
        return answer

    async def ask_and_wait_for_answer(
        self,
        session_id: str,
        *,
        question_type: str,
        prompt: str,
        topic: str,
        helper_text: str = "",
        options: Optional[list[dict[str, Any]]] = None,
        allow_free_text: bool = True,
        allow_dont_know: bool = True,
        allow_recommendation: bool = True,
        allow_other: bool = True,
        metadata: Optional[dict[str, Any]] = None,
        timeout_seconds: float = 1800.0,
    ) -> dict[str, Any]:
        loop = asyncio.get_running_loop()
        question = self.create_question(
            session_id,
            question_type=question_type,
            prompt=prompt,
            topic=topic,
            helper_text=helper_text,
            options=options,
            allow_free_text=allow_free_text,
            allow_dont_know=allow_dont_know,
            allow_recommendation=allow_recommendation,
            allow_other=allow_other,
            metadata=metadata,
        )
        fut = self.bus.register_answer_waiter(question["id"], loop)
        try:
            return await asyncio.wait_for(fut, timeout=timeout_seconds)
        except asyncio.TimeoutError as error:
            with self.db.connection() as conn:
                conn.execute(
                    "UPDATE interview_questions SET status = 'timed_out' WHERE id = ? AND status = 'pending'",
                    (question["id"],),
                )
            self.append_event(
                session_id,
                "question.timed_out",
                "system",
                {"question_id": question["id"]},
            )
            raise SessionStateError("Waktu tunggu jawaban pengguna habis.") from error

    # ---------- Decisions & Snapshots ----------

    def save_decision(
        self,
        project_id: str,
        session_id: Optional[str],
        *,
        topic: str,
        proposal: str,
        rationale: str = "",
        impact: str = "",
        affected_documents: Optional[list[str]] = None,
        info_status: str = "proposed",
        lifecycle_state: str = "PROPOSED",
        decision_code: Optional[str] = None,
        approved_by: Optional[str] = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        docs = affected_documents or []
        with self.db.connection() as conn:
            if decision_code is None:
                count_row = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM project_decisions WHERE project_id = ?",
                    (project_id,),
                ).fetchone()
                next_num = int(count_row["cnt"]) + 1
                decision_code = f"DEC-{next_num:03d}"

            existing = conn.execute(
                "SELECT id FROM project_decisions WHERE project_id = ? AND decision_code = ?",
                (project_id, decision_code),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE project_decisions
                    SET topic = ?, proposal = ?, rationale = ?, impact = ?,
                        affected_documents_json = ?, info_status = ?, lifecycle_state = ?,
                        approved_by = COALESCE(?, approved_by), updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        topic,
                        proposal,
                        rationale,
                        impact,
                        json_dumps(docs),
                        info_status,
                        lifecycle_state,
                        approved_by,
                        now,
                        existing["id"],
                    ),
                )
                dec_id = existing["id"]
            else:
                dec_id = f"dec_{uuid.uuid4().hex[:12]}"
                conn.execute(
                    """
                    INSERT INTO project_decisions
                    (id, project_id, session_id, decision_code, topic, proposal, rationale, impact,
                     affected_documents_json, info_status, lifecycle_state, approved_by, approval_note, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?, ?)
                    """,
                    (
                        dec_id,
                        project_id,
                        session_id,
                        decision_code,
                        topic,
                        proposal,
                        rationale,
                        impact,
                        json_dumps(docs),
                        info_status,
                        lifecycle_state,
                        approved_by,
                        now,
                        now,
                    ),
                )
            row = conn.execute("SELECT * FROM project_decisions WHERE id = ?", (dec_id,)).fetchone()
        item = dict(row)
        item["affected_documents"] = json.loads(item.pop("affected_documents_json") or "[]")
        if session_id:
            self.append_event(session_id, "decision.updated", "system", item)
        return item

    def update_decision_review(
        self,
        decision_id: str,
        *,
        lifecycle_state: str,
        info_status: str,
        approved_by: Optional[str] = None,
        approval_note: str = "",
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.db.connection() as conn:
            cur = conn.execute(
                """
                UPDATE project_decisions
                SET lifecycle_state = ?, info_status = ?, approved_by = ?, approval_note = ?, updated_at = ?
                WHERE id = ?
                """,
                (lifecycle_state, info_status, approved_by, approval_note, now, decision_id),
            )
            if cur.rowcount == 0:
                raise SessionNotFoundError("Keputusan tidak ditemukan.")
            row = conn.execute("SELECT * FROM project_decisions WHERE id = ?", (decision_id,)).fetchone()
        item = dict(row)
        item["affected_documents"] = json.loads(item.pop("affected_documents_json") or "[]")
        if item.get("session_id"):
            self.append_event(item["session_id"], "decision.reviewed", "user", item)
        return item

    def list_decisions(self, project_id: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT * FROM project_decisions WHERE project_id = ? ORDER BY decision_code ASC, created_at ASC",
                (project_id,),
            ).fetchall()
        result = []
        for r in rows:
            item = dict(r)
            item["affected_documents"] = json.loads(item.pop("affected_documents_json") or "[]")
            result.append(item)
        return result

    def get_decision(self, decision_id: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute("SELECT * FROM project_decisions WHERE id = ?", (decision_id,)).fetchone()
            if not row:
                return None
            item = dict(row)
            item["affected_documents"] = json.loads(item.pop("affected_documents_json") or "[]")
            return item

    def record_document_snapshot(
        self,
        project_id: str,
        relative_path: str,
        sha256: str,
        status: str,
        summary: str,
        actor: str,
        content: str,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        snap_id = f"snap_{uuid.uuid4().hex[:12]}"
        with self.db.connection() as conn:
            latest = conn.execute(
                """
                SELECT sha256 FROM document_snapshots
                WHERE project_id = ? AND relative_path = ?
                ORDER BY rowid DESC LIMIT 1
                """,
                (project_id, relative_path),
            ).fetchone()
            if latest and latest["sha256"] == sha256:
                row = conn.execute(
                    """
                    SELECT * FROM document_snapshots
                    WHERE project_id = ? AND relative_path = ?
                    ORDER BY rowid DESC LIMIT 1
                    """,
                    (project_id, relative_path),
                ).fetchone()
                return dict(row)
            conn.execute(
                """
                INSERT INTO document_snapshots
                (id, project_id, relative_path, sha256, status, summary, actor, content, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (snap_id, project_id, relative_path, sha256, status, summary, actor, content, now),
            )
            row = conn.execute("SELECT * FROM document_snapshots WHERE id = ?", (snap_id,)).fetchone()
        return dict(row)

    def get_latest_snapshot(self, project_id: str, relative_path: str) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT * FROM document_snapshots
                WHERE project_id = ? AND relative_path = ?
                ORDER BY rowid DESC LIMIT 1
                """,
                (project_id, relative_path),
            ).fetchone()
            return dict(row) if row else None

    def list_document_snapshots(self, project_id: str, relative_path: str) -> list[dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT id, project_id, relative_path, sha256, status, summary, actor, created_at
                FROM document_snapshots
                WHERE project_id = ? AND relative_path = ?
                ORDER BY rowid DESC
                LIMIT 25
                """,
                (project_id, relative_path),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_document_snapshot(
        self, project_id: str, relative_path: str, snapshot_id: str
    ) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, relative_path, sha256, status, summary, actor, content, created_at
                FROM document_snapshots
                WHERE project_id = ? AND relative_path = ? AND id = ?
                """,
                (project_id, relative_path, snapshot_id),
            ).fetchone()
            return dict(row) if row else None

    def get_document_snapshot_by_id(
        self, project_id: str, snapshot_id: str
    ) -> Optional[dict[str, Any]]:
        with self.db.connection() as conn:
            row = conn.execute(
                """
                SELECT id, project_id, relative_path, sha256, status, summary, actor, content, created_at
                FROM document_snapshots
                WHERE project_id = ? AND id = ?
                """,
                (project_id, snapshot_id),
            ).fetchone()
            return dict(row) if row else None

    def update_answer(
        self,
        session_id: str,
        question_id: str,
        *,
        selected_options: Optional[list[str]] = None,
        free_text: str = "",
    ) -> dict[str, Any]:
        opts = selected_options if selected_options is not None else []
        now = utc_now_iso()
        with self.db.connection() as conn:
            q_row = conn.execute(
                "SELECT * FROM interview_questions WHERE id = ? AND session_id = ?",
                (question_id, session_id),
            ).fetchone()
            if not q_row:
                raise SessionNotFoundError("Pertanyaan tidak ditemukan pada sesi ini.")
            ans_row = conn.execute(
                "SELECT * FROM interview_answers WHERE question_id = ? AND session_id = ? ORDER BY created_at DESC LIMIT 1",
                (question_id, session_id),
            ).fetchone()
            if not ans_row:
                raise SessionStateError("Pertanyaan ini belum memiliki jawaban untuk diubah.")
            conn.execute(
                """
                UPDATE interview_answers
                SET selected_options_json = ?, free_text = ?
                WHERE id = ?
                """,
                (json_dumps(opts), free_text.strip(), ans_row["id"]),
            )
            conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
            updated = conn.execute("SELECT * FROM interview_answers WHERE id = ?", (ans_row["id"],)).fetchone()
        payload = {
            "answer_id": updated["id"],
            "question_id": question_id,
            "answer_kind": updated["answer_kind"],
            "selected_options": json.loads(updated["selected_options_json"] or "[]"),
            "free_text": updated["free_text"],
            "updated_at": now,
        }
        summary_text = ", ".join(payload["selected_options"])
        if payload["free_text"]:
            summary_text = f"{summary_text} — {payload['free_text']}" if summary_text else payload["free_text"]
        self.append_event(
            session_id,
            "user.note",
            "user",
            {
                "message": f"Koreksi jawaban untuk pertanyaan #{q_row['sequence_no']} ({q_row['topic']}): {summary_text}",
                "target_document": None,
            },
        )
        self.append_event(session_id, "question.answered", "user", payload)
        return payload
