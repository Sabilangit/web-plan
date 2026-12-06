import React from "react";
import {
  Bot,
  CheckSquare,
  FileText,
  Home,
  LayoutDashboard,
  MessageSquare,
  PackageCheck,
  PlusCircle,
} from "lucide-react";
import { PageId, ProjectSummary } from "../../types/studio";
import { StatusBadge } from "../Common/StatusBadge";

interface AppShellProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  activeProject: ProjectSummary | null;
  serverHealthy: boolean;
  connectionStatus?: string | null;
  children: React.ReactNode;
}

export function AppShell({
  activePage,
  onNavigate,
  activeProject,
  serverHealthy,
  connectionStatus,
  children,
}: AppShellProps) {
  const needsProject = !activeProject;

  const projectItems: Array<{ id: PageId; label: string; icon: React.ReactNode }> = [
    { id: "agent-setup", label: "Hubungkan AI Agent", icon: <Bot size={17} /> },
    { id: "interview", label: "Ruang Wawancara", icon: <MessageSquare size={17} /> },
    { id: "overview", label: "Ringkasan Proyek", icon: <LayoutDashboard size={17} /> },
    { id: "documents", label: "Dokumen Rencana", icon: <FileText size={17} /> },
    { id: "review", label: "Tinjau & Setujui", icon: <CheckSquare size={17} /> },
    { id: "handoff", label: "Paket Siap Coding", icon: <PackageCheck size={17} /> },
  ];

  return (
    <div className="studio-shell">
      <aside className="studio-sidebar">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">W</div>
          <div>
            <div className="brand-title">Web Plan Studio</div>
            <div className="brand-subtitle">Rencanakan dulu, coding nanti</div>
          </div>
        </div>

        <div>
          <div className="nav-section-label">Mulai</div>
          <nav className="nav-list" aria-label="Navigasi utama">
            <button
              type="button"
              className={`nav-item ${activePage === "dashboard" ? "active" : ""}`}
              onClick={() => onNavigate("dashboard")}
            >
              <Home size={17} />
              <span>Beranda</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "create" ? "active" : ""}`}
              onClick={() => onNavigate("create")}
            >
              <PlusCircle size={17} />
              <span>Buat Proyek Baru</span>
            </button>
          </nav>
        </div>

        <div>
          <div className="nav-section-label">
            {activeProject ? `Proyek: ${activeProject.display_name}` : "Alur Proyek"}
          </div>
          <nav className="nav-list" aria-label="Navigasi proyek">
            {projectItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${activePage === item.id ? "active" : ""}`}
                disabled={needsProject}
                onClick={() => onNavigate(item.id)}
              >
                {item.icon}
                <span>{item.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div style={{ marginTop: "auto" }} className="panel-muted stack-sm">
          <div style={{ fontSize: 12, fontWeight: 600 }}>Status Server Lokal</div>
          <div className="row-wrap">
            <span className={serverHealthy ? "badge badge-success" : "badge badge-danger"}>
              {serverHealthy ? "Terhubung (Localhost)" : "Server Terputus"}
            </span>
          </div>
          {activeProject && (
            <div style={{ fontSize: 12, color: "var(--ink-secondary)" }}>
              Skala: <strong>{activeProject.tier}</strong>
            </div>
          )}
        </div>
      </aside>

      <div className="studio-main-wrap">
        <header className="studio-topbar">
          <div className="row-wrap">
            {activeProject ? (
              <>
                <strong>{activeProject.display_name}</strong>
                <span className="badge">Paket {activeProject.tier}</span>
              </>
            ) : (
              <span style={{ color: "var(--ink-secondary)" }}>
                Pilih proyek yang ada atau buat rencana aplikasi baru
              </span>
            )}
          </div>
          <div className="row-wrap">
            {connectionStatus && <StatusBadge status={connectionStatus} />}
          </div>
        </header>

        <main className="studio-content">{children}</main>
      </div>
    </div>
  );
}
