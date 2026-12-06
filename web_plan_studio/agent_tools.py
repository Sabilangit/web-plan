"""Validated Agent Tools with strict approval and security boundaries."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .core_adapter import CoreAdapter, CoreAdapterError
from .document_engine import DocumentConflictError, DocumentEngine, DocumentPolicyError
from .models import (
    AskUserToolInput,
    GetDocumentStatusToolInput,
    GetProjectContextToolInput,
    RequestConfirmationToolInput,
    RequestHandoffToolInput,
    RequestValidationToolInput,
    SaveProjectDecisionToolInput,
    ShowRecommendationToolInput,
    UpdateProjectDocumentToolInput,
    UpdateProjectStateToolInput,
)
from .orchestrator import InterviewOrchestrator
from .security import StudioSecurityError, validate_handoff_folder_name
from .session_manager import SessionManager, SessionStateError


class ToolExecutionError(Exception):
    """Raised when an agent tool call fails validation or permission checks."""


TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "name": "ask_user",
        "description": "Kirim satu pertanyaan ke pengguna di browser Interview Room dan tunggu jawabannya.",
        "inputSchema": AskUserToolInput.model_json_schema(),
    },
    {
        "name": "show_recommendation",
        "description": "Tampilkan rekomendasi AI (status PROPOSED, bukan keputusan final) ke pengguna.",
        "inputSchema": ShowRecommendationToolInput.model_json_schema(),
    },
    {
        "name": "request_confirmation",
        "description": "Minta konfirmasi atau persetujuan eksplisit pengguna atas ringkasan atau draf.",
        "inputSchema": RequestConfirmationToolInput.model_json_schema(),
    },
    {
        "name": "update_project_state",
        "description": "Perbarui tahap, topik wawancara aktif, atau ringkasan checkpoint sesi.",
        "inputSchema": UpdateProjectStateToolInput.model_json_schema(),
    },
    {
        "name": "save_project_decision",
        "description": "Simpan usulan keputusan (hanya berstatus PROPOSED; persetujuan final wajib dari pengguna di UI).",
        "inputSchema": SaveProjectDecisionToolInput.model_json_schema(),
    },
    {
        "name": "update_project_document",
        "description": "Perbarui dokumen Markdown proyek melalui Document Engine (status maksimal MENUNGGU PERSETUJUAN).",
        "inputSchema": UpdateProjectDocumentToolInput.model_json_schema(),
    },
    {
        "name": "get_project_context",
        "description": "Ambil konteks proyek, tier, preferensi global, riwayat jawaban, dan status wawancara untuk pemulihan atau lanjutan sesi.",
        "inputSchema": GetProjectContextToolInput.model_json_schema(),
    },
    {
        "name": "get_document_status",
        "description": "Periksa status dokumen, requirement tier, jumlah placeholder, dan konflik.",
        "inputSchema": GetDocumentStatusToolInput.model_json_schema(),
    },
    {
        "name": "request_validation",
        "description": "Jalankan validator, readiness, traceability, dan lifecycle Web Plan Core secara read-only.",
        "inputSchema": RequestValidationToolInput.model_json_schema(),
    },
    {
        "name": "request_handoff",
        "description": "Pratinjau kesiapan handoff sesuai aturan Web Plan Core (hanya preview read-only; paket akhir wajib dikonfirmasi manusia).",
        "inputSchema": RequestHandoffToolInput.model_json_schema(),
    },
]


class AgentToolService:
    """Executes the 10 validated Web Plan Studio agent tools scoped to one session."""

    def __init__(
        self,
        *,
        core: CoreAdapter,
        sessions: SessionManager,
        docs: DocumentEngine,
        orchestrator: InterviewOrchestrator,
        question_timeout_seconds: float = 1800.0,
    ) -> None:
        self.core = core
        self.sessions = sessions
        self.docs = docs
        self.orchestrator = orchestrator
        self.question_timeout_seconds = question_timeout_seconds

    def _session_project(self, session_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
        session = self.sessions.get_session(session_id)
        project = self.sessions.get_project_by_id(session["project_id"])
        if not project:
            raise ToolExecutionError("Proyek untuk sesi ini tidak ditemukan.")
        return session, project

    async def call_tool(self, session_id: str, tool_name: str, raw_args: dict[str, Any]) -> dict[str, Any]:
        args = raw_args or {}
        try:
            if tool_name == "ask_user":
                parsed = AskUserToolInput.model_validate(args)
                return await self._ask_user(session_id, parsed)
            if tool_name == "show_recommendation":
                parsed = ShowRecommendationToolInput.model_validate(args)
                return self._show_recommendation(session_id, parsed)
            if tool_name == "request_confirmation":
                parsed = RequestConfirmationToolInput.model_validate(args)
                return await self._request_confirmation(session_id, parsed)
            if tool_name == "update_project_state":
                parsed = UpdateProjectStateToolInput.model_validate(args)
                return self._update_project_state(session_id, parsed)
            if tool_name == "save_project_decision":
                parsed = SaveProjectDecisionToolInput.model_validate(args)
                return self._save_project_decision(session_id, parsed)
            if tool_name == "update_project_document":
                parsed = UpdateProjectDocumentToolInput.model_validate(args)
                return self._update_project_document(session_id, parsed)
            if tool_name == "get_project_context":
                parsed = GetProjectContextToolInput.model_validate(args)
                return self._get_project_context(session_id, parsed)
            if tool_name == "get_document_status":
                parsed = GetDocumentStatusToolInput.model_validate(args)
                return self._get_document_status(session_id, parsed)
            if tool_name == "request_validation":
                parsed = RequestValidationToolInput.model_validate(args)
                return self._request_validation(session_id, parsed)
            if tool_name == "request_handoff":
                parsed = RequestHandoffToolInput.model_validate(args)
                return self._request_handoff(session_id, parsed)
        except ValidationError as error:
            raise ToolExecutionError(f"Input tool '{tool_name}' tidak valid: {error.errors()}") from error
        except (DocumentPolicyError, DocumentConflictError, CoreAdapterError, StudioSecurityError, SessionStateError) as error:
            raise ToolExecutionError(str(error)) from error

        raise ToolExecutionError(f"Tool '{tool_name}' tidak dikenal.")

    async def _ask_user(self, session_id: str, data: AskUserToolInput) -> dict[str, Any]:
        session, _ = self._session_project(session_id)
        if session["status"] == "stopped":
            raise SessionStateError("Sesi telah dihentikan; tidak dapat mengirim pertanyaan baru.")
        options = list(data.options)
        # Ensure beginner-friendly standard options on choice questions unless already present
        if data.question_type in ("single_choice", "multiple_choice") and not options:
            options = [
                {"id": "opt_1", "label": "Opsi 1", "description": ""},
            ]
        return await self.sessions.ask_and_wait_for_answer(
            session_id,
            question_type=data.question_type,
            prompt=data.prompt,
            topic=data.topic,
            helper_text=data.helper_text,
            options=options,
            allow_free_text=data.allow_free_text,
            allow_dont_know=data.allow_dont_know,
            allow_recommendation=data.allow_recommendation,
            allow_other=data.allow_other,
            metadata=data.metadata,
            timeout_seconds=self.question_timeout_seconds,
        )

    def _show_recommendation(self, session_id: str, data: ShowRecommendationToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        payload = {
            "title": data.title,
            "summary": data.summary,
            "recommended_option": data.recommended_option,
            "rationale": data.rationale,
            "alternatives": data.alternatives,
            "pros": data.pros,
            "cons": data.cons,
            "affected_documents": data.affected_documents,
            "info_status": "proposed",
            "requires_human_approval": True,
        }
        event = self.sessions.append_event(session_id, "recommendation.shown", "agent", payload)
        # Also record as a proposed decision if affected_documents or title clearly warrants review
        decision = self.sessions.save_decision(
            project["id"],
            session_id,
            topic=data.title,
            proposal=data.recommended_option,
            rationale=data.rationale,
            impact=", ".join(data.affected_documents),
            affected_documents=data.affected_documents,
            info_status="proposed",
            lifecycle_state="PROPOSED",
        )
        self.docs.sync_decision_to_markdown(
            project["slug"],
            decision_code=decision["decision_code"],
            topic=data.title,
            proposal=data.recommended_option,
            rationale=data.rationale,
            affected_documents=data.affected_documents,
            impact=", ".join(data.affected_documents),
            from_state="-",
            to_state="PROPOSED",
            approval_evidence="Menunggu persetujuan eksplisit pengguna di Review & Approval",
        )
        return {
            "event_id": event["id"],
            "decision_id": decision["id"],
            "decision_code": decision["decision_code"],
            "status": "proposed",
            "requires_human_approval": True,
        }

    async def _request_confirmation(self, session_id: str, data: RequestConfirmationToolInput) -> dict[str, Any]:
        answer = await self.sessions.ask_and_wait_for_answer(
            session_id,
            question_type="confirmation",
            prompt=f"{data.title}\n\n{data.summary}",
            topic="konfirmasi",
            helper_text="Tinjau poin di bawah. Pilih Setuju jika sudah sesuai, atau Minta Revisi bila ada yang perlu diubah.",
            options=[
                {"id": "confirm", "label": "Setuju & Lanjutkan", "description": "Konfirmasi poin di atas sudah tepat"},
                {"id": "revise", "label": "Perlu Revisi", "description": "Ada bagian yang perlu diperbaiki"},
            ],
            allow_free_text=True,
            allow_dont_know=False,
            allow_recommendation=False,
            allow_other=False,
            metadata={
                "confirmation_type": data.confirmation_type,
                "items": data.items,
                "target_document": data.target_document,
                "decision_id": data.decision_id,
            },
            timeout_seconds=self.question_timeout_seconds,
        )
        confirmed = answer["answer_kind"] == "confirm" or "confirm" in answer.get("selected_options", [])
        return {
            "confirmed": confirmed,
            "action": answer["answer_kind"],
            "note": answer.get("free_text", ""),
            "answered_at": answer["answered_at"],
        }

    def _update_project_state(self, session_id: str, data: UpdateProjectStateToolInput) -> dict[str, Any]:
        updated = self.sessions.update_session(
            session_id,
            current_stage=data.current_stage,
            current_topic=data.current_topic,
            summary_checkpoint=data.summary or None,
        )
        if data.next_step:
            self.sessions.append_event(
                session_id,
                "orchestrator.next_step",
                "agent",
                {"next_step": data.next_step, "stage": data.current_stage},
            )
        return {
            "session_id": updated["id"],
            "current_stage": updated["current_stage"],
            "current_topic": updated["current_topic"],
            "status": updated["status"],
        }

    def _save_project_decision(self, session_id: str, data: SaveProjectDecisionToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        decision = self.sessions.save_decision(
            project["id"],
            session_id,
            topic=data.topic,
            proposal=data.proposal,
            rationale=data.rationale,
            impact=data.impact,
            affected_documents=data.affected_documents,
            info_status=data.info_status,
            lifecycle_state="PROPOSED",
            decision_code=data.decision_code,
        )
        # Write append-only PROPOSED event into 15-decision-log.md when not already recorded
        lifecycle_sync = self.docs.sync_decision_to_markdown(
            project["slug"],
            decision_code=decision["decision_code"],
            topic=data.topic,
            proposal=data.proposal,
            rationale=data.rationale,
            affected_documents=data.affected_documents,
            impact=data.impact,
            from_state="-",
            to_state="PROPOSED",
            approval_evidence="Menunggu persetujuan eksplisit pengguna di Review & Approval",
        )
        return {
            "decision_id": decision["id"],
            "decision_code": decision["decision_code"],
            "lifecycle_state": "PROPOSED",
            "requires_human_approval": True,
            "lifecycle_event": lifecycle_sync,
        }

    def _update_project_document(self, session_id: str, data: UpdateProjectDocumentToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        result = self.docs.write_document(
            project["slug"],
            data.relative_path,
            data.content,
            actor="agent",
            status=data.status,
            base_sha256=data.base_sha256,
            summary=data.summary or "Draf diperbarui oleh AI agent",
            allow_human_approval=False,
        )
        self.sessions.append_event(
            session_id,
            "document.updated",
            "agent",
            {
                "relative_path": data.relative_path,
                "status": result["status"],
                "sha256": result["sha256"],
                "placeholder_count": result["placeholder_count"],
                "summary": data.summary,
            },
        )
        return result

    def _get_project_context(self, session_id: str, data: GetProjectContextToolInput) -> dict[str, Any]:
        return self.orchestrator.build_project_context_for_agent(
            session_id,
            include_global_context=data.include_global_context,
            include_history=data.include_history,
        )

    def _get_document_status(self, session_id: str, data: GetDocumentStatusToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        if data.relative_path:
            doc = self.docs.read_document(project["slug"], data.relative_path)
            doc.pop("content", None)
            return doc
        return self.docs.list_documents(project["slug"])

    def _request_validation(self, session_id: str, data: RequestValidationToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        project_root = Path(project["root_path"])
        validation = self.core.validate(project_root, stage=data.stage)
        readiness = self.core.readiness(project_root)
        traceability = self.core.traceability(project_root)
        lifecycle = self.core.lifecycle(project_root)
        payload = {
            "validation": validation,
            "readiness": readiness,
            "traceability": traceability,
            "lifecycle": lifecycle,
        }
        self.sessions.append_event(
            session_id,
            "validation.completed",
            "system",
            {
                "readiness_state": readiness["state"],
                "exit_code": validation["exit_code"],
                "finding_count": len(readiness["findings"]),
            },
        )
        return payload

    def _request_handoff(self, session_id: str, data: RequestHandoffToolInput) -> dict[str, Any]:
        _, project = self._session_project(session_id)
        dest_name = validate_handoff_folder_name(data.destination_name or f"{project['slug']}-handoff")
        destination = self.core.handoff_root / dest_name
        preview = self.core.preview_handoff(Path(project["root_path"]), destination)
        preview["execution_note"] = (
            "Preview read-only saja. Paket handoff akhir hanya dapat dibuat oleh pengguna melalui halaman Handoff "
            "setelah seluruh persyaratan READY terpenuhi."
        )
        return preview
