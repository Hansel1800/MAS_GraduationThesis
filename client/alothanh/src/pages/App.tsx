import React, { useState } from "react";
import { ChatSession } from "../types";
import Header from "../components/Header";
import Sidebar from "../components/Sidebar";
import MainChat from "../components/MainChat";
import JobApplicationDashboard from "../components/JobApplicationDashboard";

const HEADER_HEIGHT = 56; // px
const SIDEBAR_MIN_WIDTH = 56; // px
const SIDEBAR_MAX_WIDTH = 256; // px


const App: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState("chatbot");
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(null);

  // When clicking an agent, start a new session for that agent
  const handleSelectAgent = (agent: string) => {
    setSelectedAgent(agent);
    startNewSession(agent);
  };

  const startNewSession = (agent: string) => {
    const newId = typeof crypto !== 'undefined' && crypto.randomUUID ? crypto.randomUUID() : Date.now().toString();
    const newSession: ChatSession = {
      id: newId,
      agent,
      title: "Đoạn chat mới",
    };
    setSessions((prev) => [newSession, ...prev]);
    setSelectedSessionId(newId);
  };

  const updateSessionTitle = (sessionId: string, newTitle: string) => {
    setSessions((prev) =>
      prev.map((s) => (s.id === sessionId ? { ...s, title: newTitle } : s))
    );
  };

  const handleSelectSession = (id: string) => {
    const session = sessions.find(s => s.id === id);
    if (session) {
      setSelectedAgent(session.agent);
      setSelectedSessionId(id);
    }
  };

  // Load sessions from localStorage and DB on mount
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
            agent: s.agent_code,
            title: s.title
          }));
        }
      } catch (e) {
        console.error("Failed to load from DB", e);
      }

      // 2. Load from localStorage as fallback/cache
      const saved = localStorage.getItem("bav_chat_sessions");
      if (saved) {
        try {
          const parsed = JSON.parse(saved);
          // Merge or prefer DB? Usually prefer DB. 
          // For now, if DB failed, use local.
          if (allSessions.length === 0) allSessions = parsed;
        } catch (e) {
          console.error("Failed to parse local sessions", e);
        }
      }

      if (allSessions.length > 0) {
        setSessions(allSessions);
        setSelectedSessionId(allSessions[0].id);
        setSelectedAgent(allSessions[0].agent);
      } else {
        startNewSession("chatbot");
      }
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