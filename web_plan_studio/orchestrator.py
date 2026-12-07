"""Tier-aware Planning Orchestrator preserving Web Plan interview rules."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from .core_adapter import CoreAdapter
from .document_engine import DocumentEngine
from .models import TierRecommendationResponse
from .references_manager import ReferencesManager
from .session_manager import SessionManager


INTERVIEW_TOPICS: list[dict[str, Any]] = [
    {"id": "ide_dan_tujuan", "order": 1, "stage": "Discovery", "label": "Ide, masalah, dan tujuan", "tiers": ("Lite", "Standard", "Full"), "docs": ["01-project-brief.md"]},
    {"id": "target_pengguna", "order": 2, "stage": "Discovery", "label": "Target pengguna", "tiers": ("Lite", "Standard", "Full"), "docs": ["03-user-personas.md"]},
    {"id": "aktivitas_dan_fitur", "order": 3, "stage": "Produk", "label": "Aktivitas utama dan fitur", "tiers": ("Standard", "Full"), "docs": ["02-product-requirements.md", "04-user-flow.md"]},
    {"id": "mvp_dan_prioritas", "order": 4, "stage": "Produk", "label": "MVP dan prioritas", "tiers": ("Standard", "Full"), "docs": ["02-product-requirements.md", "05-feature-specification.md"]},
    {"id": "halaman_dan_navigasi", "order": 5, "stage": "Desain", "label": "Halaman dan navigasi", "tiers": ("Lite", "Standard", "Full"), "docs": ["07-page-specification.md"]},
    {"id": "arah_visual", "order": 6, "stage": "Desain", "label": "Visual direction dan referensi", "tiers": ("Lite", "Standard", "Full"), "docs": ["06-visual-direction.md"]},
    {"id": "design_system", "order": 7, "stage": "Desain", "label": "Design system", "tiers": ("Lite", "Standard", "Full"), "docs": ["08-design-system.md"]},
    {"id": "login_role_akses", "order": 8, "stage": "Teknis", "label": "Login, role, dan hak akses", "tiers": ("Standard", "Full"), "docs": ["12-security-specification.md"]},
    {"id": "data_dan_database", "order": 9, "stage": "Teknis", "label": "Data dan database", "tiers": ("Standard", "Full"), "docs": ["10-database-schema.md"]},
    {"id": "integrasi_teknis", "order": 10, "stage": "Teknis", "label": "Integrasi dan kebutuhan teknis", "tiers": ("Standard", "Full"), "docs": ["09-technical-architecture.md", "11-api-specification.md"]},
    {"id": "keamanan", "order": 11, "stage": "Teknis", "label": "Security", "tiers": ("Standard", "Full"), "docs": ["12-security-specification.md"]},
    {"id": "roadmap", "order": 12, "stage": "Eksekusi", "label": "Roadmap", "tiers": ("Standard", "Full"), "docs": ["13-project-roadmap.md"]},
    {"id": "acceptance_criteria", "order": 13, "stage": "Kualitas", "label": "Acceptance criteria", "tiers": ("Lite", "Standard", "Full"), "docs": ["14-acceptance-criteria.md"]},
    {"id": "validasi", "order": 14, "stage": "Validasi", "label": "Validasi", "tiers": ("Lite", "Standard", "Full"), "docs": ["progress/PROGRESS.md", "15-decision-log.md"]},
    {"id": "coding_handoff", "order": 15, "stage": "Handoff", "label": "Coding handoff", "tiers": ("Lite", "Standard", "Full"), "docs": ["17-coding-handoff.md"]},
]


class InterviewOrchestrator:
    """Computes tier recommendations, global context, interview progress, and recovery state."""

    def __init__(
        self,
        repo_root: Path,
        core: CoreAdapter,
        sessions: SessionManager,
        docs: DocumentEngine,
        references: Optional[ReferencesManager] = None,
        global_context_root: Optional[Path] = None,
    ) -> None:
        self.repo_root = Path(repo_root).resolve()
        self.core = core
        self.sessions = sessions
        self.docs = docs
        self.references = references
        self.global_context_root = (
            Path(global_context_root).resolve()
            if global_context_root is not None
            else (self.repo_root / "00-global-context").resolve()
        )

    def recommend_tier(self, idea_text: str) -> TierRecommendationResponse:
        text = (idea_text or "").lower()
        full_keywords = (
            "pembayaran", "payment", "checkout", "e-commerce", "ecommerce", "marketplace",
            "toko online", "saas", "langganan", "subscription", "multi-role", "multi role",
            "vendor", "pembeli", "penjual", "ongkir", "webhook", "midtrans", "xendit",
            "kasir", "pos", "erp",
        )
        standard_keywords = (
            "login", "akun", "dashboard", "admin", "database", "simpan data", "crud",
            "portal", "inventaris", "stok", "reservasi", "booking", "jadwal", "tugas",
            "pegawai", "anggota", "absensi", "siswa", "kasus", "tiket", "laporan",
            "kelola", "aplikasi", "sistem",
        )
        lite_keywords = (
            "landing page", "profil", "company profile", "portofolio", "portfolio",
            "brosur", "katalog", "undangan", "menu", "whatsapp", "statis", "halaman depan",
        )

        if any(k in text for k in full_keywords):
            return TierRecommendationResponse(
                recommended_tier="Full",
                title="Skala Lengkap (Full)",
                reason_plain=(
                    "Ide Anda melibatkan alur transaksi, pembayaran, integrasi pihak ketiga, "
                    "atau banyak jenis peran pengguna sekaligus. Paket lengkap memastikan "
                    "aturan keamanan, API, dan alur datanya terencana rapi."
                ),
                document_count=17,
                highlights=[
                    "Mencakup seluruh 17 dokumen dari ide, desain, database, API, hingga keamanan.",
                    "Cocok untuk toko online, SaaS berlangganan, atau marketplace.",
                ],
            )
        if any(k in text for k in standard_keywords) and not any(k in text for k in lite_keywords):
            return TierRecommendationResponse(
                recommended_tier="Standard",
                title="Aplikasi Kerja & Data (Standard)",
                reason_plain=(
                    "Ide Anda membutuhkan penyimpanan data, akun/login, atau dashboard kerja, "
                    "tetapi belum sekompleks marketplace penuh. Paket ini pas agar tetap terstruktur tanpa berlebihan."
                ),
                document_count=16,
                highlights=[
                    "Mencakup fitur, alur pengguna, desain, database, dan keamanan akun.",
                    "Dokumen API hanya diisi bila ada koneksi ke layanan luar.",
                ],
            )
        if text.strip():
            # If user didn't mention static/landing keywords and described an interactive app
            if len(text.split()) > 15 and any(w in text for w in ("pengguna", "tim", "data", "catat", "pantau")):
                return TierRecommendationResponse(
                    recommended_tier="Standard",
                    title="Aplikasi Kerja & Data (Standard)",
                    reason_plain=(
                        "Deskripsi Anda mengarah ke website yang menyimpan dan mengelola data pengguna. "
                        "Paket ini mencakup desain dan struktur data secukupnya."
                    ),
                    document_count=16,
                    highlights=[
                        "Fokus pada kebutuhan fitur inti, desain, database, dan aturan akses.",
                        "Menghindari kerumitan dokumen API jika belum dibutuhkan.",
                    ],
                )
        return TierRecommendationResponse(
            recommended_tier="Lite",
            title="Cepat & Ringkas (Lite)",
            reason_plain=(
                "Cocok untuk website informasi, profil usaha, portofolio, atau halaman promosi "
                "yang mengarahkan pengunjung ke kontak/WhatsApp tanpa perlu login atau database rumit."
            ),
            document_count=8,
            highlights=[
                "Hanya 8 dokumen inti: ide, target pengunjung, desain, daftar halaman, uji coba, dan ringkasan coding.",
                "Paling cepat selesai agar bisa langsung ke tahap pembuatan tampilan.",
            ],
        )

    def read_global_context(self) -> dict[str, Any]:
        gc_dir = self.global_context_root
        files = [
            "01-working-preferences.md",
            "02-design-preferences.md",
            "03-design-reference-guide.md",
            "04-anti-patterns.md",
        ]
        items: list[dict[str, Any]] = []
        for fname in files:
            fpath = gc_dir / fname
            if fpath.is_file():
                content = fpath.read_text(encoding="utf-8")
                items.append(
                    {
                        "filename": fname,
                        "configured": "BELUM DIISI" not in content[:200],
                        "excerpt": content[:1500],
                    }
                )
        return {
            "files": items,
            "summary": "Preferensi kerja, selera desain, panduan referensi, dan anti-patterns global.",
        }

    def topics_for_tier(self, tier: str) -> list[dict[str, Any]]:
        return [t for t in INTERVIEW_TOPICS if tier in t["tiers"]]

    def compute_interview_progress(self, session: dict[str, Any], tier: str) -> dict[str, Any]:
        topics = self.topics_for_tier(tier)
        current_topic = session.get("current_topic", "ide_dan_tujuan")
        idx = next((i for i, t in enumerate(topics) if t["id"] == current_topic), 0)
        answered = int(session.get("questions_answered_count", 0))
        needs_checkpoint = answered > 0 and answered % 4 == 0
        return {
            "topics": topics,
            "current_topic_index": idx,
            "current_topic": topics[idx] if topics else None,
            "total_topics": len(topics),
            "questions_asked": int(session.get("questions_asked_count", 0)),
            "questions_answered": answered,
            "needs_summary_checkpoint": needs_checkpoint,
            "percent": min(100, int(((idx + 1) / max(len(topics), 1)) * 100)),
        }

    def build_project_context_for_agent(
        self,
        session_id: str,
        *,
        include_global_context: bool = True,
        include_history: bool = True,
    ) -> dict[str, Any]:
        session = self.sessions.get_session(session_id)
        project = self.sessions.get_project_by_id(session["project_id"])
        if not project:
            raise ValueError("Proyek sesi tidak ditemukan.")
        docs_summary = self.docs.list_documents(project["slug"])
        decisions = self.sessions.list_decisions(project["id"])
        progress = self.compute_interview_progress(session, project["tier"])
        qa_history = self.sessions.list_qa_history(session_id) if include_history else []
        answered_pairs = [
            {
                "sequence_no": q["sequence_no"],
                "topic": q["topic"],
                "prompt": q["prompt"],
                "answer_kind": q["answer"]["answer_kind"],
                "selected_options": q["answer"]["selected_options"],
                "free_text": q["answer"]["free_text"],
            }
            for q in qa_history
            if q.get("answer")
        ]

        context: dict[str, Any] = {
            "project": {
                "slug": project["slug"],
                "display_name": project["display_name"],
                "tier": project["tier"],
                "privacy_mode": project["privacy_mode"],
                "idea_summary": project["idea_summary"],
            },
            "session": {
                "id": session["id"],
                "status": session["status"],
                "mode": session["mode"],
                "current_stage": session["current_stage"],
                "current_topic": session["current_topic"],
                "questions_asked": session["questions_asked_count"],
                "questions_answered": session["questions_answered_count"],
                "summary_checkpoint": session["summary_checkpoint"],
            },
            "interview_rules": {
                "language": "Bahasa Indonesia sehari-hari, ramah pemula",
                "questions_per_turn": 1,
                "start_with_problem_not_tech": True,
                "summarize_every_n_answers": 4,
                "needs_summary_checkpoint_now": progress["needs_summary_checkpoint"],
                "never_reask_answered_topics": True,
                "never_mark_document_approved": True,
                "never_approve_decision_as_agent": True,
            },
            "topics_for_tier": progress["topics"],
            "documents": docs_summary["documents"],
            "decisions": decisions,
            "answered_history": answered_pairs,
        }
        if self.references is not None:
            context["references"] = self.references.list_all_for_agent_context(project["slug"])
        if include_global_context:
            context["global_context"] = self.read_global_context()
        return context

    def build_agent_system_prompt(self, session_id: str) -> str:
        ctx = self.build_project_context_for_agent(session_id, include_global_context=False, include_history=True)
        proj = ctx["project"]
        answered_lines = "\n".join(
            f"- [{item['topic']}] Q: {item['prompt']} -> A ({item['answer_kind']}): "
            f"{', '.join(item['selected_options'])} {item['free_text']}".strip()
            for item in ctx["answered_history"][-12:]
        )
        refs_info = ctx.get("references") or {}
        annotated_refs = list(refs_info.get("annotated_items") or [])
        ref_lines: list[str] = []
        for item in annotated_refs[:20]:
            parts: list[str] = []
            if item.get("liked"):
                parts.append(f"Disukai: {item['liked']}")
            if item.get("avoid"):
                parts.append(f"Hindari: {item['avoid']}")
            if item.get("notes"):
                parts.append(f"Catatan: {item['notes']}")
            suffix = f" ({'; '.join(parts)})" if parts else ""
            ref_lines.append(f"- {item['relative_path']}{suffix}")
        ref_section = (
            "\nFILE REFERENSI DESAIN PENGGUNA (LIHAT JIKA RELEVAN DENGAN VISUAL):\n"
            + "\n".join(ref_lines)
            + "\n"
            if ref_lines
            else ""
        )
        return (
            "Kamu adalah Web Plan AI Planning Partner (Product Consultant, UI/UX Strategist, "
            "Technical Architect) yang berbicara langsung kepada pengguna awam melalui Web Plan Studio.\n\n"
            f"PROYEK AKTIF: {proj['display_name']} (folder slug: {proj['slug']}, Tier: {proj['tier']})\n"
            f"IDE AWAL PENGGUNA: {proj['idea_summary'] or '(belum diisi)'}\n\n"
            "ATURAN WAJIB:\n"
            "1. DILARANG menulis kode aplikasi.\n"
            "2. Seluruh komunikasi kepada pengguna WAJIB memakai tool MCP Web Plan Studio (`ask_user`, "
            "`show_recommendation`, `request_confirmation`), JANGAN hanya mencetak pertanyaan di stdout.\n"
            "3. Ajukan SATU pertanyaan utama per giliran dengan bahasa Indonesia sehari-hari.\n"
            "4. Mulai dari masalah, pengguna, dan tujuan bisnis sebelum menyentuh teknologi.\n"
            "5. Jangan pernah menanyakan ulang hal yang sudah dijawab pengguna.\n"
            "6. Rangkum setiap 3-5 jawaban dan minta koreksi dengan `request_confirmation`.\n"
            "7. Gunakan `save_project_decision` untuk usulan keputusan (`PROPOSED`) dan `update_project_document` "
            "dengan status `MENUNGGU PERSETUJUAN`. Kamu DILARANG keras menandai dokumen `DISETUJUI` atau "
            "mengubah status keputusan menjadi `APPROVED` tanpa persetujuan eksplisit pengguna di UI.\n"
            "8. Jangan pernah meminta atau menulis secret, password, atau API key nyata.\n"
            + ref_section
            + (f"\nRIWAYAT JAWABAN TERAKHIR (JANGAN TANYA ULANG):\n{answered_lines}\n" if answered_lines else "")
        )
