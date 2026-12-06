import React from "react";

const STATUS_MAP: Record<string, { label: string; tone: string }> = {
  BELUM_DIISI: { label: "Belum Diisi", tone: "badge" },
  "BELUM DIISI": { label: "Belum Diisi", tone: "badge" },
  "SEDANG DIBAHAS": { label: "Sedang Dibahas", tone: "badge badge-info" },
  "MENUNGGU PERSETUJUAN": { label: "Menunggu Persetujuan Anda", tone: "badge badge-warning" },
  DISETUJUI: { label: "Sudah Disetujui", tone: "badge badge-success" },
  "DILEWATI (TIDAK RELEVAN)": { label: "Tidak Perlu Diisi", tone: "badge" },
  READY: { label: "Siap Diserahkan", tone: "badge badge-success" },
  "NEEDS REVIEW": { label: "Perlu Tinjauan", tone: "badge badge-warning" },
  BLOCKED: { label: "Belum Memenuhi Syarat", tone: "badge badge-danger" },
  PROPOSED: { label: "Usulan AI", tone: "badge badge-info" },
  UNDER_REVIEW: { label: "Sedang Ditinjau", tone: "badge badge-warning" },
  APPROVED: { label: "Disetujui", tone: "badge badge-success" },
  REJECTED: { label: "Ditolak", tone: "badge badge-danger" },
  SUPERSEDED: { label: "Digantikan", tone: "badge" },
  available: { label: "Siap Dipakai", tone: "badge badge-success" },
  connected: { label: "Terhubung", tone: "badge badge-success" },
  running: { label: "Sedang Berjalan", tone: "badge badge-info" },
  installed_unauthenticated: { label: "Terpasang (Perlu Login)", tone: "badge badge-warning" },
  not_installed: { label: "Belum Terpasang", tone: "badge" },
  experimental: { label: "Eksperimental", tone: "badge badge-warning" },
  test_only: { label: "Mode Uji Coba", tone: "badge badge-info" },
  pending: { label: "Menunggu Koneksi", tone: "badge badge-warning" },
  waiting_agent: { label: "Menunggu Agent Terhubung", tone: "badge badge-warning" },
  active: { label: "Aktif", tone: "badge badge-success" },
  paused: { label: "Dijeda", tone: "badge badge-warning" },
  stopped: { label: "Dihentikan", tone: "badge" },
  error: { label: "Terjadi Gangguan", tone: "badge badge-danger" },
};

export function StatusBadge({ status }: { status: string }) {
  const mapped = STATUS_MAP[status] || { label: status, tone: "badge" };
  return <span className={mapped.tone}>{mapped.label}</span>;
}
