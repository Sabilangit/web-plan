"""Markdown-authoritative Document Engine for Web Plan Studio."""

from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

_SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from web_plan_integrity import _is_reparse_point  # noqa: E402
from web_plan_lifecycle import (  # noqa: E402
    CHANGE_EVENT_HEADERS,
    CHANGE_HEADERS,
    CHANGE_TRANSITIONS,
    DECISION_EVENT_HEADERS,
    inspect_lifecycle,
)
from web_plan_validator import (  # noqa: E402
    DOCUMENT_FILES,
    DOCUMENT_STATUSES,
    DOC_STATUS_RE,
    TIER_MATRIX,
    _placeholder_line,
)

from .core_adapter import CoreAdapter
from .security import (
    StudioSecurityError,
    detect_high_confidence_secrets,
    safe_resolve_within,
)
from .session_manager import SessionManager


class DocumentConflictError(Exception):
    """Raised when a document changed externally since base_sha256."""

    def __init__(
        self,
        message: str,
        *,
        relative_path: str,
        expected_sha256: Optional[str],
        actual_sha256: str,
        disk_content: str,
    ) -> None:
        super().__init__(message)
        self.relative_path = relative_path
        self.expected_sha256 = expected_sha256
        self.actual_sha256 = actual_sha256
        self.disk_content = disk_content


class DocumentPolicyError(Exception):
    """Raised when a document operation violates safety or approval rules."""


DOCUMENT_METADATA: dict[int, dict[str, str]] = {
    1: {
        "title": "Ringkasan Ide & Tujuan Proyek",
        "plain_desc": "Masalah utama, tujuan website, siapa pemakainya, dan batasan proyek.",
        "group_id": "ide_pengguna",
        "group_title": "1. Ide & Target Pengguna",
        "group_desc": "Memahami masalah yang ingin diselesaikan dan siapa yang akan memakai aplikasi.",
    },
    3: {
        "title": "Profil Pengguna Utama",
        "plain_desc": "Kebiasaan pengguna, perangkat yang dipakai (HP/laptop), dan kendala mereka.",
        "group_id": "ide_pengguna",
        "group_title": "1. Ide & Target Pengguna",
        "group_desc": "Memahami masalah yang ingin diselesaikan dan siapa yang akan memakai aplikasi.",
    },
    2: {
        "title": "Kebutuhan Produk & Prioritas Fitur",
        "plain_desc": "Daftar peran pengguna dan fitur wajib (MUST) vs fitur yang ditunda (NOT NOW).",
        "group_id": "fitur_alur",
        "group_title": "2. Fitur & Alur Kerja",
        "group_desc": "Menentukan apa saja yang bisa dilakukan pengguna dan langkah-langkahnya.",
    },
    4: {
        "title": "Alur Langkah Pengguna",
        "plain_desc": "Langkah berurutan pengguna dari membuka website sampai tujuan tercapai.",
        "group_id": "fitur_alur",
        "group_title": "2. Fitur & Alur Kerja",
        "group_desc": "Menentukan apa saja yang bisa dilakukan pengguna dan langkah-langkahnya.",
    },
    5: {
        "title": "Detail Setiap Fitur",
        "plain_desc": "Aturan detail tombol, form, validasi, dan kondisi kosong/error tiap fitur.",
        "group_id": "fitur_alur",
        "group_title": "2. Fitur & Alur Kerja",
        "group_desc": "Menentukan apa saja yang bisa dilakukan pengguna dan langkah-langkahnya.",
    },
    6: {
        "title": "Arah Tampilan & Nuansa Visual",
        "plain_desc": "Kesan visual, palet warna, referensi gaya, dan aset logo/gambar.",
        "group_id": "tampilan_halaman",
        "group_title": "3. Tampilan & Halaman",
        "group_desc": "Menentukan gaya visual, daftar halaman, dan standar desain yang konsisten.",
    },
    7: {
        "title": "Daftar Halaman & Navigasi",
        "plain_desc": "Halaman apa saja yang ada di website dan isi penting di tiap halaman.",
        "group_id": "tampilan_halaman",
        "group_title": "3. Tampilan & Halaman",
        "group_desc": "Menentukan gaya visual, daftar halaman, dan standar desain yang konsisten.",
    },
    8: {
        "title": "Standar Desain (Design System)",
        "plain_desc": "Aturan warna, ukuran huruf, jarak antar elemen, dan kenyamanan akses.",
        "group_id": "tampilan_halaman",
        "group_title": "3. Tampilan & Halaman",
        "group_desc": "Menentukan gaya visual, daftar halaman, dan standar desain yang konsisten.",
    },
    9: {
        "title": "Arsitektur & Teknologi",
        "plain_desc": "Pilihan teknologi aplikasi, hosting, dan struktur proyek yang direkomendasikan.",
        "group_id": "teknis_keamanan",
        "group_title": "4. Teknis & Keamanan",
        "group_desc": "Fondasi teknologi, penyimpanan data, koneksi layanan luar, dan perlindungan akun.",
    },
    10: {
        "title": "Struktur Penyimpanan Data",
        "plain_desc": "Data apa saja yang disimpan aplikasi dan hubungan antar data.",
        "group_id": "teknis_keamanan",
        "group_title": "4. Teknis & Keamanan",
        "group_desc": "Fondasi teknologi, penyimpanan data, koneksi layanan luar, dan perlindungan akun.",
    },
    11: {
        "title": "Koneksi & Pertukaran Data (API)",
        "plain_desc": "Kontrak komunikasi antar bagian aplikasi dan integrasi layanan pihak ketiga.",
        "group_id": "teknis_keamanan",
        "group_title": "4. Teknis & Keamanan",
        "group_desc": "Fondasi teknologi, penyimpanan data, koneksi layanan luar, dan perlindungan akun.",
    },
    12: {
        "title": "Aturan Keamanan & Hak Akses",
        "plain_desc": "Siapa boleh melihat atau mengubah apa, proteksi login, dan aturan privasi.",
        "group_id": "teknis_keamanan",
        "group_title": "4. Teknis & Keamanan",
        "group_desc": "Fondasi teknologi, penyimpanan data, koneksi layanan luar, dan perlindungan akun.",
    },
    13: {
        "title": "Urutan Tahap Pengerjaan",
        "plain_desc": "Pembagian kerja bertahap agar AI coding membangun dari fondasi sampai selesai.",
        "group_id": "rencana_handoff",
        "group_title": "5. Rencana Kerja, Keputusan & Serah Terima",
        "group_desc": "Target pengerjaan, syarat lulus uji, catatan keputusan, dan paket siap coding.",
    },
    14: {
        "title": "Syarat Aplikasi Dianggap Berhasil",
        "plain_desc": "Daftar skenario uji nyata untuk memastikan seluruh fitur berjalan benar.",
        "group_id": "rencana_handoff",
        "group_title": "5. Rencana Kerja, Keputusan & Serah Terima",
        "group_desc": "Target pengerjaan, syarat lulus uji, catatan keputusan, dan paket siap coding.",
    },
    15: {
        "title": "Catatan Keputusan Penting",
        "plain_desc": "Rekam jejak seluruh keputusan yang sudah Anda setujui secara eksplisit.",
        "group_id": "rencana_handoff",
        "group_title": "5. Rencana Kerja, Keputusan & Serah Terima",
        "group_desc": "Target pengerjaan, syarat lulus uji, catatan keputusan, dan paket siap coding.",
    },
    16: {
        "title": "Riwayat Perubahan Rencana",
        "plain_desc": "Catatan apabila ada perubahan lingkup atau desain di tengah proses.",
        "group_id": "rencana_handoff",
        "group_title": "5. Rencana Kerja, Keputusan & Serah Terima",
        "group_desc": "Target pengerjaan, syarat lulus uji, catatan keputusan, dan paket siap coding.",
    },
    17: {
        "title": "Paket Instruksi Siap Coding",
        "plain_desc": "Ringkasan utama satu pintu yang akan diserahkan ke AI Coding Agent.",
        "group_id": "rencana_handoff",
        "group_title": "5. Rencana Kerja, Keputusan & Serah Terima",
        "group_desc": "Target pengerjaan, syarat lulus uji, catatan keputusan, dan paket siap coding.",
    },
}

