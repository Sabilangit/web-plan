import { useCallback, useEffect, useRef, useState } from "react";
import { studioApi } from "../api/client";
import {
  AgentConnection,
  ConversationEvent,
  InterviewQuestion,
  ProjectSummary,
  SessionInfo,
} from "../types/studio";

export interface SessionProgress {
  topics: Array<{ id: string; order: number; stage: string; label: string }>;
  current_topic_index: number;
  total_topics: number;
  questions_asked: number;
  questions_answered: number;
  needs_summary_checkpoint: boolean;
  percent: number;
}

export function useSessionStream(sessionId: string | null) {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [project, setProject] = useState<ProjectSummary | null>(null);
  const [activeQuestion, setActiveQuestion] = useState<InterviewQuestion | null>(null);
  const [qaHistory, setQaHistory] = useState<InterviewQuestion[]>([]);
  const [events, setEvents] = useState<ConversationEvent[]>([]);
  const [connection, setConnection] = useState<AgentConnection | null>(null);
  const [progress, setProgress] = useState<SessionProgress | null>(null);
  const [streamState, setStreamState] = useState<"idle" | "connecting" | "connected" | "reconnecting">("idle");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const lastEventIdRef = useRef(0);

  const refresh = useCallback(async () => {
    if (!sessionId) return;
    try {
      setLoading(true);
      setError(null);
      const data = await studioApi.getSessionState(sessionId);
      setSession(data.session);
      setProject(data.project);
      setActiveQuestion(data.active_question);
      setQaHistory(data.qa_history);
      setEvents(data.events);
      setConnection(data.connection);
      setProgress(data.progress);
      if (data.events.length > 0) {
        lastEventIdRef.current = data.events[data.events.length - 1].id;
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat sesi wawancara.");
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  useEffect(() => {
    if (!sessionId) return;
    void refresh();

    if (typeof EventSource === "undefined") {
      return;
    }

    let closed = false;
    let source: EventSource | null = null;
    let retryTimer: number | null = null;

    const connect = () => {
      if (closed) return;
      setStreamState((prev) => (prev === "connected" ? "reconnecting" : "connecting"));
      const after = lastEventIdRef.current;
      source = new EventSource(`/api/sessions/${encodeURIComponent(sessionId)}/events?after_id=${after}`, {
        withCredentials: true,
      });

      source.onopen = () => {
        if (!closed) setStreamState("connected");
      };

      const handleEvent = (raw: MessageEvent) => {
        try {
          const ev = JSON.parse(raw.data) as ConversationEvent;
          lastEventIdRef.current = Math.max(lastEventIdRef.current, ev.id);
          setEvents((prev) => (prev.some((p) => p.id === ev.id) ? prev : [...prev, ev]));
          // Refresh snapshot state cleanly when core domain transitions occur
          if (
            ev.event_type === "question.asked" ||
            ev.event_type === "question.answered" ||
            ev.event_type === "question.timed_out" ||
            ev.event_type === "session.updated" ||
            ev.event_type === "session.stopped" ||
            ev.event_type === "agent.status"
          ) {
            void studioApi.getSessionState(sessionId).then((snap) => {
              if (closed) return;
              setSession(snap.session);
              setActiveQuestion(snap.active_question);
              setQaHistory(snap.qa_history);
              setConnection(snap.connection);
              setProgress(snap.progress);
            }).catch(() => {});
          }
        } catch {
          // ignore malformed keepalive
        }
      };

      const eventTypes = [
        "question.asked",
        "question.answered",
        "question.timed_out",
        "recommendation.shown",
        "session.updated",
        "session.stopped",
        "agent.status",
        "agent.stream",
        "document.updated",
        "user.note",
        "validation.completed",
        "decision.updated",
        "decision.reviewed",
      ];
      eventTypes.forEach((t) => source?.addEventListener(t, handleEvent));

      source.onerror = () => {
        if (closed) return;
        setStreamState("reconnecting");
        source?.close();
        retryTimer = window.setTimeout(connect, 2500);
      };
    };

    connect();

    return () => {
      closed = true;
      source?.close();
      if (retryTimer !== null) window.clearTimeout(retryTimer);
    };
  }, [sessionId, refresh]);

  return {
    session,
    project,
    activeQuestion,
    qaHistory,
    events,
    connection,
    progress,
    streamState,
    loading,
    error,
    refresh,
  };
}
