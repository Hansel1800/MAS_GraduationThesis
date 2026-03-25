import React, { useState, useCallback } from "react";
import { ChatSession } from "../types";
import Header from "../components/Header";
import Sidebar from "../components/Sidebar";
import MainChat from "../components/MainChat";

const App: React.FC = () => {
  // Initialize with a default session immediately (avoids blank screen)
  const defaultId = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID()
    : Date.now().toString();

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState("chatbot");
  const [sessions, setSessions] = useState<ChatSession[]>([
    { id: defaultId, agent: "chatbot", title: "Đoạn chat mới" }
  ]);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(defaultId);

  const startNewSession = useCallback((agent: string) => {
    const newId = typeof crypto !== 'undefined' && crypto.randomUUID
      ? crypto.randomUUID()
      : Date.now().toString();
    const newSession: ChatSession = {
      id: newId,
      agent,
      title: "Đoạn chat mới",
    };
    setSessions((prev) => [newSession, ...prev]);
    setSelectedSessionId(newId);
    return newId;
  }, []);

  // When clicking an agent, start a new session for that agent
  const handleSelectAgent = useCallback((agent: string) => {
    setSelectedAgent(agent);
    startNewSession(agent);
  }, [startNewSession]);

  const updateSessionTitle = useCallback((sessionId: string, newTitle: string) => {
    setSessions((prev) =>
      prev.map((s) => (s.id === sessionId ? { ...s, title: newTitle } : s))
    );
  }, []);

  const handleSelectSession = useCallback((id: string) => {
    setSessions((prev) => {
      const session = prev.find(s => s.id === id);
      if (session) {
        setSelectedAgent(session.agent);
        setSelectedSessionId(id);
      }
      return prev;
    });
  }, []);

  // Try to load sessions from localStorage on mount (non-blocking, enhances with history)
  React.useEffect(() => {
    const loadSessions = async () => {
      let allSessions: ChatSession[] = [];

      // 1. Try Loading from DB
      try {
        const { getConversationList } = await import("../apis/chatApi");
        const dbSessions = await getConversationList();
        if (dbSessions && dbSessions.length > 0) {
          allSessions = dbSessions.map((s: any) => ({
            id: s.id,
            agent: s.agent_code || "chatbot",
            title: s.title || "Đoạn chat"
          }));
        }
      } catch (e) {
        console.warn("Failed to load from DB:", e);
      }

      // 2. Load from localStorage as fallback
      if (allSessions.length === 0) {
        const saved = localStorage.getItem("bav_chat_sessions");
        if (saved) {
          try {
            const parsed = JSON.parse(saved);
            if (Array.isArray(parsed) && parsed.length > 0) {
              allSessions = parsed;
            }
          } catch (e) {
            console.warn("Failed to parse local sessions:", e);
          }
        }
      }

      // 3. If we found saved sessions, replace the default one
      if (allSessions.length > 0) {
        setSessions(allSessions);
        setSelectedSessionId(allSessions[0].id);
        setSelectedAgent(allSessions[0].agent || "chatbot");
      }
      // If no sessions found, keep the default one created at init
    };

    loadSessions();
  }, []);

  // Save to localStorage when sessions change
  React.useEffect(() => {
    if (sessions.length > 0) {
      localStorage.setItem("bav_chat_sessions", JSON.stringify(sessions));
    }
  }, [sessions]);

  return (
    <div className="flex h-screen w-full bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 antialiased overflow-hidden">
      <Sidebar
        sidebarOpen={sidebarOpen}
        setSidebarOpen={setSidebarOpen}
        selectedAgent={selectedAgent}
        setSelectedAgent={handleSelectAgent}
        sessions={sessions}
        selectedSessionId={selectedSessionId}
        onSelectSession={handleSelectSession}
      />
      <main className="flex-1 flex flex-col bg-background-light dark:bg-background-dark relative overflow-hidden">
        <Header />
        {selectedSessionId && (
          <MainChat
            key={selectedSessionId}
            agent={selectedAgent}
            sessionId={selectedSessionId}
            onUpdateTitle={(title) => updateSessionTitle(selectedSessionId, title)}
          />
        )}
      </main>
    </div>
  );
};

export default App;