STATUS_LINE_RE = re.compile(r"(^\s*-\s+\*\*Status:\*\*\s*`)([^`]+)(`\s*$)", re.MULTILINE)
UPDATED_LINE_RE = re.compile(r"(^\s*-\s+\*\*Terakhir diperbarui:\*\*\s*`)([^`]+)(`\s*$)", re.MULTILINE)
ASSUMPTION_TAG_RE = re.compile(r"\[(FAKTA|ASUMSI|REKOMENDASI AI|DISETUJUI|MENUNGGU PERSETUJUAN|DITOLAK)\]")


def sha256_text(content: str) -> str:
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def extract_document_status(content: str) -> str:
    match = DOC_STATUS_RE.search(content)
    return match.group(1) if match else "BELUM DIISI"


def extract_info_classifications(content: str) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {
        "confirmed": [],
        "proposed": [],
        "assumed": [],
        "pending": [],
        "rejected": [],
    }
    tag_map = {
        "FAKTA": "confirmed",
        "DISETUJUI": "confirmed",
        "REKOMENDASI AI": "proposed",
        "ASUMSI": "assumed",
        "MENUNGGU PERSETUJUAN": "pending",
        "DITOLAK": "rejected",
    }
    for lineno, line in enumerate(content.splitlines(), start=1):
        for match in ASSUMPTION_TAG_RE.finditer(line):
            bucket = tag_map[match.group(1)]
            result[bucket].append(
                {
                    "line": lineno,
                    "tag": match.group(1),
                    "text": line.strip()[:220],
                }
            )
    return result


def count_placeholders(content: str) -> tuple[int, list[int]]:
    lines: list[int] = []
    for idx, line in enumerate(content.splitlines(), start=1):
        if _placeholder_line(line):
            lines.append(idx)
    return len(lines), lines[:25]


