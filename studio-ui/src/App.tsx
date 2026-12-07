import React, { useEffect, useState } from "react";
import { studioApi, setCsrfToken } from "./api/client";
import { PageId, ProjectSummary, SessionInfo } from "./types/studio";
import { AppShell } from "./components/Layout/AppShell";
import { ErrorBanner, LoadingState } from "./components/Common/StateViews";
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

export function App() {
  const [authReady, setAuthReady] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [serverHealthy, setServerHealthy] = useState(true);
  const [activePage, setActivePage] = useState<PageId>("dashboard");
  const [activeProject, setActiveProject] = useState<ProjectSummary | null>(null);
  const [activeSession, setActiveSession] = useState<SessionInfo | null>(null);

  useEffect(() => {
    const initAuth = async () => {
      try {
        const params = new URLSearchParams(window.location.search);
        const bootstrap = params.get("bootstrap");
        if (bootstrap) {
          await studioApi.bootstrapAuth(bootstrap);
          params.delete("bootstrap");
          const cleanSearch = params.toString();
          const newUrl = window.location.pathname + (cleanSearch ? `?${cleanSearch}` : "");
          window.history.replaceState({}, "", newUrl);
          setAuthReady(true);
          return;
        }
        const sess = await studioApi.checkSession();
        if (sess.authenticated) {
          setCsrfToken(sess.csrf_token);
          setAuthReady(true);
          return;
        }
        setAuthError(
          "Sesi lokal belum terautentikasi. Buka tautan lengkap berisi parameter bootstrap yang dicetak oleh perintah `python -m web_plan_studio start` di terminal."
        );
      } catch (err) {
        setServerHealthy(false);
        setAuthError(err instanceof Error ? err.message : "Gagal terhubung ke server lokal.");
      }
    };
    void initAuth();
  }, []);

  if (authError) {
    return (
      <div className="auth-screen">
        <ErrorBanner message={authError} />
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
    setActivePage(proj.latest_session ? "interview" : "agent-setup");
  };

  const handleCreatedProject = (proj: ProjectSummary, session: SessionInfo) => {
    setActiveProject(proj);
    setActiveSession(session);
    setActivePage("agent-setup");
  };

  return (
    <AppShell
      activePage={activePage}
      onNavigate={setActivePage}
      activeProject={activeProject}
      serverHealthy={serverHealthy}
      connectionStatus={activeSession?.status || null}
    >
      {activePage === "dashboard" && (
        <DashboardPage
          onCreateNew={() => setActivePage("create")}
          onSelectProject={handleSelectProject}
        />
      )}

      {activePage === "create" && (
        <CreateProjectPage
          onCreated={handleCreatedProject}
          onCancel={() => setActivePage("dashboard")}
        />
      )}

      {activePage === "references" && (
        <ReferencesPage project={activeProject} session={activeSession} />
      )}

      {activePage === "global-context" && <GlobalContextPage />}

      {activePage === "agent-setup" && activeProject && (
        <AgentSetupPage
          project={activeProject}
          session={activeSession}
          onSessionUpdated={setActiveSession}
          onOpenInterview={() => setActivePage("interview")}
        />
      )}

      {activePage === "interview" && activeProject && (
        <InterviewRoomPage
          project={activeProject}
          session={activeSession}
          onGoToAgentSetup={() => setActivePage("agent-setup")}
          onGoToDocuments={() => setActivePage("documents")}
        />
      )}

      {activePage === "overview" && activeProject && (
        <ProjectOverviewPage project={activeProject} onNavigate={setActivePage} />
      )}

      {activePage === "documents" && activeProject && (
        <DocumentWorkspacePage project={activeProject} session={activeSession} />
      )}

      {activePage === "review" && activeProject && (
        <ReviewApprovalPage project={activeProject} />
      )}

      {activePage === "handoff" && activeProject && (
        <HandoffPage project={activeProject} />
      )}
    </AppShell>
  );
}

export default App;
