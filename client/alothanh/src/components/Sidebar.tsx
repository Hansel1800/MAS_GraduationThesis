import React, { useState, useRef, useEffect } from "react";
import Thaydoisangtoi from "./thaydoisangtoi";
import { ChatSession } from "../types";
import logohvnh from "../assets/logohvnh.png";

interface SidebarProps {
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  selectedAgent: string;
  setSelectedAgent: (key: string) => void;
  sessions: ChatSession[];
  selectedSessionId: string | null;
  onSelectSession: (id: string) => void;
  onOpenHistory: (agentKey: string) => void;
}

const AGENTS = [
  { key: "chatbot", label: "Hỏi đáp chung", icon: "chat_bubble" },
  { key: "quydinh", label: "Quy định & Quy chế", icon: "gavel" },
  { key: "hocbong", label: "Học bổng sinh viên", icon: "school" },
  { key: "nghiencuu", label: "Nghiên cứu khoa học", icon: "magnification_small" },
  { key: "tuyendung", label: "Tuyển dụng & Việc làm", icon: "person_search" },
  { key: "sukien", label: "Sự kiện & Hội thảo", icon: "event_upcoming" },
  { key: "it_study", label: "Hỗ trợ học tập", icon: "terminal" },
  { key: "plagiarism", label: "Kiểm tra đạo văn", icon: "balance" },
];

// Three-dot dropdown menu component
const AgentMenu: React.FC<{
  agentKey: string;
  onNewChat: () => void;
  onHistory: () => void;
}> = ({ agentKey, onNewChat, onHistory }) => {
  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    if (open) document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [open]);

  return (
    <div ref={menuRef} className="relative">
      <button
        onClick={(e) => {
          e.stopPropagation();
          setOpen(!open);
        }}
        className="p-1 rounded-lg hover:bg-slate-200/80 dark:hover:bg-slate-700 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-all opacity-0 group-hover:opacity-100 focus:opacity-100"
        title="Tùy chọn"
      >
        <span className="material-symbols-outlined text-[18px]">more_vert</span>
      </button>

      {open && (
        <div className="absolute right-0 top-8 z-50 w-48 bg-white dark:bg-slate-800 rounded-xl shadow-xl border border-slate-200 dark:border-slate-700 py-1.5 animate-scale-in">
          <button
            onClick={(e) => {
              e.stopPropagation();
              setOpen(false);
              onHistory();
            }}
            className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700/60 transition-colors"
          >
            <span className="material-symbols-outlined text-[16px] text-slate-400">
              history
            </span>
            Lịch sử chat
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              setOpen(false);
              onNewChat();
            }}
            className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-700/60 transition-colors"
          >
            <span className="material-symbols-outlined text-[16px] text-slate-400">
              add_circle
            </span>
            Đoạn chat mới
          </button>
        </div>
      )}
    </div>
  );
};