class DocumentEngine:
    """Safe Markdown reader/writer preserving Web Plan templates, snapshots, and approval gates."""

    def __init__(self, core: CoreAdapter, sessions: SessionManager) -> None:
        self.core = core
        self.sessions = sessions

    def _allowed_document_paths(self) -> dict[str, int]:
        allowed = {filename: num for num, filename in DOCUMENT_FILES.items()}
        allowed["progress/PROGRESS.md"] = 0
        allowed["README.md"] = -1
        return allowed

    def _atomic_write_in_project(self, project_root: Path, target_path: Path, content: str) -> None:
        normalized = content.replace("\r\n", "\n")
        encoded = normalized.encode("utf-8")
        temp_dir = project_root / ".web-plan" / "tmp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_info = temp_dir.lstat()
        if _is_reparse_point(temp_dir, temp_info) or not stat.S_ISDIR(temp_info.st_mode):
            raise DocumentPolicyError("Folder temporary proyek tidak aman.")
        temp_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", prefix=".doc-", suffix=".tmp", dir=str(temp_dir), delete=False
            ) as tmp:
                temp_path = Path(tmp.name)
                tmp.write(encoded)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(str(temp_path), str(target_path))
            temp_path = None
        finally:
            if temp_path is not None and temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    def _sync_status_header(self, content: str, new_status: str) -> str:
        today = datetime.now(timezone.utc).date().isoformat()
        if STATUS_LINE_RE.search(content):
            content = STATUS_LINE_RE.sub(rf"\g<1>{new_status}\g<3>", content, count=1)
        if UPDATED_LINE_RE.search(content):
            content = UPDATED_LINE_RE.sub(rf"\g<1>{today}\g<3>", content, count=1)
        return content

    def _sync_progress_tracker(
        self,
        project_root: Path,
        doc_number: int,
        new_status: str,
        note: Optional[str] = None,
        stage_label: Optional[str] = None,
    ) -> None:
        if doc_number not in DOCUMENT_FILES:
            return
        progress_path = project_root / "progress" / "PROGRESS.md"
        if not progress_path.is_file():
            return
        text = progress_path.read_text(encoding="utf-8")
        today = datetime.now(timezone.utc).date().isoformat()
        filename = DOCUMENT_FILES[doc_number]
        row_re = re.compile(
            rf"^(\|\s*{doc_number:02d}\s*\|\s*`{re.escape(filename)}`\s*\|\s*[^|]*\|\s*`)([^`]+)(`\s*\|\s*)([^|]*)(\|)$",
            re.MULTILINE,
        )
        lines = text.splitlines()
        updated_lines: list[str] = []
        for line in lines:
            if line.startswith("- **Terakhir diperbarui:**"):
                line = f"- **Terakhir diperbarui:** `{today}`"
            elif stage_label and line.startswith("- **Tahap sekarang:**"):
                line = f"- **Tahap sekarang:** `{stage_label}`"
            match = row_re.fullmatch(line)
            if match:
                safe_note = (note if note is not None else match.group(4)).replace("|", "/").strip() or "-"
                line = f"{match.group(1)}{new_status}{match.group(3)}{safe_note} |"
            updated_lines.append(line)

        # Compute overall status conservatively without claiming DISETUJUI unless all required are DISETUJUI
        content_after = "\n".join(updated_lines) + "\n"
        self._atomic_write_in_project(project_root, progress_path, content_after)

    def _effective_requirements(self, project_root: Path, tier: str) -> dict[int, str]:
        req = dict(TIER_MATRIX.get(tier, TIER_MATRIX["Standard"]))
        if tier == "Standard":
            cond = self.core.conditional_status(project_root)
            if cond.get("api_required") is True:
                req[11] = "Required"
        return req

    def list_documents(self, project_slug: str) -> dict[str, Any]:
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        project_root = Path(project["root_path"])
        tier = project["tier"]
        requirements = self._effective_requirements(project_root, tier)

        docs: list[dict[str, Any]] = []
        groups_map: dict[str, dict[str, Any]] = {}

        for number in sorted(DOCUMENT_FILES):
            rel = DOCUMENT_FILES[number]
            meta = DOCUMENT_METADATA[number]
            target = safe_resolve_within(project_root, rel)
            exists = target.is_file()
            status = "BELUM DIISI"
            placeholder_count = 0
            sha = None
            classifications = {"confirmed": [], "proposed": [], "assumed": [], "pending": [], "rejected": []}
            if exists:
                content = target.read_text(encoding="utf-8")
                status = extract_document_status(content)
                placeholder_count, _ = count_placeholders(content)
                sha = sha256_text(content)
                classifications = extract_info_classifications(content)

            item = {
                "number": number,
                "relative_path": rel,
                "title": meta["title"],
                "plain_desc": meta["plain_desc"],
                "group_id": meta["group_id"],
                "group_title": meta["group_title"],
                "requirement": requirements.get(number, "Optional"),
                "exists": exists,
                "status": status,
                "placeholder_count": placeholder_count,
                "sha256": sha,
                "unconfirmed_assumptions_count": len(classifications["assumed"]) + len(classifications["proposed"]),
            }
            docs.append(item)
            if meta["group_id"] not in groups_map:
                groups_map[meta["group_id"]] = {
                    "group_id": meta["group_id"],
                    "title": meta["group_title"],
                    "description": meta["group_desc"],
                    "documents": [],
                }
            groups_map[meta["group_id"]]["documents"].append(item)

        required_docs = [d for d in docs if d["requirement"] == "Required"]
        approved_required = sum(1 for d in required_docs if d["status"] == "DISETUJUI")
        awaiting_approval = sum(1 for d in required_docs if d["status"] == "MENUNGGU PERSETUJUAN")
        return {
            "project_slug": project_slug,
            "tier": tier,
            "groups": list(groups_map.values()),
            "documents": docs,
            "summary": {
                "required_total": len(required_docs),
                "required_approved": approved_required,
                "awaiting_approval": awaiting_approval,
                "completion_percent": int((approved_required / len(required_docs)) * 100)
                if required_docs
                else 0,
            },
        }

    def read_document(self, project_slug: str, relative_path: str) -> dict[str, Any]:
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        allowed = self._allowed_document_paths()
        if relative_path not in allowed:
            raise StudioSecurityError(f"Dokumen '{relative_path}' tidak termasuk file proyek yang diizinkan.")
        project_root = Path(project["root_path"])
        target = safe_resolve_within(project_root, relative_path)
        if not target.is_file():
            raise DocumentPolicyError(f"Dokumen '{relative_path}' belum ada di folder proyek.")
        content = target.read_text(encoding="utf-8")
        sha = sha256_text(content)
        status = extract_document_status(content)
        placeholder_count, placeholder_lines = count_placeholders(content)
        classifications = extract_info_classifications(content)
        doc_num = allowed[relative_path]
        meta = DOCUMENT_METADATA.get(doc_num, {
            "title": "Ringkasan Progres Perencanaan" if relative_path == "progress/PROGRESS.md" else relative_path,
            "plain_desc": "Tracker status otomatis seluruh dokumen proyek.",
            "group_id": "rencana_handoff",
            "group_title": "Tracker",
        })
        self.sessions.record_document_snapshot(
            project["id"], relative_path, sha, status, "Snapshot pembacaan dokumen", "system", content
        )
        history = self.sessions.list_document_snapshots(project["id"], relative_path)
        return {
            "project_slug": project_slug,
            "relative_path": relative_path,
            "title": meta["title"],
            "plain_desc": meta["plain_desc"],
            "status": status,
            "sha256": sha,
            "content": content,
            "placeholder_count": placeholder_count,
            "placeholder_lines": placeholder_lines,
            "classifications": classifications,
            "history": history,
        }

    def write_document(
        self,
        project_slug: str,
        relative_path: str,
        content: str,
        *,
        actor: str,
        status: Optional[str] = None,
        base_sha256: Optional[str] = None,
        summary: str = "",
        allow_human_approval: bool = False,
        force_overwrite: bool = False,
    ) -> dict[str, Any]:
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        allowed = self._allowed_document_paths()
        if relative_path not in allowed or relative_path == "progress/PROGRESS.md":
            raise DocumentPolicyError(
                f"Dokumen '{relative_path}' tidak dapat diedit langsung lewat endpoint ini."
            )

        secret_hits = detect_high_confidence_secrets(content)
        if secret_hits:
            raise DocumentPolicyError(
                "Konten ditolak karena mengandung pola kredensial/secret berkeyakinan tinggi "
                f"({', '.join(secret_hits)}). Gunakan nama placeholder variabel saja."
            )

        if status is not None:
            if status not in DOCUMENT_STATUSES:
                raise DocumentPolicyError("Status dokumen tidak sesuai 5 status baku Web Plan.")
            if status == "DISETUJUI" and not allow_human_approval:
                raise DocumentPolicyError(
                    "AI agent dilarang menandai dokumen sebagai DISETUJUI. "
                    "Gunakan status MENUNGGU PERSETUJUAN dan minta konfirmasi pengguna."
                )

        project_root = Path(project["root_path"])
        target = safe_resolve_within(project_root, relative_path)

        current_content = target.read_text(encoding="utf-8") if target.is_file() else ""
        current_sha = sha256_text(current_content) if target.is_file() else ""
        latest_snapshot = self.sessions.get_latest_snapshot(project["id"], relative_path)

        if not force_overwrite and target.is_file():
            if base_sha256 is not None and base_sha256 != current_sha:
                raise DocumentConflictError(
                    "Dokumen telah berubah sejak terakhir dibuka. Tinjau perubahan sebelum menyimpan.",
                    relative_path=relative_path,
                    expected_sha256=base_sha256,
                    actual_sha256=current_sha,
                    disk_content=current_content,
                )
            if base_sha256 is None and latest_snapshot and latest_snapshot["sha256"] != current_sha:
                raise DocumentConflictError(
                    "Terdeteksi perubahan eksternal pada file Markdown di disk. "
                    "Konflik tidak ditimpa otomatis.",
                    relative_path=relative_path,
                    expected_sha256=latest_snapshot["sha256"],
                    actual_sha256=current_sha,
                    disk_content=current_content,
                )

        target_status = status or extract_document_status(content)
        if target_status == "DISETUJUI" and not allow_human_approval:
            target_status = "MENUNGGU PERSETUJUAN"

        final_content = self._sync_status_header(content, target_status)
        self._atomic_write_in_project(project_root, target, final_content)

        doc_num = allowed[relative_path]
        if doc_num > 0:
            note = summary.strip() or (
                "Disetujui pengguna" if target_status == "DISETUJUI" else "Diperbarui lewat Studio"
            )
            self._sync_progress_tracker(project_root, doc_num, target_status, note=note)

        new_sha = sha256_text(final_content)
        self.sessions.record_document_snapshot(
            project["id"],
            relative_path,
            new_sha,
            target_status,
            summary or f"Pembaruan oleh {actor}",
            actor,
            final_content,
        )
        placeholder_count, placeholder_lines = count_placeholders(final_content)
        return {
            "project_slug": project_slug,
            "relative_path": relative_path,
            "status": target_status,
            "sha256": new_sha,
            "placeholder_count": placeholder_count,
            "placeholder_lines": placeholder_lines,
        }

    def approve_document_by_human(
        self,
        project_slug: str,
        relative_path: str,
        *,
        approved_by: str,
        expected_sha256: Optional[str] = None,
    ) -> dict[str, Any]:
        doc = self.read_document(project_slug, relative_path)
        if expected_sha256 and doc["sha256"] != expected_sha256:
            raise DocumentConflictError(
                "Isi dokumen berubah sebelum Anda menyetujuinya. Muat ulang dan tinjau kembali.",
                relative_path=relative_path,
                expected_sha256=expected_sha256,
                actual_sha256=doc["sha256"],
                disk_content=doc["content"],
            )
        # Allow human approval even if optional placeholders exist, but surface count transparently
        return self.write_document(
            project_slug,
            relative_path,
            doc["content"],
            actor=f"human:{approved_by}",
            status="DISETUJUI",
            base_sha256=doc["sha256"],
            summary=f"Disetujui oleh {approved_by}",
            allow_human_approval=True,
        )

    def sync_decision_to_markdown(
        self,
        project_slug: str,
        *,
        decision_code: str,
        topic: str,
        proposal: str,
        rationale: str,
        affected_documents: list[str],
        impact: str,
        from_state: str,
        to_state: str,
        approval_evidence: str,
        approved_by: Optional[str] = None,
    ) -> dict[str, Any]:
        """Append a valid lifecycle event (and approved summary row) to 15-decision-log.md."""
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        project_root = Path(project["root_path"])
        doc_path = safe_resolve_within(project_root, "15-decision-log.md")
        content = doc_path.read_text(encoding="utf-8")
        lines = content.splitlines()
        today = datetime.now(timezone.utc).date().isoformat()

        def esc(val: str) -> str:
            return (val or "-").replace("|", "\\|").replace("\n", " ").strip() or "-"

        # Determine next DE-NNN event id
        existing_de = [int(m.group(1)) for m in re.finditer(r"`?DE-([0-9]+)`?", content)]
        next_de_num = max(existing_de) + 1 if existing_de else 1

        # Append to ## Decision Lifecycle table
        lifecycle_idx = next(
            (i for i, ln in enumerate(lines) if re.fullmatch(r"##\s+Decision Lifecycle\s*", ln.strip(), re.IGNORECASE)),
            None,
        )
        if lifecycle_idx is None:
            lines.extend([
                "",
                "## Decision Lifecycle",
                "",
                "| " + " | ".join(DECISION_EVENT_HEADERS) + " |",
                "| " + " | ".join(["---"] * len(DECISION_EVENT_HEADERS)) + " |",
            ])
            lifecycle_idx = len(lines) - 3

        end_idx = next(
            (i for i in range(lifecycle_idx + 1, len(lines)) if re.match(r"^#{1,2}\s", lines[i])),
            len(lines),
        )
        section_lines = lines[lifecycle_idx + 1 : end_idx]
        dec_code_pattern = re.compile(rf"\|\s*`?{re.escape(decision_code)}`?\s*\|")
        has_existing_events = any(
            ln.strip().startswith("|") and dec_code_pattern.search(ln)
            for ln in section_lines
        )

        last_table_row = max(
            (i for i in range(lifecycle_idx + 1, end_idx) if lines[i].strip().startswith("|")),
            default=end_idx - 1,
        )

        rows_to_insert: list[str] = []
        emitted_event_id = f"DE-{next_de_num:03d}"

        if from_state in ("", "-") and to_state == "PROPOSED" and has_existing_events:
            # Initial PROPOSED lifecycle event already exists for this decision_code
            return {
                "event_id": emitted_event_id,
                "decision_code": decision_code,
                "to_state": to_state,
                "lifecycle_state": inspect_lifecycle(project_root, project["tier"]).state,
            }

        if from_state not in ("", "-") and not has_existing_events:
            init_de = f"DE-{next_de_num:03d}"
            next_de_num += 1
            rows_to_insert.append(
                f"| `{init_de}` | `{decision_code}` | {today} | `-` | `PROPOSED` | "
                f"{esc(topic)} | {esc(proposal)} | {esc(', '.join(affected_documents))} | "
                f"{esc(impact or 'Perencanaan proyek')} | Usulan awal dicatat sebelum review |"
            )

        emitted_event_id = f"DE-{next_de_num:03d}"
        rows_to_insert.append(
            f"| `{emitted_event_id}` | `{decision_code}` | {today} | `{from_state or '-'}` | `{to_state}` | "
            f"{esc(topic)} | {esc(rationale or proposal)} | {esc(', '.join(affected_documents))} | "
            f"{esc(impact or 'Perencanaan proyek')} | {esc(approval_evidence)} |"
        )
        for offset, row_text in enumerate(rows_to_insert, start=1):
            lines.insert(last_table_row + offset, row_text)
        next_de = emitted_event_id

        # If APPROVED, also add/update summary table at top of 15-decision-log.md
        if to_state == "APPROVED":
            summary_header_idx = next(
                (i for i, ln in enumerate(lines) if ln.strip().startswith("| ID | Tanggal | Topik |")),
                None,
            )
            if summary_header_idx is not None:
                # Replace example placeholder row if still present, else append
                insert_at = summary_header_idx + 2
                replaced = False
                while insert_at < len(lines) and lines[insert_at].strip().startswith("|"):
                    if "[Contoh:" in lines[insert_at] or "[Pilihan]" in lines[insert_at]:
                        lines[insert_at] = (
                            f"| `{decision_code}` | {today} | {esc(topic)} | {esc(proposal)} | "
                            f"{esc(rationale)} | `{esc(', '.join(affected_documents) or '01-project-brief.md')}` | {esc(approved_by or 'Pengguna')} |"
                        )
                        replaced = True
                        break
                    if f"`{decision_code}`" in lines[insert_at]:
                        lines[insert_at] = (
                            f"| `{decision_code}` | {today} | {esc(topic)} | {esc(proposal)} | "
                            f"{esc(rationale)} | `{esc(', '.join(affected_documents) or '01-project-brief.md')}` | {esc(approved_by or 'Pengguna')} |"
                        )
                        replaced = True
                        break
                    insert_at += 1
                if not replaced:
                    lines.insert(
                        insert_at,
                        f"| `{decision_code}` | {today} | {esc(topic)} | {esc(proposal)} | "
                        f"{esc(rationale)} | `{esc(', '.join(affected_documents) or '01-project-brief.md')}` | {esc(approved_by or 'Pengguna')} |",
                    )

        updated = "\n".join(lines) + "\n"
        secret_hits = detect_high_confidence_secrets(updated)
        if secret_hits:
            raise DocumentPolicyError("Decision mengandung pola secret dan ditolak.")
        self._atomic_write_in_project(project_root, doc_path, updated)
        # Validate lifecycle immediately using Web Plan Core!
        lifecycle_report = inspect_lifecycle(project_root, project["tier"])
        new_sha = sha256_text(updated)
        self.sessions.record_document_snapshot(
            project["id"],
            "15-decision-log.md",
            new_sha,
            extract_document_status(updated),
            f"Event lifecycle {next_de} ({decision_code}: {to_state})",
            "system",
            updated,
        )
        return {
            "event_id": next_de,
            "decision_code": decision_code,
            "to_state": to_state,
            "lifecycle_state": lifecycle_report.state,
        }

    # ---------- Change Requests (16-change-log.md) ----------

    def _ensure_change_log_sections(self, text: str) -> str:
        out = text.rstrip()
        if "## Change Requests" not in out:
            out += (
                "\n\n## Change Requests\n\n"
                "| " + " | ".join(CHANGE_HEADERS) + " |\n"
                "|---|---|---|---|\n"
            )
        if "## Change Request Events" not in out:
            out += (
                "\n\n## Change Request Events\n\n"
                "| " + " | ".join(CHANGE_EVENT_HEADERS) + " |\n"
                "|---|---|---|---|---|---|---|\n"
            )
        return out + "\n"

    def list_change_requests(self, project_slug: str) -> dict[str, Any]:
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        project_root = Path(project["root_path"])
        report = inspect_lifecycle(project_root, project["tier"])

        # Parse table rows from 16-change-log.md for summaries & source files
        cr_meta: dict[str, dict[str, Any]] = {}
        cr_events: dict[str, list[dict[str, Any]]] = {}
        doc_path = safe_resolve_within(project_root, "16-change-log.md")
        if doc_path.is_file():
            section = ""
            for raw_line in doc_path.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = raw_line.strip()
                if stripped.startswith("## "):
                    section = stripped[3:].strip()
                    continue
                if not stripped.startswith("|") or "---" in stripped:
                    continue
                cells = [c.strip().strip("`") for c in stripped.strip("|").split("|")]
                if section == "Change Requests" and len(cells) >= 4 and cells[0].startswith("CR-"):
                    cr_meta[cells[0]] = {
                        "change_id": cells[0],
                        "created": cells[1],
                        "summary": cells[2],
                        "source_files": [s.strip().strip("`") for s in cells[3].split(",") if s.strip() and s.strip() != "-"],
                    }
                elif section == "Change Request Events" and len(cells) >= 7 and cells[0].startswith("CE-"):
                    cr_events.setdefault(cells[1], []).append(
                        {
                            "event_id": cells[0],
                            "change_id": cells[1],
                            "date": cells[2],
                            "from_state": cells[3],
                            "to_state": cells[4],
                            "reason": cells[5],
                            "decision_id": cells[6],
                        }
                    )

        items: list[dict[str, Any]] = []
        all_ids = sorted(set(cr_meta.keys()) | set(cr_events.keys()))
        for cid in all_ids:
            evs = cr_events.get(cid, [])
            current_state = evs[-1]["to_state"] if evs else "PROPOSED"
            allowed_next = sorted(CHANGE_TRANSITIONS.get(current_state, set()))
            meta = cr_meta.get(cid, {"change_id": cid, "created": "-", "summary": cid, "source_files": []})
            items.append(
                {
                    **meta,
                    "current_state": current_state,
                    "allowed_transitions": allowed_next,
                    "events": evs,
                }
            )
        return {
            "lifecycle_state": report.state,
            "changes": items,
            "findings": [f.__dict__ for f in report.findings],
        }

    def create_change_request(
        self,
        project_slug: str,
        *,
        summary: str,
        source_files: list[str],
        reason: str,
        decision_id: str = "-",
    ) -> dict[str, Any]:
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        project_root = Path(project["root_path"])
        doc_path = safe_resolve_within(project_root, "16-change-log.md")
        raw = doc_path.read_text(encoding="utf-8") if doc_path.is_file() else "# 16 — Change Log\n\n- **Status:** `SEDANG DIBAHAS`\n"
        text = self._ensure_change_log_sections(raw)

        existing_crs = [int(m.group(1)) for m in re.finditer(r"\bCR-(\d+)\b", text)]
        existing_ces = [int(m.group(1)) for m in re.finditer(r"\bCE-(\d+)\b", text)]
        next_cr = f"CR-{(max(existing_crs, default=0) + 1):03d}"
        next_ce = f"CE-{(max(existing_ces, default=0) + 1):03d}"
        today = datetime.now(timezone.utc).date().isoformat()
        esc = lambda s: (s or "-").replace("|", "/").replace("\n", " ").strip() or "-"
        sources_str = ", ".join(f"`{s}`" for s in source_files if s.strip()) or "`01-project-brief.md`"
        dec_cell = f"`{decision_id.strip()}`" if decision_id.strip().startswith("DEC-") else "-"

        lines = text.splitlines()
        cr_idx = next(i for i, ln in enumerate(lines) if ln.strip() == "## Change Requests")
        ce_idx = next(i for i, ln in enumerate(lines) if ln.strip() == "## Change Request Events")

        cr_last = max((i for i in range(cr_idx + 1, ce_idx) if lines[i].strip().startswith("|")), default=ce_idx - 1)
        lines.insert(cr_last + 1, f"| `{next_cr}` | {today} | {esc(summary)} | {sources_str} |")

        # Recompute ce_idx after insertion
        ce_idx = next(i for i, ln in enumerate(lines) if ln.strip() == "## Change Request Events")
        end_ce = next((i for i in range(ce_idx + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        ce_last = max((i for i in range(ce_idx + 1, end_ce) if lines[i].strip().startswith("|")), default=end_ce - 1)
        lines.insert(
            ce_last + 1,
            f"| `{next_ce}` | `{next_cr}` | {today} | `-` | `PROPOSED` | {esc(reason)} | {dec_cell} |",
        )

        updated = "\n".join(lines) + "\n"
        if detect_high_confidence_secrets(updated):
            raise DocumentPolicyError("Change request mengandung pola secret dan ditolak.")
        updated = self._sync_status_header(updated, "MENUNGGU PERSETUJUAN")
        self._atomic_write_in_project(project_root, doc_path, updated)
        self._sync_progress_tracker(project_root, 16, "MENUNGGU PERSETUJUAN", note=f"Usulan {next_cr}")
        report = inspect_lifecycle(project_root, project["tier"])
        return {
            "change_id": next_cr,
            "event_id": next_ce,
            "to_state": "PROPOSED",
            "lifecycle_state": report.state,
        }

    def transition_change_request(
        self,
        project_slug: str,
        change_id: str,
        *,
        to_state: str,
        reason: str,
        decision_id: str = "-",
    ) -> dict[str, Any]:
        listing = self.list_change_requests(project_slug)
        target = next((c for c in listing["changes"] if c["change_id"] == change_id), None)
        if not target:
            raise DocumentPolicyError(f"Change Request '{change_id}' tidak ditemukan di 16-change-log.md.")
        from_state = target["current_state"]
        allowed = CHANGE_TRANSITIONS.get(from_state, set())
        if to_state not in allowed:
            raise DocumentPolicyError(
                f"Transisi '{from_state}' -> '{to_state}' tidak diizinkan. Opsi valid: {sorted(allowed)}."
            )

        project = self.sessions.get_project_by_slug(project_slug)
        assert project is not None
        project_root = Path(project["root_path"])
        doc_path = safe_resolve_within(project_root, "16-change-log.md")
        text = self._ensure_change_log_sections(doc_path.read_text(encoding="utf-8"))
        existing_ces = [int(m.group(1)) for m in re.finditer(r"\bCE-(\d+)\b", text)]
        next_ce = f"CE-{(max(existing_ces, default=0) + 1):03d}"
        today = datetime.now(timezone.utc).date().isoformat()
        esc = lambda s: (s or "-").replace("|", "/").replace("\n", " ").strip() or "-"
        dec_cell = f"`{decision_id.strip()}`" if decision_id.strip().startswith("DEC-") else "-"

        lines = text.splitlines()
        ce_idx = next(i for i, ln in enumerate(lines) if ln.strip() == "## Change Request Events")
        end_ce = next((i for i in range(ce_idx + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        ce_last = max((i for i in range(ce_idx + 1, end_ce) if lines[i].strip().startswith("|")), default=end_ce - 1)
        lines.insert(
            ce_last + 1,
            f"| `{next_ce}` | `{change_id}` | {today} | `{from_state}` | `{to_state}` | {esc(reason)} | {dec_cell} |",
        )
        updated = "\n".join(lines) + "\n"
        if detect_high_confidence_secrets(updated):
            raise DocumentPolicyError("Event change request mengandung pola secret dan ditolak.")
        self._atomic_write_in_project(project_root, doc_path, updated)
        report = inspect_lifecycle(project_root, project["tier"])
        return {
            "change_id": change_id,
            "event_id": next_ce,
            "from_state": from_state,
            "to_state": to_state,
            "lifecycle_state": report.state,
        }

    # ---------- Tier Upgrade / Downgrade ----------

    def preview_tier_change(self, project_slug: str, new_tier: str) -> dict[str, Any]:
        if new_tier not in TIER_MATRIX:
            raise DocumentPolicyError(f"Tier '{new_tier}' tidak dikenal.")
        project = self.sessions.get_project_by_slug(project_slug)
        if not project:
            raise DocumentPolicyError(f"Proyek '{project_slug}' tidak ditemukan.")
        old_tier = project["tier"]
        old_req = TIER_MATRIX.get(old_tier, TIER_MATRIX["Standard"])
        new_req = TIER_MATRIX[new_tier]

        activated: list[str] = []
        deactivated: list[str] = []
        for num in sorted(DOCUMENT_FILES):
            fname = DOCUMENT_FILES[num]
            was_na = old_req.get(num) == "N/A"
            now_na = new_req.get(num) == "N/A"
            if was_na and not now_na:
                activated.append(fname)
            elif not was_na and now_na:
                deactivated.append(fname)
        return {
            "slug": project_slug,
            "old_tier": old_tier,
            "new_tier": new_tier,
            "activated_documents": activated,
            "deactivated_documents": deactivated,
            "approval_will_reset": True,
            "confirmation_phrase": f"CHANGE TIER {project_slug} {new_tier}",
        }

    def apply_tier_change(self, project_slug: str, new_tier: str) -> dict[str, Any]:
        import json as _json

        preview = self.preview_tier_change(project_slug, new_tier)
        project = self.sessions.get_project_by_slug(project_slug)
        assert project is not None
        project_root = Path(project["root_path"])

        # 1. Update .web-plan.json safely (resetting stale approval because scope changed)
        meta_path = safe_resolve_within(project_root, ".web-plan.json")
        if meta_path.is_file():
            meta = _json.loads(meta_path.read_text(encoding="utf-8"))
        else:
            meta = {"schema_version": 2, "framework_version": "1.0.0", "privacy": {"mode": project["privacy_mode"]}}
        meta["tier"] = new_tier
        meta.pop("approval", None)
        meta.pop("acknowledged_findings", None)
        self._atomic_write_in_project(project_root, meta_path, _json.dumps(meta, indent=2, ensure_ascii=False) + "\n")

        # 2. Update document status headers & PROGRESS.md conservatively (never overwriting user content!)
        new_matrix = TIER_MATRIX[new_tier]
        for num, fname in sorted(DOCUMENT_FILES.items()):
            doc_path = safe_resolve_within(project_root, fname)
            if not doc_path.is_file():
                continue
            content = doc_path.read_text(encoding="utf-8")
            cur_status = extract_document_status(content)
            req = new_matrix.get(num, "Optional")
            if req != "N/A" and cur_status == "DILEWATI (TIDAK RELEVAN)":
                updated_doc = self._sync_status_header(content, "BELUM DIISI")
                self._atomic_write_in_project(project_root, doc_path, updated_doc)
                self._sync_progress_tracker(project_root, num, "BELUM DIISI", note=f"Diaktifkan untuk Paket {new_tier}")
            elif req == "N/A" and cur_status == "BELUM DIISI":
                updated_doc = self._sync_status_header(content, "DILEWATI (TIDAK RELEVAN)")
                self._atomic_write_in_project(project_root, doc_path, updated_doc)
                self._sync_progress_tracker(project_root, num, "DILEWATI (TIDAK RELEVAN)", note=f"Di luar Paket {new_tier}")

        # 3. Update Tier line in progress/PROGRESS.md
        prog_path = safe_resolve_within(project_root, "progress/PROGRESS.md")
        if prog_path.is_file():
            prog_text = prog_path.read_text(encoding="utf-8")
            prog_text = re.sub(r"(\*\*Tier:\*\*\s*`)[^`]+(`)", rf"\g<1>{new_tier}\g<2>", prog_text, count=1)
            self._atomic_write_in_project(project_root, prog_path, prog_text)

        # 4. Update SQLite projects table
        updated_proj = self.sessions.upsert_project(
            slug=project["slug"],
            display_name=project["display_name"],
            tier=new_tier,
            privacy_mode=project["privacy_mode"],
            root_path=project["root_path"],
            idea_summary=project["idea_summary"],
            status=project["status"],
        )
        return {"project": updated_proj, **preview}
