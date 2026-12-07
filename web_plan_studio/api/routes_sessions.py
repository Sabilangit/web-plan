"""Interview Session management, Q&A submission, and SSE event streaming routes."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from ..document_engine import DocumentConflictError, DocumentPolicyError
from ..models import (
    CreateSessionRequest,
    SendUserNoteRequest,
    SubmitAnswerRequest,
    UpdateAnswerRequest,
    WebBridgeImportRequest,
)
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
        session = services.sessions.get_session(session_id)
        question = services.sessions.get_question(body.question_id)
        answer = services.sessions.submit_answer(
            session_id,
            body.question_id,
            body.answer_kind,
            selected_options=body.selected_options,
            free_text=body.free_text,
        )
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except SessionStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    next_question = None
    if session.get("mode") == "manual":
        # Persist answer note into target draft doc (never auto-approving) and queue next guided question
        project = services.sessions.get_project_by_id(session["project_id"])
        target_doc = (question or {}).get("metadata", {}).get("target_doc") if question else None
        if project and isinstance(target_doc, str) and target_doc.endswith(".md"):
            try:
                doc_data = services.docs.read_document(project["slug"], target_doc)
                if doc_data["status"] != "DISETUJUI":
                    ans_parts: list[str] = []
                    if body.selected_options:
                        ans_parts.append(", ".join(body.selected_options))
                    if body.free_text.strip():
                        ans_parts.append(body.free_text.strip())
                    answer_summary = " — ".join(ans_parts) or body.answer_kind
                    section_heading = "## Catatan Wawancara Mandiri"
                    entry_line = f"- **{(question or {}).get('topic', 'topik').replace('_', ' ').title()}:** {answer_summary}"
                    content = doc_data["content"].rstrip()
                    if section_heading in content:
                        new_content = f"{content}\n{entry_line}\n"
                    else:
                        new_content = f"{content}\n\n{section_heading}\n{entry_line}\n"
                    services.docs.write_document(
                        project["slug"],
                        target_doc,
                        new_content,
                        actor="user",
                        status="SEDANG DIBAHAS",
                        base_sha256=doc_data["sha256"],
                        summary=f"Jawaban wawancara mandiri ({(question or {}).get('topic', 'topik')})",
                        allow_human_approval=False,
                    )
                    services.sessions.append_event(
                        session_id,
                        "document.updated",
                        "user",
                        {"relative_path": target_doc, "status": "SEDANG DIBAHAS", "summary": "Diperbarui dari Mode Mandiri"},
                    )
            except (DocumentPolicyError, DocumentConflictError, StudioSecurityError):
                pass
        next_question = _enqueue_next_manual_question(services, session_id)

    return {"answer": answer, "next_question": next_question}


@router.put("/{session_id}/answers/{question_id}")
def update_answer(
    session_id: str,
    question_id: str,
    body: UpdateAnswerRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        updated = services.sessions.update_answer(
            session_id,
            question_id,
            selected_options=body.selected_options,
            free_text=body.free_text,
        )
        return {"answer": updated}
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except SessionStateError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


def _enqueue_next_manual_question(services: StudioServices, session_id: str) -> Optional[dict[str, Any]]:
    active = services.sessions.get_active_question(session_id)
    if active:
        return active
    spec = services.orchestrator.next_manual_question_spec(session_id)
    if not spec:
        services.sessions.update_session(session_id, status="completed", current_stage="Handoff")
        return None
    services.sessions.update_session(
        session_id,
        status="active",
        mode="manual",
        current_stage=spec["stage"],
        current_topic=spec["topic"],
    )
    return services.sessions.create_question(
        session_id,
        question_type=spec["question_type"],
        prompt=spec["prompt"],
        topic=spec["topic"],
        helper_text=spec["helper_text"],
        options=spec.get("options") or [],
        allow_free_text=True,
        allow_dont_know=True,
        allow_recommendation=False,
        allow_other=spec["question_type"] in ("single_choice", "multiple_choice"),
        metadata={"mode": "manual", "target_doc": spec.get("target_doc")},
    )


@router.post("/{session_id}/manual/start")
def start_manual_mode(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    try:
        services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    services.sessions.update_session(session_id, mode="manual", agent_id="manual_wizard", status="active")
    question = _enqueue_next_manual_question(services, session_id)
    return {
        "session": services.sessions.get_session(session_id),
        "active_question": question,
    }


_WEB_BRIDGE_BLOCK_RE = re.compile(
    r"<<<DOC:([a-zA-Z0-9._/-]+)>>>\s*\n(.*?)\n<<<END_DOC>>>",
    re.DOTALL,
)


@router.get("/{session_id}/web-bridge/prompt")
def get_web_bridge_prompt(
    session_id: str,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    """Generate a single copy-paste prompt for ChatGPT / Claude / Gemini Web users without MCP."""
    try:
        ctx = services.orchestrator.build_project_context_for_agent(
            session_id, include_global_context=True, include_history=True
        )
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error

    proj = ctx["project"]
    pending_docs = [
        d["relative_path"]
        for d in ctx["documents"]
        if d["requirement"] in ("Required", "Conditional") and d["status"] != "DISETUJUI"
    ]
    answered = ctx.get("answered_history") or []
    qa_text = "\n".join(
        f"- [{a['topic']}] {a['prompt']} => {', '.join(a['selected_options'])} {a['free_text']}".strip()
        for a in answered[-15:]
    )
    prompt = (
        f"Halo! Bantu saya menyusun draf dokumen perencanaan Web Plan untuk proyek **{proj['display_name']}** "
        f"(Paket `{proj['tier']}`).\n\n"
        f"Ide awal: {proj['idea_summary'] or '(belum diisi)'}\n"
        + (f"\nJawaban wawancara yang sudah saya berikan:\n{qa_text}\n" if qa_text else "")
        + "\nDokumen yang perlu dilengkapi:\n"
        + "\n".join(f"- `{p}`" for p in pending_docs[:6])
        + "\n\nATURAN FORMAT BALASAN (WAJIB IKUTI AGAR STUDIO BISA MENGIMPOR OTOMATIS):\n"
        "1. Jangan menulis kode aplikasi dan jangan menuliskan secret/password/API key.\n"
        "2. Set status setiap dokumen menjadi `MENUNGGU PERSETUJUAN` (jangan `DISETUJUI`).\n"
        "3. Bungkus setiap isi dokumen dengan penanda persis seperti berikut:\n\n"
        "<<<DOC:01-project-brief.md>>>\n"
        "# 01 — Project Brief\n"
        "- **Status:** `MENUNGGU PERSETUJUAN`\n"
        "(isi lengkap dokumen dalam Bahasa Indonesia)\n"
        "<<<END_DOC>>>\n"
    )
    return {
        "session_id": session_id,
        "project_slug": proj["slug"],
        "pending_documents": pending_docs,
        "prompt": prompt,
    }


@router.post("/{session_id}/web-bridge/import")
def import_web_bridge_response(
    session_id: str,
    body: WebBridgeImportRequest,
    services: StudioServices = Depends(require_human_auth),
) -> dict[str, Any]:
    """Parse `<<<DOC:filename>>>...<<<END_DOC>>>` blocks from Web AI output and preview or save drafts."""
    try:
        session = services.sessions.get_session(session_id)
    except SessionNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    project = services.sessions.get_project_by_id(session["project_id"])
    if not project:
        raise HTTPException(status_code=404, detail="Proyek sesi tidak ditemukan.")

    matches = _WEB_BRIDGE_BLOCK_RE.findall(body.raw_response)
    if not matches:
        raise HTTPException(
            status_code=400,
            detail="Tidak ditemukan blok dokumen dengan format `<<<DOC:nama-file.md>>> ... <<<END_DOC>>>`.",
        )

    items: list[dict[str, Any]] = []
    saved_count = 0
    for rel_path, raw_content in matches:
        cleaned_path = rel_path.strip()
        cleaned_content = raw_content.strip() + "\n"
        entry: dict[str, Any] = {
            "relative_path": cleaned_path,
            "char_count": len(cleaned_content),
            "status": "preview",
            "error": None,
        }
        try:
            existing = services.docs.read_document(project["slug"], cleaned_path)
            if existing["status"] == "DISETUJUI":
                entry["status"] = "skipped"
                entry["error"] = "Dokumen sudah DISETUJUI; tidak ditimpa otomatis."
            elif body.apply:
                services.docs.write_document(
                    project["slug"],
                    cleaned_path,
                    cleaned_content,
                    actor="agent",
                    status="MENUNGGU PERSETUJUAN",
                    base_sha256=existing["sha256"],
                    summary="Diimpor lewat Web Bridge Copy-Paste",
                    allow_human_approval=False,
                )
                services.sessions.append_event(
                    session_id,
                    "document.updated",
                    "agent",
                    {"relative_path": cleaned_path, "status": "MENUNGGU PERSETUJUAN", "summary": "Diimpor lewat Web Bridge"},
                )
                entry["status"] = "saved"
                saved_count += 1
        except (DocumentPolicyError, DocumentConflictError, StudioSecurityError) as error:
            entry["status"] = "error"
            entry["error"] = str(error)
        items.append(entry)

    return {
        "applied": body.apply,
        "detected_count": len(items),
        "saved_count": saved_count,
        "items": items,
    }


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