const Sidebar: React.FC<SidebarProps> = ({
  sidebarOpen,
  setSidebarOpen,
  selectedAgent,
  setSelectedAgent,
  sessions,
  selectedSessionId,
  onSelectSession,
  onOpenHistory,
}) => {

  return (
    <aside className={`${sidebarOpen ? 'w-72' : 'w-20'} bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col h-full shrink-0 transition-all duration-300`}>
      <div className={`p-6 border-b border-slate-100 dark:border-slate-800 flex items-center ${sidebarOpen ? 'justify-between' : 'justify-center'} gap-3`}>
        <div className={`flex items-center gap-3 ${sidebarOpen ? '' : 'hidden'}`}>
          <div className="size-10 rounded-lg bg-white flex items-center justify-center shrink-0 overflow-hidden">
            <img src={logohvnh} alt="HVNH Logo" className="size-8 object-contain" />
          </div>
          <div className="flex flex-col">
            <h1 className="text-slate-900 dark:text-white text-lg font-bold leading-none">BAV Assistant</h1>
            <p className="text-slate-500 dark:text-slate-400 text-xs font-medium mt-1 uppercase tracking-wider"></p>
          </div>
        </div>
        <button
          onClick={() => setSidebarOpen(!sidebarOpen)}
          className="p-2 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors flex items-center justify-center shrink-0"
          title={sidebarOpen ? "Thu gọn" : "Mở rộng"}
        >
          <span className="material-symbols-outlined">
            {sidebarOpen ? 'chevron_left' : 'menu'}
          </span>
        </button>
      </div>

      {/* Agents List */}
      <nav className="flex-1 overflow-y-auto p-4 space-y-1 custom-scrollbar">
        {sidebarOpen && <p className="px-3 text-[10px] font-bold text-slate-400 uppercase tracking-widest mb-2">Chuyên gia hỗ trợ</p>}
        {AGENTS.map((agent) => {
          const isActiveAgent = selectedAgent === agent.key;
          const agentSessionCount = sessions.filter(s => s.agent === agent.key).length;

          return (
            <div key={agent.key} className="mb-0.5">
              <button
                className={`w-full flex items-center ${sidebarOpen ? 'px-3 justify-start' : 'justify-center px-0'} py-2.5 rounded-xl transition-all group gap-3 ${isActiveAgent
                  ? "bg-primary/10 text-primary font-semibold"
                  : "text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                  }`}
                onClick={() => {
                  if (!isActiveAgent) {
                    const agentSessions = sessions.filter(s => s.agent === agent.key);
                    if (agentSessions.length > 0) {
                      onSelectSession(agentSessions[0].id);
                    } else {
                      setSelectedAgent(agent.key);
                    }
                  }
                }}
                title={!sidebarOpen ? agent.label : ""}
              >
                <span className={`material-symbols-outlined ${isActiveAgent ? "fill-1" : "group-hover:text-primary"}`}>
                  {agent.icon}
                </span>
                {sidebarOpen && (
                  <span className="text-sm truncate flex-1 text-left">{agent.label}</span>
                )}
                {sidebarOpen && agentSessionCount > 0 && (
                  <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                    isActiveAgent
                      ? "bg-primary/20 text-primary"
                      : "bg-slate-100 dark:bg-slate-800 text-slate-400"
                  }`}>
                    {agentSessionCount}
                  </span>
                )}
                {sidebarOpen && (
                  <AgentMenu
                    agentKey={agent.key}
                    onNewChat={() => setSelectedAgent(agent.key)}
                    onHistory={() => onOpenHistory(agent.key)}
                  />
                )}
              </button>
            </div>
          );
        })}
      </nav>

      {/* Bottom Sidebar Actions */}
      <div className="p-4 border-t border-slate-100 dark:border-slate-800 flex flex-col items-center">
        <div className={`w-full ${sidebarOpen ? '' : 'hidden'}`}>
          <Thaydoisangtoi />
        </div>

        {!sidebarOpen && (
          <button className="p-2 rounded-full text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 transition-all flex items-center justify-center mb-4">
            <span className="material-symbols-outlined" title="Chế độ hiển thị" onClick={() => document.documentElement.classList.toggle('dark')}>dark_mode</span>
          </button>
        )}

        <div className={`mt-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 w-full ${sidebarOpen ? '' : 'items-center justify-center flex'}`}>
          <div className={`flex items-center ${sidebarOpen ? 'gap-3' : 'justify-center'} mb-2`}>
            <div className="size-8 rounded-full bg-slate-200 dark:bg-slate-700 overflow-hidden shrink-0">
              <img className="size-full object-cover" alt="User profile avatar image" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCiipsr0GtS36ssAHg-q4Aquyj9Tf-LipoCgx3m76atCLbN5G_8XXGEMgfoNeEmf-ZsMDaBY-aTooWU97sA8ctqAPIjebP_on_RFxlo29JGjLjbovw2qHghUKIcQlSkXKbkQIw0mo06E486HLNdW0aF_fbw5QFt6D60EzYguwpDdAuL_0vlbODGMgW3pSkXKbQIw0mo06E486HLNdW0aF_fbw5QFt6D60EzYguwpDdAuL_0vlbODGMgW3pSk0gtUxC-sdDB5aRz9zh1QvBoeXGU3ElVhBID6JHxGjvENg0QP-rFwyZ-5Yn10zdsMBopXhEEA-ZYisS-E" />
            </div>
            {sidebarOpen && (
              <div className="flex flex-col truncate">
                <p className="text-xs font-bold text-slate-900 dark:text-white text-left truncate">Sinh viên BAV</p>
                <p className="text-[10px] text-slate-500 text-left">ID: 21A12345</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;