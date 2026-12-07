import React from "react";
import {
  Bot,
  CheckSquare,
  FileText,
  Home,
  Image,
  LayoutDashboard,
  MessageSquare,
  PackageCheck,
  PlusCircle,
  SlidersHorizontal,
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

  const projectItems: Array<{ id: PageId; step: string; label: string; icon: React.ReactNode }> = [
    { id: "agent-setup", step: "01", label: "Hubungkan AI Agent", icon: <Bot size={16} aria-hidden="true" /> },
    { id: "interview", step: "02", label: "Ruang Wawancara", icon: <MessageSquare size={16} aria-hidden="true" /> },
    { id: "overview", step: "03", label: "Ringkasan Proyek", icon: <LayoutDashboard size={16} aria-hidden="true" /> },
    { id: "documents", step: "04", label: "Dokumen Rencana", icon: <FileText size={16} aria-hidden="true" /> },
    { id: "review", step: "05", label: "Tinjau & Setujui", icon: <CheckSquare size={16} aria-hidden="true" /> },
    { id: "handoff", step: "06", label: "Paket Siap Coding", icon: <PackageCheck size={16} aria-hidden="true" /> },
  ];

  return (
    <div className="studio-shell">
      <a href="#main-content" className="skip-link">
        Langsung ke konten utama
      </a>

      <aside className="studio-sidebar" aria-label="Menu utama Web Plan Studio">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">W</div>
          <div>
            <div className="brand-title">Web Plan Studio</div>
            <div className="brand-subtitle">Rencanakan dulu, coding nanti</div>
          </div>
        </div>

        <div className="nav-section">
          <div className="nav-section-label">Mulai</div>
          <nav className="nav-list" aria-label="Navigasi utama">
            <button
              type="button"
              className={`nav-item ${activePage === "dashboard" ? "active" : ""}`}
              aria-current={activePage === "dashboard" ? "page" : undefined}
              onClick={() => onNavigate("dashboard")}
            >
              <Home size={16} aria-hidden="true" />
              <span>Beranda</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "create" ? "active" : ""}`}
              aria-current={activePage === "create" ? "page" : undefined}
              onClick={() => onNavigate("create")}
            >
              <PlusCircle size={16} aria-hidden="true" />
              <span>Buat Proyek Baru</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "references" ? "active" : ""}`}
              aria-current={activePage === "references" ? "page" : undefined}
              onClick={() => onNavigate("references")}
            >
              <Image size={16} aria-hidden="true" />
              <span>Referensi Desain</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "global-context" ? "active" : ""}`}
              aria-current={activePage === "global-context" ? "page" : undefined}
              onClick={() => onNavigate("global-context")}
            >
              <SlidersHorizontal size={16} aria-hidden="true" />
              <span>Preferensi Global</span>
            </button>
          </nav>
        </div>

        <div className="nav-section">
          <div className="nav-section-label">
            {activeProject ? `Alur: ${activeProject.display_name}` : "Alur Perencanaan"}
          </div>
          <nav className="nav-list" aria-label="Navigasi proyek">
            {projectItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`nav-item ${activePage === item.id ? "active" : ""}`}
                aria-current={activePage === item.id ? "page" : undefined}
                disabled={needsProject}
                onClick={() => onNavigate(item.id)}
              >
                {item.icon}
                <span>{item.label}</span>
                <span className="nav-step-num" aria-hidden="true">{item.step}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="sidebar-footer">
          <div className="server-card">
            <div className="server-card-head">
              <span>Server Lokal</span>
              <span
                className={`status-dot ${serverHealthy ? "status-dot-ok" : "status-dot-err"}`}
                aria-hidden="true"
              />
            </div>
            <div className="row-wrap">
              <span className={serverHealthy ? "badge badge-success" : "badge badge-danger"}>
                {serverHealthy ? "Terhubung (Localhost)" : "Server Terputus"}
              </span>
            </div>
            {activeProject && (
              <div className="text-xs">
                Paket aktif: <strong>{activeProject.tier}</strong>
              </div>
            )}
          </div>
        </div>
      </aside>

      <div className="studio-main-wrap">
        <header className="studio-topbar">
          <div className="topbar-project-meta">
            {activeProject ? (
              <>
                <span className="topbar-project-name">{activeProject.display_name}</span>
                <span className="badge badge-accent">Paket {activeProject.tier}</span>
              </>
            ) : (
              <span className="topbar-hint">
                Pilih proyek sebelumnya atau mulai rencana aplikasi baru
              </span>
            )}
          </div>
          <div className="row-wrap">
            {connectionStatus && <StatusBadge status={connectionStatus} />}
          </div>
        </header>

        <main id="main-content" className="studio-content" tabIndex={-1}>
          {children}
        </main>
      </div>
    </div>
  );
}
