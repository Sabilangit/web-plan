import React, { useState } from "react";
import {
  BookOpen,
  Bot,
  CheckSquare,
  ChevronDown,
  FileText,
  Globe,
  HelpCircle,
  Home,
  Image,
  LayoutDashboard,
  Maximize2,
  MessageSquare,
  Minimize2,
  Moon,
  PackageCheck,
  PlusCircle,
  SlidersHorizontal,
  Sun,
} from "lucide-react";
import { PageId, ProjectSummary } from "../../types/studio";
import { StatusBadge } from "../Common/StatusBadge";
import { useStudioPrefs } from "../../i18n/StudioContext";

interface AppShellProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  activeProject: ProjectSummary | null;
  serverHealthy: boolean;
  connectionStatus?: string | null;
  onOpenGlossary?: (initialQuery?: string) => void;
  children: React.ReactNode;
}

export function AppShell({
  activePage,
  onNavigate,
  activeProject,
  serverHealthy,
  connectionStatus,
  onOpenGlossary,
  children,
}: AppShellProps) {
  const { lang, setLang, theme, toggleTheme, t } = useStudioPrefs();
  const [focusMode, setFocusMode] = useState(false);

  const projectItems: Array<{ id: PageId; step: string; label: string; icon: React.ReactNode }> = [
    { id: "agent-setup", step: "01", label: t("navAgent"), icon: <Bot size={16} aria-hidden="true" /> },
    { id: "interview", step: "02", label: t("navInterview"), icon: <MessageSquare size={16} aria-hidden="true" /> },
    { id: "overview", step: "03", label: t("navOverview"), icon: <LayoutDashboard size={16} aria-hidden="true" /> },
    { id: "documents", step: "04", label: t("navDocs"), icon: <FileText size={16} aria-hidden="true" /> },
    { id: "review", step: "05", label: t("navReview"), icon: <CheckSquare size={16} aria-hidden="true" /> },
    { id: "handoff", step: "06", label: t("navHandoff"), icon: <PackageCheck size={16} aria-hidden="true" /> },
  ];

  const isSecondaryActive =
    activePage === "references" || activePage === "global-context" || activePage === "examples";

  return (
    <div className={`studio-shell ${focusMode ? "studio-shell--focus" : ""}`}>
      <a href="#main-content" className="skip-link">
        Langsung ke konten utama
      </a>

      <aside className="studio-sidebar" aria-label="Menu utama Web Plan Studio">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <svg
              width="20"
              height="20"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M6 3h9l5 5v13H6z" />
              <path d="M15 3v5h5" />
              <path d="M10 13h6" />
              <path d="M10 17h4" />
            </svg>
          </div>
          <div>
            <div className="brand-title">Web Plan Studio</div>
            <div className="brand-subtitle">{t("brandSubtitle")}</div>
          </div>
        </div>

        <div className="nav-section">
          <div className="nav-section-label">{t("navStart")}</div>
          <nav className="nav-list" aria-label="Navigasi utama">
            <button
              type="button"
              className={`nav-item ${activePage === "dashboard" ? "active" : ""}`}
              aria-current={activePage === "dashboard" ? "page" : undefined}
              onClick={() => onNavigate("dashboard")}
            >
              <Home size={16} aria-hidden="true" />
              <span>{t("navHome")}</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "create" ? "active" : ""}`}
              aria-current={activePage === "create" ? "page" : undefined}
              onClick={() => onNavigate("create")}
            >
              <PlusCircle size={16} aria-hidden="true" />
              <span>{t("navCreate")}</span>
            </button>
          </nav>
        </div>

        {activeProject ? (
          <div className="nav-section">
            <div className="nav-section-label">Alur: {activeProject.display_name}</div>
            <nav className="nav-list" aria-label="Navigasi proyek">
              {projectItems.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`nav-item ${activePage === item.id ? "active" : ""}`}
                  aria-current={activePage === item.id ? "page" : undefined}
                  onClick={() => onNavigate(item.id)}
                >
                  {item.icon}
                  <span>{item.label}</span>
                  <span className="nav-step-num" aria-hidden="true">{item.step}</span>
                </button>
              ))}
            </nav>
          </div>
        ) : (
          <div className="panel-muted text-xs" style={{ padding: "10px 12px" }}>
            Pilih atau buat proyek dulu untuk membuka tahapan perencanaan (01–06).
          </div>
        )}

        <details className="nav-collapse" open={isSecondaryActive}>
          <summary>
            <span>Alat Bantu &amp; Sumber</span>
            <ChevronDown size={13} aria-hidden="true" />
          </summary>
          <nav className="nav-list" aria-label="Alat bantu dan referensi">
            <button
              type="button"
              className={`nav-item ${activePage === "examples" ? "active" : ""}`}
              aria-current={activePage === "examples" ? "page" : undefined}
              onClick={() => onNavigate("examples")}
            >
              <BookOpen size={16} aria-hidden="true" />
              <span>{t("navExamples")}</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "references" ? "active" : ""}`}
              aria-current={activePage === "references" ? "page" : undefined}
              onClick={() => onNavigate("references")}
            >
              <Image size={16} aria-hidden="true" />
              <span>{t("navRefs")}</span>
            </button>
            <button
              type="button"
              className={`nav-item ${activePage === "global-context" ? "active" : ""}`}
              aria-current={activePage === "global-context" ? "page" : undefined}
              onClick={() => onNavigate("global-context")}
            >
              <SlidersHorizontal size={16} aria-hidden="true" />
              <span>{t("navGlobal")}</span>
            </button>
          </nav>
        </details>

        <div className="sidebar-footer">
          <div className="server-status-line" title={serverHealthy ? t("serverOk") : t("serverErr")}>
            <span className="row-wrap" style={{ gap: 7 }}>
              <span
                className={`status-dot ${serverHealthy ? "status-dot-ok" : "status-dot-err"}`}
                aria-hidden="true"
              />
              <span>{serverHealthy ? t("serverOk") : t("serverErr")}</span>
            </span>
            {activeProject && <strong className="mono-text">{activeProject.tier}</strong>}
          </div>
        </div>
      </aside>

      <div className="studio-main-wrap">
        <header className="studio-topbar">
          <div className="topbar-project-meta">
            {focusMode && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setFocusMode(false)}
              >
                <Minimize2 size={14} aria-hidden="true" />
                Tampilkan Menu
              </button>
            )}
            {activeProject ? (
              <>
                <span className="topbar-project-name">{activeProject.display_name}</span>
                <span className="badge badge-accent">
                  {t("tierPrefix")} {activeProject.tier}
                </span>
              </>
            ) : (
              <span className="topbar-hint">{t("topbarHint")}</span>
            )}
          </div>
          <div className="row-wrap">
            <button
              type="button"
              className={`btn btn-sm ${focusMode ? "btn-soft" : "btn-ghost"}`}
              aria-pressed={focusMode}
              title={focusMode ? "Keluar dari Mode Fokus" : "Sembunyikan menu kiri agar fokus ke 1 hal"}
              onClick={() => setFocusMode((v) => !v)}
            >
              {focusMode ? (
                <Minimize2 size={14} aria-hidden="true" />
              ) : (
                <Maximize2 size={14} aria-hidden="true" />
              )}
              {focusMode ? "Keluar Fokus" : "Mode Fokus"}
            </button>
            {onOpenGlossary && (
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => onOpenGlossary("")}
              >
                <HelpCircle size={15} aria-hidden="true" />
                {t("glossaryBtn")}
              </button>
            )}
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              aria-label="Ubah bahasa tampilan"
              onClick={() => setLang(lang === "id" ? "en" : "id")}
            >
              <Globe size={14} aria-hidden="true" />
              {lang.toUpperCase()}
            </button>
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              aria-label={theme === "dark" ? t("themeLight") : t("themeDark")}
              title={theme === "dark" ? t("themeLight") : t("themeDark")}
              onClick={toggleTheme}
            >
              {theme === "dark" ? (
                <Sun size={15} aria-hidden="true" />
              ) : (
                <Moon size={15} aria-hidden="true" />
              )}
            </button>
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
