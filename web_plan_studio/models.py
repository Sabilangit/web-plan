"""Pydantic schemas for Web Plan Studio API and internal services."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


TierLiteral = Literal["Lite", "Standard", "Full"]
PrivacyLiteral = Literal["local-only", "private-git", "public-git"]
QuestionTypeLiteral = Literal[
    "single_choice",
    "multiple_choice",
    "text",
    "confirmation",
    "recommendation",
    "info",
]
AnswerKindLiteral = Literal[
    "choice",
    "multiple",
    "text",
    "dont_know",
    "request_recommendation",
    "other",
    "confirm",
    "revise",
    "reject",
]
InfoStatusLiteral = Literal["confirmed", "proposed", "assumed", "pending", "rejected"]
DocumentStatusLiteral = Literal[
    "BELUM DIISI",
    "SEDANG DIBAHAS",
    "MENUNGGU PERSETUJUAN",
    "DISETUJUI",
    "DILEWATI (TIDAK RELEVAN)",
]


class BootstrapRequest(BaseModel):
    token: str = Field(min_length=8)


class TierRecommendationRequest(BaseModel):
    idea_text: str = Field(default="", max_length=10000)


class TierRecommendationResponse(BaseModel):
    recommended_tier: TierLiteral
    title: str
    reason_plain: str
    document_count: int
    highlights: list[str]


class CreateProjectRequest(BaseModel):
    slug: str = Field(min_length=1, max_length=64)
    display_name: str = Field(min_length=1, max_length=120)
    tier: TierLiteral = "Standard"
    privacy_mode: PrivacyLiteral = "local-only"
    idea_summary: str = Field(default="", max_length=10000)
    confirmed: bool = False
    confirmation_phrase: str = ""
    working_preferences: Optional[dict[str, Any]] = None


class UpdateDocumentRequest(BaseModel):
    content: str = Field(max_length=2_000_000)
    status: Optional[DocumentStatusLiteral] = None
    base_sha256: Optional[str] = None
    summary: str = Field(default="", max_length=500)


class UpdateProjectMetaRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    idea_summary: Optional[str] = Field(default=None, max_length=10000)
    status: Optional[Literal["active", "archived"]] = None


class RestoreSnapshotRequest(BaseModel):
    base_sha256: Optional[str] = None
    summary: str = Field(default="", max_length=500)


class UpdateAnswerRequest(BaseModel):
    selected_options: list[str] = Field(default_factory=list, max_length=50)
    free_text: str = Field(default="", max_length=20000)


class WriteMcpConfigRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    target: Literal["mcp_json", "cursor_mcp"] = "mcp_json"
    transport: Literal["http", "stdio"] = "http"
    confirmed: bool = False


class WebBridgeImportRequest(BaseModel):
    raw_response: str = Field(min_length=1, max_length=1_500_000)
    apply: bool = False


class CreateChangeRequestBody(BaseModel):
    summary: str = Field(min_length=3, max_length=500)
    source_files: list[str] = Field(default_factory=list, max_length=20)
    reason: str = Field(min_length=3, max_length=1000)
    decision_id: str = Field(default="-", max_length=32)


class TransitionChangeRequestBody(BaseModel):
    to_state: Literal["UNDER_REVIEW", "APPROVED", "REJECTED", "APPLIED", "CANCELLED", "CLOSED"]
    reason: str = Field(min_length=3, max_length=1000)
    decision_id: str = Field(default="-", max_length=32)


class ChangeTierRequest(BaseModel):
    new_tier: TierLiteral
    confirmed: bool = False
    confirmation_phrase: str = ""


class ApproveDocumentRequest(BaseModel):
    approved_by: str = Field(default="Pengguna", min_length=1, max_length=128)
    expected_sha256: Optional[str] = None


class CreateSessionRequest(BaseModel):
    project_slug: str = Field(min_length=1, max_length=64)
    mode: Literal["connect", "launch", "manual"] = "connect"
    agent_id: Optional[str] = None


class SubmitAnswerRequest(BaseModel):
    question_id: str = Field(min_length=1, max_length=128)
    answer_kind: AnswerKindLiteral
    selected_options: list[str] = Field(default_factory=list, max_length=50)
    free_text: str = Field(default="", max_length=20000)


class SendUserNoteRequest(BaseModel):
    message: str = Field(min_length=1, max_length=10000)
    target_document: Optional[str] = None


class AgentConnectPrepareRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(default="mcp_generic", min_length=1, max_length=64)
    client_name: Optional[str] = None


class AgentLaunchRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=64)
    confirmed: bool = False
    initial_prompt: Optional[str] = Field(default=None, max_length=8000)


class DecisionReviewRequest(BaseModel):
    action: Literal["approve", "reject", "revise"]
    approved_by: str = Field(default="Pengguna", min_length=1, max_length=128)
    note: str = Field(default="", max_length=2000)


class ProjectApproveRequest(BaseModel):
    expected_fingerprint: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    approved_by: str = Field(default="Pengguna", min_length=1, max_length=128)


class AcknowledgeFindingRequest(BaseModel):
    expected_fingerprint: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    finding_id: str = Field(min_length=1, max_length=64)
    acknowledged_by: str = Field(default="Pengguna", min_length=1, max_length=128)


class ConditionalApproveRequest(BaseModel):
    decision_id: str = Field(pattern=r"^DEC-[0-9]+$")
    expected_fingerprint: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    approved_by: str = Field(default="Pengguna", min_length=1, max_length=128)


class HandoffPreviewRequest(BaseModel):
    destination_name: str = Field(min_length=1, max_length=64)


class HandoffCreateRequest(BaseModel):
    destination_name: str = Field(min_length=1, max_length=64)
    confirmed: bool = False
    confirmation_phrase: str = ""


class HandoffVerifyRequest(BaseModel):
    destination_name: str = Field(min_length=1, max_length=64)
    check_source: bool = True


class BridgeHandshakeRequest(BaseModel):
    agent_id: str = Field(min_length=1, max_length=64)
    client_name: str = Field(default="external-agent", max_length=128)
    client_version: str = Field(default="unknown", max_length=64)
    transport: str = Field(default="http", max_length=32)


class AskUserToolInput(BaseModel):
    question_type: QuestionTypeLiteral = "single_choice"
    prompt: str = Field(min_length=1, max_length=4000)
    topic: str = Field(default="umum", min_length=1, max_length=128)
    helper_text: str = Field(default="", max_length=2000)
    options: list[dict[str, Any]] = Field(default_factory=list, max_length=20)
    allow_free_text: bool = True
    allow_dont_know: bool = True
    allow_recommendation: bool = True
    allow_other: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class ShowRecommendationToolInput(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    summary: str = Field(min_length=1, max_length=4000)
    recommended_option: str = Field(min_length=1, max_length=1000)
    rationale: str = Field(min_length=1, max_length=4000)
    alternatives: list[str] = Field(default_factory=list, max_length=10)
    pros: list[str] = Field(default_factory=list, max_length=10)
    cons: list[str] = Field(default_factory=list, max_length=10)
    affected_documents: list[str] = Field(default_factory=list, max_length=20)


class RequestConfirmationToolInput(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    summary: str = Field(min_length=1, max_length=4000)
    items: list[str] = Field(default_factory=list, max_length=30)
    confirmation_type: Literal["summary", "document_draft", "decision", "tier"] = "summary"
    target_document: Optional[str] = None
    decision_id: Optional[str] = None


class UpdateProjectStateToolInput(BaseModel):
    current_stage: str = Field(min_length=1, max_length=100)
    current_topic: Optional[str] = Field(default=None, max_length=128)
    summary: str = Field(default="", max_length=4000)
    next_step: str = Field(default="", max_length=1000)


class SaveProjectDecisionToolInput(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    proposal: str = Field(min_length=1, max_length=2000)
    rationale: str = Field(default="", max_length=2000)
    impact: str = Field(default="", max_length=2000)
    affected_documents: list[str] = Field(default_factory=list, max_length=20)
    info_status: Literal["proposed", "assumed", "pending"] = "proposed"
    decision_code: Optional[str] = Field(default=None, pattern=r"^DEC-[0-9]+$")


class UpdateProjectDocumentToolInput(BaseModel):
    relative_path: str = Field(min_length=1, max_length=120)
    content: str = Field(min_length=1, max_length=2_000_000)
    status: Literal["BELUM DIISI", "SEDANG DIBAHAS", "MENUNGGU PERSETUJUAN", "DILEWATI (TIDAK RELEVAN)"] = "MENUNGGU PERSETUJUAN"
    summary: str = Field(default="", max_length=500)
    base_sha256: Optional[str] = None


class GetProjectContextToolInput(BaseModel):
    include_global_context: bool = True
    include_history: bool = True


class GetDocumentStatusToolInput(BaseModel):
    relative_path: Optional[str] = None


class RequestValidationToolInput(BaseModel):
    stage: Literal["draft", "handoff"] = "handoff"


class RequestHandoffToolInput(BaseModel):
    destination_name: Optional[str] = Field(default=None, max_length=64)
