import React, { useState } from "react";
import Header from "../components/Header.tsx";
import Sidebar from "../components/Sidebar.tsx";
import MainChat from "../components/MainChat.tsx";

const HEADER_HEIGHT = 56; // px
const SIDEBAR_MIN_WIDTH = 56; // px
const SIDEBAR_MAX_WIDTH = 256; // px

export interface ChatSession {
  id: string;
  agent: string;
  title: string;
}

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
    const newSession: ChatSession = {
      id: Date.now().toString(),
      agent,
      title: "Đoạn chat mới",
    };
    setSessions((prev) => [newSession, ...prev]);
    setSelectedSessionId(newSession.id);
  };

  // Ensure there's always at least one session on mount
  React.useEffect(() => {
    if (sessions.length === 0) {
      startNewSession("chatbot");
    }
  }, []);

  return (
    <div className="flex h-screen w-full bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 antialiased overflow-hidden">
      <Sidebar
        sidebarOpen={sidebarOpen}
        setSidebarOpen={setSidebarOpen}
        selectedAgent={selectedAgent}
        setSelectedAgent={handleSelectAgent}
        sessions={sessions}
        selectedSessionId={selectedSessionId}
        onSelectSession={setSelectedSessionId}
      />
      <main className="flex-1 flex flex-col bg-background-light dark:bg-background-dark relative overflow-hidden">
        <Header />
        {selectedSessionId && (
          <MainChat
            key={selectedSessionId} // Force remount if session changes for simple state reset, or manage inside MainChat
            agent={selectedAgent}
            sessionId={selectedSessionId}
          />
        )}
      </main>
    </div>
  );
};

export default App;