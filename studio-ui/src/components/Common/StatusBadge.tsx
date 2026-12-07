import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Circle,
  Clock,
  PauseCircle,
  Sparkles,
  XCircle,
} from "lucide-react";

type BadgeIconKind = "success" | "warning" | "danger" | "info" | "paused" | "neutral";

const STATUS_MAP: Record<string, { label: string; tone: string; icon: BadgeIconKind }> = {
  BELUM_DIISI: { label: "Belum Diisi", tone: "badge", icon: "neutral" },
  "BELUM DIISI": { label: "Belum Diisi", tone: "badge", icon: "neutral" },
  "SEDANG DIBAHAS": { label: "Sedang Dibahas", tone: "badge badge-info", icon: "info" },
  "MENUNGGU PERSETUJUAN": { label: "Menunggu Persetujuan Anda", tone: "badge badge-warning", icon: "warning" },
  DISETUJUI: { label: "Sudah Disetujui", tone: "badge badge-success", icon: "success" },
  "DILEWATI (TIDAK RELEVAN)": { label: "Tidak Perlu Diisi", tone: "badge", icon: "neutral" },
  READY: { label: "Siap Diserahkan", tone: "badge badge-success", icon: "success" },
  "NEEDS REVIEW": { label: "Perlu Tinjauan", tone: "badge badge-warning", icon: "warning" },
  BLOCKED: { label: "Belum Memenuhi Syarat", tone: "badge badge-danger", icon: "danger" },
  PROPOSED: { label: "Usulan AI", tone: "badge badge-info", icon: "info" },
  UNDER_REVIEW: { label: "Sedang Ditinjau", tone: "badge badge-warning", icon: "warning" },
  APPROVED: { label: "Disetujui", tone: "badge badge-success", icon: "success" },
  REJECTED: { label: "Ditolak", tone: "badge badge-danger", icon: "danger" },
  SUPERSEDED: { label: "Digantikan", tone: "badge", icon: "neutral" },
  available: { label: "Siap Dipakai", tone: "badge badge-success", icon: "success" },
  connected: { label: "Terhubung", tone: "badge badge-success", icon: "success" },
  running: { label: "Sedang Berjalan", tone: "badge badge-info", icon: "info" },
  installed_unauthenticated: { label: "Terpasang (Perlu Login)", tone: "badge badge-warning", icon: "warning" },
  not_installed: { label: "Belum Terpasang", tone: "badge", icon: "neutral" },
  experimental: { label: "Eksperimental", tone: "badge badge-warning", icon: "warning" },
  test_only: { label: "Mode Uji Coba", tone: "badge badge-info", icon: "info" },
  pending: { label: "Menunggu Koneksi", tone: "badge badge-warning", icon: "warning" },
  waiting_agent: { label: "Menunggu Agent Terhubung", tone: "badge badge-warning", icon: "warning" },
  active: { label: "Aktif", tone: "badge badge-success", icon: "success" },
  paused: { label: "Dijeda", tone: "badge badge-warning", icon: "paused" },
  stopped: { label: "Dihentikan", tone: "badge", icon: "neutral" },
  error: { label: "Terjadi Gangguan", tone: "badge badge-danger", icon: "danger" },
};

function renderBadgeIcon(kind: BadgeIconKind) {
  switch (kind) {
    case "success":
      return <CheckCircle2 size={13} aria-hidden="true" />;
    case "warning":
      return <Clock size={13} aria-hidden="true" />;
    case "danger":
      return <XCircle size={13} aria-hidden="true" />;
    case "info":
      return <Sparkles size={13} aria-hidden="true" />;
    case "paused":
      return <PauseCircle size={13} aria-hidden="true" />;
    default:
      return <Circle size={10} aria-hidden="true" />;
  }
}

export function StatusBadge({ status }: { status: string }) {
  const mapped = STATUS_MAP[status] || { label: status, tone: "badge", icon: "neutral" as BadgeIconKind };
  return (
    <span className={mapped.tone}>
      {renderBadgeIcon(mapped.icon)}
      <span>{mapped.label}</span>
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: string }) {
  if (severity === "BLOCKER") {
    return (
      <span className="badge badge-danger">
        <AlertTriangle size={13} aria-hidden="true" />
        <span>Wajib Diperbaiki</span>
      </span>
    );
  }
  if (severity === "REVIEW") {
    return (
      <span className="badge badge-warning">
        <Clock size={13} aria-hidden="true" />
        <span>Perlu Tinjauan</span>
      </span>
    );
  }
  return (
    <span className="badge badge-success">
      <CheckCircle2 size={13} aria-hidden="true" />
      <span>{severity === "ACKNOWLEDGED" ? "Sudah Diakui" : "Info"}</span>
    </span>
  );
}
