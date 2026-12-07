import React, { useEffect, useState } from "react";
import { KeyRound } from "lucide-react";
import { studioApi, setCsrfToken } from "./api/client";
import { PageId, ProjectSummary, SessionInfo } from "./types/studio";
import { AppShell } from "./components/Layout/AppShell";
import { ErrorBanner, LoadingState } from "./components/Common/StateViews";
import { GlossaryModal } from "./components/Common/GlossaryModal";
import { StudioPrefsProvider } from "./i18n/StudioContext";
import { DashboardPage } from "./pages/DashboardPage";
import { CreateProjectPage } from "./pages/CreateProjectPage";
import { AgentSetupPage } from "./pages/AgentSetupPage";
import { InterviewRoomPage } from "./pages/InterviewRoomPage";
import { ProjectOverviewPage } from "./pages/ProjectOverviewPage";
import { DocumentWorkspacePage } from "./pages/DocumentWorkspacePage";
import { ReviewApprovalPage } from "./pages/ReviewApprovalPage";
import { HandoffPage } from "./pages/HandoffPage";
import { ReferencesPage } from "./pages/ReferencesPage";
import { GlobalContextPage } from "./pages/GlobalContextPage";
import { ExamplesPage } from "./pages/ExamplesPage";

const GLOBAL_PAGES: PageId[] = ["dashboard", "create", "global-context", "references", "examples"];
const PROJECT_PAGES: PageId[] = ["agent-setup", "interview", "overview", "documents", "review", "handoff"];

interface ParsedHash {
  page: PageId;
  projectSlug: string | null;
  docPath: string | null;
}

