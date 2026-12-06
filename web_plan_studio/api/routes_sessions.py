"""Interview Session management, Q&A submission, and SSE event streaming routes."""

from __future__ import annotations

import asyncio
import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from ..models import CreateSessionRequest, SendUserNoteRequest, SubmitAnswerRequest
from ..security import StudioSecurityError, validate_project_slug
from ..session_manager import SessionNotFoundError, SessionStateError
from .deps import StudioServices, require_human_auth

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.post("")
def create_session(
    body: CreateSessionRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        slug = validate_project_slug(body.project_slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")
    session, _ = services.sessions.create_session(
        project["id"], mode=body.mode, agent_id=body.agent_id
    )
    return {"session": session}


@router.get("/project/{slug}")
def list_project_sessions(
    slug: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        validate_project_slug(slug)
    except StudioSecurityError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    project = services.sessions.get_project_by_slug(slug)
    if not project:
        raise HTTPException(status_code=404, detail=f"Proyek '{slug}' tidak ditemukan.")
    return {"sessions": services.sessions.list_sessions_for_project(project["id"])}


@router.get("/{session_id}")
def get_session_state(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    project = services.sessions.get_project_by_id(session["project_id"])
    assert project is not None
    active_question = services.sessions.get_active_question(session_id)
    history = services.sessions.list_qa_history(session_id)
    events = services.sessions.list_events(session_id, after_id=0)
    connection = services.sessions.get_latest_connection(session_id)
    executions = services.sessions.list_execution_records(session_id)
    progress = services.orchestrator.compute_interview_progress(session, project["tier"])
    return {
        "session": session,
        "project": project,
        "active_question": active_question,
        "qa_history": history,
        "events": events,
        "connection": connection,
        "executions": executions,
        "progress": progress,
    }


@router.post("/{session_id}/pause")
def pause_session(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.pause_session(session_id)
        return {"session": session}
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/{session_id}/resume")
def resume_session(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        session = services.sessions.resume_session(session_id)
        return {"session": session}
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/{session_id}/stop")
def stop_session(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        services.registry.close_all(session_id)
        session = services.sessions.stop_session(session_id)
        return {"session": session}
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/{session_id}/answers")
def submit_answer(
    session_id: str,
    body: SubmitAnswerRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        answer = services.sessions.submit_answer(
            session_id,
            body.question_id,
            body.answer_kind,
            selected_options=body.selected_options,
            free_text=body.free_text,
        )
        return {"answer": answer}
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except SessionStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.post("/{session_id}/notes")
def send_user_note(
    session_id: str,
    body: SendUserNoteRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    event = services.sessions.append_event(
        session_id,
        "user.note",
        "user",
        {
            "message": body.message.strip(),
            "target_document": body.target_document,
        },
    )
    return {"event": event}


@router.get("/{session_id}/events")
async def stream_session_events(
    session_id: str,
    request: Request,
    last_event_id_q: Optional[int] = Query(default=None, alias="after_id"),
    last_event_id_header: Optional[str] = Header(default=None, alias="Last-Event-ID"),
    services: StudioServices = Depends(require_human_auth),
) -> StreamingResponse:
    try:
        services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    after_id = 0
    if last_event_id_header and last_event_id_header.isdigit():
        after_id = int(last_event_id_header)
    elif last_event_id_q is not None and last_event_id_q >= 0:
        after_id = last_event_id_q

    loop = asyncio.get_running_loop()
    queue = services.sessions.bus.subscribe(session_id, loop)

    async def event_generator():
        nonlocal after_id
        try:
            backlog = services.sessions.list_events(session_id, after_id=after_id)
            for item in backlog:
                after_id = max(after_id, int(item["id"]))
                yield _format_sse(item)

            while True:
                if await request.is_disconnected():
                    break
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=15.0)
                    if int(item["id"]) <= after_id:
                        continue
                    after_id = int(item["id"])
                    yield _format_sse(item)
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            services.sessions.bus.unsubscribe(session_id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


def _format_sse(event: dict[str, Any]) -> str:
    data = json.dumps(event, ensure_ascii=False)
    return f"id: {event['id']}\nevent: {event['event_type']}\ndata: {data}\n\n"
