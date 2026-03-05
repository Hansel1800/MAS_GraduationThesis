import React, { useState, useEffect, useRef } from "react";
import ChatInput from "./ChatInput.tsx";
import { sendUserMessage } from "../apis/chatApi.tsx";
import RecruitmentPanel from "./RecruitmentPanel.tsx";

interface Message {
  id: number;
  sender: "user" | "bot";
  text: string;
}

interface MainChatProps {
  agent: string;
}

const DEFAULT_BOT_MSG = `Xin chào! Tôi là trợ lý AI chuyên biệt của Học viện Ngân hàng.
<br/><br/>
Tôi có thể giúp bạn tra cứu nhanh các thông tin về:
<ul class="list-disc ml-5 mt-2 space-y-1">
<li>Quy chế đào tạo & chuẩn đầu ra.</li>
<li>Thông tin học bổng & hỗ trợ tài chính.</li>
<li>Lịch trình sự kiện & hội thảo khoa học.</li>
<li>Hướng dẫn quy trình hành chính.</li>
</ul>
Hôm nay tôi có thể hỗ trợ gì cho bạn?`;

const AGENT_LABELS: { [key: string]: string } = {
  chatbot: "Hỏi đáp chung",
  tailieu: "Tài liệu học thuật",
  tuyendung: "Tuyển dụng & Việc làm",
  sukien: "Sự kiện & Hội thảo",
  hocbong: "Học bổng sinh viên",
  nghiencuu: "Nghiên cứu khoa học",
  quydinh: "Quy định & Quy chế",
};

const MainChat: React.FC<MainChatProps & { sessionId: string }> = ({ agent, sessionId }) => {
  const [allMessages, setAllMessages] = useState<{ [sessionId: string]: Message[] }>({});
  const [apiKey, setApiKey] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const messages = allMessages[sessionId] || [{ id: 1, sender: "bot", text: DEFAULT_BOT_MSG }];

  useEffect(() => {
    setAllMessages((prev) => {
      if (!prev[sessionId]) {
        return { ...prev, [sessionId]: [{ id: 1, sender: "bot", text: DEFAULT_BOT_MSG }] };
      }
      return prev;
    });
  }, [sessionId]);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (text: string) => {
    const userMsg: Message = {
      id: messages.length + 1,
      sender: "user",
      text,
    };
    const newMessages = [...messages, userMsg];
    setAllMessages((prev) => ({
      ...prev,
      [sessionId]: newMessages,
    }));

    try {
      const data = await sendUserMessage(agent, text);
      const botMsg: Message = {
        id: newMessages.length + 1,
        sender: "bot",
        text: data.reply || "Không nhận được phản hồi từ bot.",
      };
      setAllMessages((prev) => ({
        ...prev,
        [sessionId]: [...prev[sessionId], botMsg],
      }));
    } catch (err) {
      setAllMessages((prev) => ({
        ...prev,
        [sessionId]: [
          ...prev[sessionId],
          {
            id: newMessages.length + 1,
            sender: "bot",
            text: "Lỗi kết nối API.",
          },
        ],
      }));
    }
  };

  return (
    <div className="flex flex-1 min-h-0 w-full relative">
      <div className="flex flex-col flex-1 min-h-0 bg-background-light dark:bg-background-dark">
        {/* Messages area - scrollable */}
        <div className="flex-1 min-h-0 overflow-y-auto px-4 md:px-12 py-8 space-y-8 custom-scrollbar">
          {/* Agent info bar */}
          <div className="flex items-center justify-between bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-2.5 shadow-sm">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-primary text-lg">description</span>
              <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                {AGENT_LABELS[agent] || agent}
              </span>
            </div>
            <button className="flex items-center gap-1 text-sm text-primary hover:text-primary/80 font-medium transition-colors">
              <span className="material-symbols-outlined text-base">expand_more</span>
              Xem dữ liệu
            </button>
          </div>

          {messages.map((msg) => {
            if (msg.sender === "bot") {
              return (
                <div key={msg.id} className="flex items-start gap-4 max-w-3xl">
                  <div className="size-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0 border border-primary/20">
                    <span className="material-symbols-outlined text-primary">smart_toy</span>
                  </div>
                  <div className="flex flex-col gap-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-500 uppercase">BAV Assistant</span>
                      <span className="text-[10px] text-slate-400">Vừa xong</span>
                    </div>
                    <div
                      className="bg-white dark:bg-slate-800 p-4 rounded-2xl rounded-tl-none shadow-sm border border-slate-100 dark:border-slate-700 text-slate-800 dark:text-slate-200 leading-relaxed"
                      dangerouslySetInnerHTML={{ __html: msg.text }}
                    />
                  </div>
                </div>
              );
            } else {
              return (
                <div key={msg.id} className="flex items-start gap-4 max-w-3xl ml-auto flex-row-reverse">
                  <div className="size-10 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-slate-500">person</span>
                  </div>
                  <div className="flex flex-col gap-1 items-end">
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] text-slate-400">Vừa xong</span>
                      <span className="text-xs font-bold text-slate-500 uppercase">Bạn</span>
                    </div>
                    <div className="bg-primary text-white p-4 rounded-2xl rounded-tr-none shadow-lg shadow-primary/10 leading-relaxed whitespace-pre-wrap">
                      {msg.text}
                    </div>
                  </div>
                </div>
              );
            }
          })}
          {/* Auto-scroll anchor */}
          <div ref={messagesEndRef} />
        </div>

        {/* Chat input - fixed at bottom */}
        <div className="shrink-0">
          <ChatInput onSend={sendMessage} />
        </div>
      </div>

      {agent === "tuyendung" && (
        <RecruitmentPanel />
      )}
    </div>
  );
};

export default MainChat;
