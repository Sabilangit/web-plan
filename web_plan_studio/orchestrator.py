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

        matched_full = [k for k in full_keywords if k in text]
        matched_standard = [k for k in standard_keywords if k in text]
        matched_lite = [k for k in lite_keywords if k in text]

        if matched_full:
            signals = ", ".join(matched_full[:5])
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
                    f"Sinyal kebutuhan terdeteksi: {signals}.",
                    "Mencakup seluruh 17 dokumen dari ide, desain, database, API, hingga keamanan.",
                    "Cocok untuk toko online, SaaS berlangganan, atau marketplace.",
                ],
            )
        if matched_standard:
            signals = ", ".join(matched_standard[:5])
            extra = (
                " Meskipun juga ada halaman katalog/profil, kebutuhan login/pengelolaan data "
                "membuat paket Standard jauh lebih aman."
                if matched_lite
                else ""
            )
            return TierRecommendationResponse(
                recommended_tier="Standard",
                title="Aplikasi Kerja & Data (Standard)",
                reason_plain=(
                    "Ide Anda membutuhkan penyimpanan data, akun/login, atau dashboard kerja, "
                    f"tetapi belum sekompleks marketplace penuh.{extra}"
                ),
                document_count=16,
                highlights=[
                    f"Sinyal kebutuhan terdeteksi: {signals}.",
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
        lite_highlights = [
            "Hanya 8 dokumen inti: ide, target pengunjung, desain, daftar halaman, uji coba, dan ringkasan coding.",
            "Paling cepat selesai agar bisa langsung ke tahap pembuatan tampilan.",
        ]
        if matched_lite:
            lite_highlights.insert(0, f"Sinyal kebutuhan terdeteksi: {', '.join(matched_lite[:5])}.")
        return TierRecommendationResponse(
            recommended_tier="Lite",
            title="Cepat & Ringkas (Lite)",
            reason_plain=(
                "Cocok untuk website informasi, profil usaha, portofolio, atau halaman promosi "
                "yang mengarahkan pengunjung ke kontak/WhatsApp tanpa perlu login atau database rumit."
            ),
            document_count=8,
            highlights=lite_highlights,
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
        all_events = self.sessions.list_events(session_id, after_id=0)
        user_notes = [
            {
                "id": ev["id"],
                "message": str((ev.get("payload") or {}).get("message", "")),
                "target_document": (ev.get("payload") or {}).get("target_document"),
                "created_at": ev["created_at"],
            }
            for ev in all_events
            if ev.get("event_type") == "user.note"
        ][-25:]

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
            "user_notes": user_notes,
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
        notes_lines = "\n".join(
            f"- [{n['target_document'] or 'umum'}] {n['message']}"
            for n in (ctx.get("user_notes") or [])[-10:]
            if n.get("message")
        )
        notes_section = (
            "\nCATATAN & PERMINTAAN REVISI TERBARU DARI PENGGUNA (WAJIB DIPERHATIKAN):\n"
            + notes_lines
            + "\n"
            if notes_lines
            else ""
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
            + notes_section
            + (f"\nRIWAYAT JAWABAN TERAKHIR (JANGAN TANYA ULANG):\n{answered_lines}\n" if answered_lines else "")
        )

    def next_manual_question_spec(self, session_id: str) -> Optional[dict[str, Any]]:
        """Return the next structured guided question for offline/manual planning mode."""
        session = self.sessions.get_session(session_id)
        project = self.sessions.get_project_by_id(session["project_id"])
        if not project:
            return None
        topics = self.topics_for_tier(project["tier"])
        qa_history = self.sessions.list_qa_history(session_id)
        answered_topics = {q["topic"] for q in qa_history if q.get("answer")}

        manual_prompts: dict[str, dict[str, Any]] = {
            "ide_dan_tujuan": {
                "question_type": "single_choice",
                "prompt": f"Apa tujuan utama website/aplikasi '{project['display_name']}' saat pertama kali diluncurkan?",
                "helper_text": "Pilih tujuan paling utama agar ruang lingkup tetap fokus dan cepat jadi.",
                "options": [
                    {"id": "info_wa", "label": "Memperkenalkan usaha & mengarahkan ke WhatsApp / kontak", "description": "Cocok untuk profil usaha, katalog, atau jasa."},
                    {"id": "kelola_data", "label": "Membantu tim/pengguna mencatat & mengelola data harian", "description": "Ada login, form input, dan dashboard ringkas."},
                    {"id": "transaksi", "label": "Menjual produk/layanan secara online (order / pembayaran)", "description": "Alur keranjang, checkout, atau langganan."},
                    {"id": "portofolio", "label": "Menampilkan portofolio, karya, atau profil profesional", "description": "Fokus ke kredibilitas dan kemudahan dihubungi."},
                ],
                "target_doc": "01-project-brief.md",
            },
            "target_pengguna": {
                "question_type": "multiple_choice",
                "prompt": "Siapa saja yang akan memakai website/aplikasi ini, dan lewat perangkat apa mereka paling sering mengaksesnya?",
                "helper_text": "Boleh pilih lebih dari satu atau tambahkan penjelasan di bawah.",
                "options": [
                    {"id": "hp_pelanggan", "label": "Pelanggan / pengunjung umum (mayoritas lewat HP)", "description": "Tampilan harus ringan dan nyaman di layar ponsel."},
                    {"id": "laptop_tim", "label": "Tim internal / staf (mayoritas lewat laptop/desktop)", "description": "Fokus ke kecepatan input data dan tabel yang jelas."},
                    {"id": "admin_owner", "label": "Pemilik usaha / admin pengelola konten", "description": "Perlu cara mudah memperbarui konten atau melihat ringkasan."},
                ],
                "target_doc": "03-user-personas.md",
            },
            "aktivitas_dan_fitur": {
                "question_type": "text",
                "prompt": "Ceritakan 3–5 aktivitas paling penting yang harus bisa dilakukan pengguna di versi pertama (MVP).",
                "helper_text": "Tulis singkat dengan bahasa sehari-hari, misal: '1. Login staf, 2. Catat pesanan masuk, 3. Lihat rekap harian'.",
                "options": [],
                "target_doc": "02-product-requirements.md",
            },
            "mvp_dan_prioritas": {
                "question_type": "text",
                "prompt": "Fitur apa saja yang BISA DITUNDA dulu (NOT NOW) agar versi pertama cepat selesai?",
                "helper_text": "Menentukan batas 'belum dulu' mencegah AI membuat fitur berlebihan.",
                "options": [],
                "target_doc": "05-feature-specification.md",
            },
            "halaman_dan_navigasi": {
                "question_type": "multiple_choice",
                "prompt": "Halaman apa saja yang wajib ada di website/aplikasi ini?",
                "helper_text": "Centang yang perlu, atau tulis halaman tambahan di kolom bebas.",
                "options": [
                    {"id": "home", "label": "Beranda / Landing Page", "description": "Ringkasan nilai utama & ajakan aksi."},
                    {"id": "katalog", "label": "Katalog Produk / Layanan / Menu", "description": "Daftar item dengan foto, harga, dan detail."},
                    {"id": "tentang", "label": "Tentang Kami & Testimoni", "description": "Cerita brand dan bukti kepercayaan."},
                    {"id": "kontak", "label": "Kontak / Lokasi / Formulir Pesan", "description": "Tombol WhatsApp, peta, atau form kontak."},
                    {"id": "dashboard", "label": "Dashboard / Area Pengguna (Login)", "description": "Halaman kerja setelah masuk akun."},
                ],
                "target_doc": "07-page-specification.md",
            },
            "arah_visual": {
                "question_type": "single_choice",
                "prompt": "Nuansa tampilan seperti apa yang paling cocok untuk brand Anda?",
                "helper_text": "Tip: Anda juga bisa mengunggah screenshot contoh di menu 'Referensi Desain'.",
                "options": [
                    {"id": "hangat", "label": "Hangat, ramah, dan bersih (editorial / UMKM modern)", "description": "Latar terang hangat, foto besar, tipografi nyaman dibaca."},
                    {"id": "profesional", "label": "Tegas, rapi, dan korporat modern", "description": "Warna netral + aksen biru/hijau tua, struktur presisi."},
                    {"id": "minimalis", "label": "Minimalis & fokus ke konten / karya", "description": "Banyak ruang kosong, monokrom + satu warna aksen."},
                    {"id": "gelap", "label": "Modern gelap (dark theme) bernuansa teknologi", "description": "Latar gelap dengan kontras teks tajam."},
                ],
                "target_doc": "06-visual-direction.md",
            },
            "design_system": {
                "question_type": "single_choice",
                "prompt": "Apakah Anda sudah memiliki warna brand, logo, atau font tertentu?",
                "helper_text": "Jika belum ada, tuliskan kesan warna yang disukai atau klik Minta rekomendasi AI.",
                "options": [
                    {"id": "sudah_ada", "label": "Sudah punya logo & warna brand (tulis di catatan bawah)", "description": "Sebutkan warna utamanya, mis. hijau tua & krem."},
                    {"id": "belum_ada", "label": "Belum punya — buat palet warna yang cocok dari arah visual", "description": "Gunakan standar kontras tinggi yang mudah dibaca."},
                ],
                "target_doc": "08-design-system.md",
            },
            "login_role_akses": {
                "question_type": "single_choice",
                "prompt": "Bagaimana aturan login dan pembagian peran pengguna di aplikasi ini?",
                "helper_text": "Pilih skema paling sederhana yang memenuhi kebutuhan keamanan Anda.",
                "options": [
                    {"id": "single_admin", "label": "Hanya Admin yang login (pengunjung umum tanpa akun)", "description": "Paling sederhana dan aman."},
                    {"id": "user_admin", "label": "Dua peran: Pengguna/Anggota dan Admin", "description": "Pengguna hanya melihat datanya sendiri."},
                    {"id": "multi_role", "label": "Lebih dari dua peran (mis. Owner, Staf, Pelanggan)", "description": "Tuliskan detail peran di kolom catatan."},
                ],
                "target_doc": "12-security-specification.md",
            },
            "data_dan_database": {
                "question_type": "text",
                "prompt": "Data utama apa saja yang perlu disimpan secara permanen?",
                "helper_text": "Contoh: data pelanggan, daftar produk, transaksi pesanan, jadwal booking.",
                "options": [],
                "target_doc": "10-database-schema.md",
            },
            "integrasi_teknis": {
                "question_type": "multiple_choice",
                "prompt": "Apakah aplikasi perlu terhubung ke layanan luar (integrasi)?",
                "helper_text": "Pilih layanan yang benar-benar diperlukan pada versi pertama.",
                "options": [
                    {"id": "none", "label": "Tidak ada integrasi eksternal khusus", "description": "Semua berjalan mandiri di aplikasi."},
                    {"id": "wa", "label": "Tautan / notifikasi WhatsApp", "description": "Mengarahkan pesan atau notifikasi ke WA."},
                    {"id": "email", "label": "Pengiriman Email (verifikasi / notifikasi)", "description": "Notifikasi otomatis lewat email."},
                    {"id": "payment", "label": "Payment Gateway (Midtrans / Xendit / QRIS)", "description": "Pembayaran otomatis & status transaksi."},
                ],
                "target_doc": "09-technical-architecture.md",
            },
            "keamanan": {
                "question_type": "single_choice",
                "prompt": "Apakah aplikasi menyimpan data sensitif (seperti data pribadi, keuangan, atau dokumen rahasia)?",
                "helper_text": "Ini menentukan ketatnya aturan enkripsi, audit log, dan izin akses.",
                "options": [
                    {"id": "dasar", "label": "Data standar saja (nama, kontak, konten katalog)", "description": "Standar keamanan login & validasi input."},
                    {"id": "sensitif", "label": "Ya, ada data sensitif/transaksi yang wajib dilindungi ketat", "description": "Perlu isolasi akses ketat & pencatatan aktivitas."},
                ],
                "target_doc": "12-security-specification.md",
            },
            "roadmap": {
                "question_type": "single_choice",
                "prompt": "Target kecepatan rilis versi pertama seperti apa yang Anda inginkan?",
                "helper_text": "Membantu membagi urutan pengerjaan menjadi fase yang realistis.",
                "options": [
                    {"id": "cepat", "label": "Secepat mungkin (MVP inti dulu dalam 1–2 minggu)", "description": "Fokus ke fitur paling vital."},
                    {"id": "bertahap", "label": "Bertahap & rapi (Fondasi → Fitur Inti → Poles)", "description": "Seimbang antara kecepatan dan kelengkapan."},
                ],
                "target_doc": "13-project-roadmap.md",
            },
            "acceptance_criteria": {
                "question_type": "text",
                "prompt": "Hal apa yang harus berhasil saat Anda mencoba website ini nanti agar dianggap 'berhasil dan siap pakai'?",
                "helper_text": "Contoh: 'Pengunjung di HP bisa buka katalog dalam <3 detik dan klik pesan ke WhatsApp dengan teks otomatis'.",
                "options": [],
                "target_doc": "14-acceptance-criteria.md",
            },
            "validasi": {
                "question_type": "confirmation",
                "prompt": "Seluruh topik utama sudah terjawab! Apakah Anda siap meninjau dokumen di menu 'Dokumen Rencana' dan menyetujuinya di 'Tinjau & Setujui'?",
                "helper_text": "Setelah ini Anda dapat menyempurnakan dokumen secara manual atau menghubungkan AI agent untuk merapikan spesifikasi final.",
                "options": [],
                "target_doc": "15-decision-log.md",
            },
            "coding_handoff": {
                "question_type": "info",
                "prompt": "Langkah terakhir: lengkapi dokumen yang masih memiliki placeholder, setujui di halaman 'Tinjau & Setujui', lalu buat paket siap coding di 'Paket Siap Coding'.",
                "helper_text": "Anda tetap bisa menghubungkan AI agent kapan saja untuk membantu mengisi draf dokumen secara otomatis.",
                "options": [],
                "target_doc": "17-coding-handoff.md",
            },
        }

        for topic in topics:
            tid = topic["id"]
            if tid not in answered_topics and tid in manual_prompts:
                spec = dict(manual_prompts[tid])
                spec["topic"] = tid
                spec["stage"] = topic["stage"]
                spec["topic_label"] = topic["label"]
                return spec
        return None
