import React, { createContext, useContext, useEffect, useState } from "react";

export type StudioLang = "id" | "en";
export type StudioTheme = "light" | "dark";

const DICT: Record<StudioLang, Record<string, string>> = {
  id: {
    brandSubtitle: "Rencanakan dulu, coding nanti",
    navStart: "Mulai",
    navHome: "Beranda",
    navCreate: "Buat Proyek Baru",
    navRefs: "Referensi Desain",
    navGlobal: "Preferensi Global",
    navExamples: "Contoh Proyek",
    navFlow: "Alur Perencanaan",
    navAgent: "Hubungkan AI Agent",
    navInterview: "Ruang Wawancara",
    navOverview: "Ringkasan Proyek",
    navDocs: "Dokumen Rencana",
    navReview: "Tinjau & Setujui",
    navHandoff: "Paket Siap Coding",
    glossaryBtn: "Kamus Istilah",
    topbarHint: "Pilih proyek sebelumnya atau mulai rencana aplikasi baru",
    serverLocal: "Server Lokal",
    serverOk: "Terhubung (Localhost)",
    serverErr: "Server Terputus",
    themeLight: "Mode Terang",
    themeDark: "Mode Gelap",
    activeTier: "Paket aktif:",
    tierPrefix: "Paket",
  },
  en: {
    brandSubtitle: "Plan first, code second",
    navStart: "Start",
    navHome: "Home",
    navCreate: "New Project",
    navRefs: "Design References",
    navGlobal: "Global Preferences",
    navExamples: "Example Projects",
    navFlow: "Planning Flow",
    navAgent: "Connect AI Agent",
    navInterview: "Interview Room",
    navOverview: "Project Overview",
    navDocs: "Plan Documents",
    navReview: "Review & Approve",
    navHandoff: "Coding Handoff",
    glossaryBtn: "Glossary",
    topbarHint: "Select an existing project or start a new application plan",
    serverLocal: "Local Server",
    serverOk: "Connected (Localhost)",
    serverErr: "Server Disconnected",
    themeLight: "Light Mode",
    themeDark: "Dark Mode",
    activeTier: "Active tier:",
    tierPrefix: "Tier",
  },
};

interface StudioPrefsValue {
  lang: StudioLang;
  setLang: (lang: StudioLang) => void;
  theme: StudioTheme;
  toggleTheme: () => void;
  t: (key: string) => string;
}

const StudioPrefsContext = createContext<StudioPrefsValue>({
  lang: "id",
  setLang: () => {},
  theme: "light",
  toggleTheme: () => {},
  t: (key: string) => DICT.id[key] || key,
});

export function StudioPrefsProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLangState] = useState<StudioLang>(() => {
    try {
      const saved = window.localStorage.getItem("wps_lang");
      return saved === "en" ? "en" : "id";
    } catch {
      return "id";
    }
  });

  const [theme, setTheme] = useState<StudioTheme>(() => {
    try {
      const saved = window.localStorage.getItem("wps_theme");
      return saved === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });

  useEffect(() => {
    if (typeof document !== "undefined") {
      document.documentElement.dataset.theme = theme;
    }
    try {
      window.localStorage.setItem("wps_theme", theme);
    } catch {
      // ignore storage failure
    }
  }, [theme]);

  const setLang = (next: StudioLang) => {
    setLangState(next);
    try {
      window.localStorage.setItem("wps_lang", next);
    } catch {
      // ignore
    }
  };

  const toggleTheme = () => setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  const t = (key: string) => DICT[lang][key] || DICT.id[key] || key;

  return (
    <StudioPrefsContext.Provider value={{ lang, setLang, theme, toggleTheme, t }}>
      {children}
    </StudioPrefsContext.Provider>
  );
}

export function useStudioPrefs() {
  return useContext(StudioPrefsContext);
}