function parseHashRoute(hashStr: string): ParsedHash | null {
  const cleaned = (hashStr || "").replace(/^#\/?/, "");
  if (!cleaned) return null;
  const [pathPart, queryPart] = cleaned.split("?");
  const segments = pathPart.split("/").filter(Boolean);
  const params = new URLSearchParams(queryPart || "");
  const docPath = params.get("doc");

  if (segments[0] === "projects" && segments[1]) {
    const pageCandidate = (segments[2] || "overview") as PageId;
    const page = PROJECT_PAGES.includes(pageCandidate) ? pageCandidate : "overview";
    return {
      page,
      projectSlug: decodeURIComponent(segments[1]),
      docPath,
    };
  }
  const single = segments[0] as PageId;
  if (GLOBAL_PAGES.includes(single)) {
    return { page: single, projectSlug: null, docPath: null };
  }
  return null;
}

function buildHashRoute(page: PageId, projectSlug: string | null, docPath: string | null): string {
  if (PROJECT_PAGES.includes(page) && projectSlug) {
    const query = page === "documents" && docPath ? `?doc=${encodeURIComponent(docPath)}` : "";
    return `#/projects/${encodeURIComponent(projectSlug)}/${page}${query}`;
  }
  return `#/${page}`;
}

export function App() {
  return (
    <StudioPrefsProvider>
      <AppInner />
    </StudioPrefsProvider>
  );
}

function AppInner() {
  const [authReady, setAuthReady] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [bootstrapInput, setBootstrapInput] = useState("");
  const [reconnecting, setReconnecting] = useState(false);
  const [serverHealthy, setServerHealthy] = useState(true);
  const [activePage, setActivePage] = useState<PageId>("dashboard");
  const [activeProject, setActiveProject] = useState<ProjectSummary | null>(null);
  const [activeSession, setActiveSession] = useState<SessionInfo | null>(null);
  const [selectedDocPath, setSelectedDocPath] = useState<string | null>(null);
  const [glossaryOpen, setGlossaryOpen] = useState(false);
  const [glossaryQuery, setGlossaryQuery] = useState("");

  const restoreFromHash = async () => {
    const parsed = parseHashRoute(window.location.hash);
    if (!parsed) return;
    if (parsed.projectSlug) {
      try {
        const res = await studioApi.listProjects();
        const found = res.projects.find((p) => p.slug === parsed.projectSlug);
        if (found) {
          setActiveProject(found);
          setActiveSession(found.latest_session || null);
          setSelectedDocPath(parsed.docPath);
          setActivePage(parsed.page);
          return;
        }
      } catch {
        // Fallback to dashboard if project cannot be restored
      }
    } else {
      setActivePage(parsed.page);
    }
  };

  useEffect(() => {
    const initAuth = async () => {
      try {
        const params = new URLSearchParams(window.location.search);
        const bootstrap = params.get("bootstrap");
        if (bootstrap) {
          await studioApi.bootstrapAuth(bootstrap);
          params.delete("bootstrap");
          const cleanSearch = params.toString();
          const newUrl =
            window.location.pathname +
            (cleanSearch ? `?${cleanSearch}` : "") +
            (window.location.hash || "");
          window.history.replaceState({}, "", newUrl);
          setAuthReady(true);
          await restoreFromHash();
          return;
        }
        const sess = await studioApi.checkSession();
        if (sess.authenticated) {
          setCsrfToken(sess.csrf_token);
          setAuthReady(true);
          await restoreFromHash();
          return;
        }
        setAuthError(
          "Sesi lokal belum terautentikasi. Buka tautan lengkap berisi parameter bootstrap dari terminal atau tempel token bootstrap di bawah."
        );
      } catch (err) {
        setServerHealthy(false);
        setAuthError(err instanceof Error ? err.message : "Gagal terhubung ke server lokal.");
      }
    };
    void initAuth();
  }, []);

  const syncHash = (page: PageId, proj: ProjectSummary | null, docPath: string | null) => {
    if (typeof window === "undefined") return;
    const nextHash = buildHashRoute(page, proj?.slug || null, docPath);
    if (window.location.hash !== nextHash) {
      window.history.replaceState(null, "", nextHash);
    }
  };

  const navigateTo = (page: PageId, docPath?: string | null) => {
    const nextDoc = docPath !== undefined ? docPath : page === "documents" ? selectedDocPath : null;
    if (docPath !== undefined) {
      setSelectedDocPath(docPath);
    }
    setActivePage(page);
    syncHash(page, activeProject, nextDoc);
  };

  const handleOpenDocument = (relativePath: string) => {
    setSelectedDocPath(relativePath);
    setActivePage("documents");
    syncHash("documents", activeProject, relativePath);
  };

  const handleManualBootstrap = async (e: React.FormEvent) => {
    e.preventDefault();
    const raw = bootstrapInput.trim();
    if (!raw) return;
    // Allow pasting full URL (`http://127.0.0.1:8765/?bootstrap=...`) or bare token
    let token = raw;
    try {
      if (raw.includes("bootstrap=")) {
        const parsedUrl = new URL(raw);
        token = parsedUrl.searchParams.get("bootstrap") || raw;
      }
    } catch {
      const m = /bootstrap=([^&\s]+)/.exec(raw);
      if (m) token = m[1];
    }
    try {
      setReconnecting(true);
      await studioApi.bootstrapAuth(token);
      setAuthError(null);
      setServerHealthy(true);
      setAuthReady(true);
      await restoreFromHash();
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Token bootstrap tidak valid.");
    } finally {
      setReconnecting(false);
    }
  };

  if (authError) {
    return (
      <div className="auth-screen stack-md">
        <ErrorBanner message={authError} />
        <form className="panel stack-md" onSubmit={handleManualBootstrap}>
          <div className="row-wrap">
            <KeyRound size={18} color="var(--accent-primary)" aria-hidden="true" />
            <h2 className="section-title">Sambungkan Ulang Sesi Lokal</h2>
          </div>
          <p className="text-secondary">
            Jika server Studio baru saja dimulai ulang, tempelkan URL lengkap atau kode{" "}
            <code className="mono-text">bootstrap</code> yang tercetak di jendela terminal Web Plan
            Studio.
          </p>
          <div className="field-group">
            <label htmlFor="bootstrap-token-input" className="field-label">
              URL atau Token Bootstrap
            </label>
            <input
              id="bootstrap-token-input"
              className="input mono-text"
              placeholder="Tempel http://127.0.0.1:8765/?bootstrap=... atau tokennya"
              value={bootstrapInput}
              onChange={(e) => setBootstrapInput(e.target.value)}
            />
          </div>
          <div>
            <button type="submit" className="btn btn-primary" disabled={reconnecting || !bootstrapInput.trim()}>
              {reconnecting ? "Menyambungkan..." : "Sambungkan Browser"}
            </button>
          </div>
        </form>
      </div>
    );
  }

  if (!authReady) {
    return (
      <div className="auth-screen">
        <LoadingState message="Menghubungkan browser dengan server aman Web Plan Studio..." />
      </div>
    );
  }

  const handleSelectProject = (proj: ProjectSummary) => {
    setActiveProject(proj);
    setActiveSession(proj.latest_session || null);
    setSelectedDocPath(null);
    const nextPage: PageId = proj.latest_session ? "interview" : "agent-setup";
    setActivePage(nextPage);
    syncHash(nextPage, proj, null);
  };

  const handleCreatedProject = (proj: ProjectSummary, session: SessionInfo) => {
    setActiveProject(proj);
    setActiveSession(session);
    setSelectedDocPath(null);
    setActivePage("agent-setup");
    syncHash("agent-setup", proj, null);
  };

  const openGlossary = (initialQuery = "") => {
    setGlossaryQuery(initialQuery);
    setGlossaryOpen(true);
  };

  return (
    <>
      <AppShell
        activePage={activePage}
        onNavigate={(page) => navigateTo(page)}
        activeProject={activeProject}
        serverHealthy={serverHealthy}
        connectionStatus={activeSession?.status || null}
        onOpenGlossary={openGlossary}
      >
        {activePage === "dashboard" && (
          <DashboardPage
            onCreateNew={() => navigateTo("create")}
            onSelectProject={handleSelectProject}
            onOpenExamples={() => navigateTo("examples")}
          />
        )}

        {activePage === "create" && (
          <CreateProjectPage
            onCreated={handleCreatedProject}
            onCancel={() => navigateTo("dashboard")}
          />
        )}

        {activePage === "references" && (
          <ReferencesPage project={activeProject} session={activeSession} />
        )}

        {activePage === "global-context" && <GlobalContextPage />}

        {activePage === "examples" && <ExamplesPage />}

        {activePage === "agent-setup" && activeProject && (
          <AgentSetupPage
            project={activeProject}
            session={activeSession}
            onSessionUpdated={setActiveSession}
            onOpenInterview={() => navigateTo("interview")}
          />
        )}

        {activePage === "interview" && activeProject && (
          <InterviewRoomPage
            project={activeProject}
            session={activeSession}
            onGoToAgentSetup={() => navigateTo("agent-setup")}
            onGoToDocuments={() => navigateTo("documents")}
            onOpenDocument={handleOpenDocument}
          />
        )}

        {activePage === "overview" && activeProject && (
          <ProjectOverviewPage
            project={activeProject}
            onNavigate={(p) => navigateTo(p)}
            onOpenDocument={handleOpenDocument}
            onProjectUpdated={setActiveProject}
          />
        )}

        {activePage === "documents" && activeProject && (
          <DocumentWorkspacePage
            project={activeProject}
            session={activeSession}
            initialDocumentPath={selectedDocPath}
          />
        )}

        {activePage === "review" && activeProject && (
          <ReviewApprovalPage
            project={activeProject}
            onOpenDocument={handleOpenDocument}
            onOpenGlossary={openGlossary}
          />
        )}

        {activePage === "handoff" && activeProject && (
          <HandoffPage
            project={activeProject}
            onOpenDocument={handleOpenDocument}
            onGoToReview={() => navigateTo("review")}
            onOpenGlossary={openGlossary}
          />
        )}
      </AppShell>

      <GlossaryModal
        open={glossaryOpen}
        initialQuery={glossaryQuery}
        onClose={() => setGlossaryOpen(false)}
      />
    </>
  );
}

export default App;
