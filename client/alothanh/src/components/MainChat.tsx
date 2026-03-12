import React, { useState, useEffect, useRef } from "react";
import ChatInput from "./ChatInput";
import { streamUserMessage, getSuggestedQuestions } from "../apis/chatApi";
import RecruitmentPanel from "./RecruitmentPanel";
import JobApplicationWorkspace from "./JobApplicationWorkspace";
import JobApplicationDashboard from "./JobApplicationDashboard";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Message {
  id: number;
  sender: "user" | "bot";
  text: string;
  streaming?: boolean;
  sources?: string[];
  feedback?: "up" | "down";
}

interface MainChatProps {
  agent: string;
  sessionId: string;
  onUpdateTitle?: (title: string) => void;
}

const getBotGreeting = (agent: string) => {
  const base = "Xin chào! Tôi là trợ lý AI của Học viện Ngân hàng.\n\n";
  switch (agent) {
    case "tuyendung":
      return base + "Tôi là chuyên gia **Tư vấn Tuyển dụng & Việc làm**. Tôi có thể giúp bạn:\n" +
        "- Tìm kiếm việc làm, thực tập phù hợp.\n" +
        "- Đánh giá độ phù hợp của CV với một Job Description (JD).\n" +
        "- Giải đáp các thắc mắc về kỹ năng nghề nghiệp.\n\n" +
        "Bạn có muốn đánh giá CV hoặc tìm việc ngay không?";
    case "nghiencuu":
      return base + "Tôi là chuyên gia **Hỗ trợ Nghiên cứu Khoa học**. Tôi có thể giúp bạn:\n" +
        "- Tìm kiếm các bài báo, bài viết và tài liệu nghiên cứu liên quan.\n" +
        "- Tóm tắt các văn bản nghiên cứu dài.\n" +
        "- Đề xuất dàn ý cho bài tiểu luận, NCKH.\n\n" +
        "Hôm nay bạn đang nghiên cứu về chủ đề gì?";
    case "hocbong":
      return base + "Tôi là chuyên gia **Tư vấn Học bổng**. Tôi có thể giúp bạn:\n" +
        "- Tra cứu các loại học bổng sinh viên hiện có tại HVNH.\n" +
        "- Hướng dẫn thủ tục, điều kiện xin học bổng.\n" +
        "- Giải đáp các thắc mắc về tiêu chí đăng ký.\n\n" +
        "Bạn muốn tìm hiểu thông tin học bổng nào?";
    case "sukien":
      return base + "Tôi là chuyên gia **Thông tin Sự kiện**. Tôi có thể giúp bạn:\n" +
        "- Tra cứu lịch trình các sự kiện, đại hội, hội thảo sắp tới tại trường.\n" +
        "- Cung cấp thông tin chi tiết về thời gian, địa điểm, nội dung sự kiện.\n\n" +
        "Bạn quan tâm đến sự kiện nào?";
    case "tuvan":
      return base + "Tôi là **Chuyên gia Tư vấn Ngành học**. Tôi có thể giúp bạn:\n" +
        "- Tìm hiểu chi tiết về các ngành đào tạo tại Học viện Ngân hàng.\n" +
        "- So sánh điểm chuẩn, chỉ tiêu, tổ hợp môn giữa các ngành.\n" +
        "- Định hướng lộ trình nghề nghiệp và chỉ ra các vị trí việc làm sau khi ra trường.\n\n" +
        "Bạn đang phân vân giữa những ngành học nào hay có nguyện vọng xét tuyển ra sao?";
    case "quydinh":
    case "chatbot":
    default:
      return base + "Tôi có thể giúp bạn tra cứu nhanh các thông tin chung về:\n" +
        "- Quy chế đào tạo & chuẩn đầu ra.\n" +
        "- Thông tin học bổng & hỗ trợ tài chính.\n" +
        "- Lịch trình sự kiện & hội thảo khoa học.\n" +
        "- Hướng dẫn và các quy trình hành chính.\n\n" +
        "Hôm nay tôi có thể hỗ trợ gì cho bạn?";
  }
};

const AGENT_LABELS: { [key: string]: string } = {
  chatbot: "Hỏi đáp chung",
  tailieu: "Tài liệu học thuật",
  tuyendung: "Tuyển dụng & Việc làm",
  sukien: "Sự kiện & Hội thảo",
  hocbong: "Học bổng sinh viên",
  nghiencuu: "Nghiên cứu khoa học",
  quydinh: "Quy định & Quy chế",
  tuvan: "Tư vấn ngành học",      // ← Major Advisor Agent
};

const MainChat: React.FC<MainChatProps> = ({ agent, sessionId, onUpdateTitle }) => {
  const [allMessages, setAllMessages] = useState<{ [sid: string]: Message[] }>({});
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const isStreaming = useRef(false);

  const messages = allMessages[sessionId] ?? [
    { id: 1, sender: "bot", text: getBotGreeting(agent) },
  ];

  // Workspace State
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const [workspaceData, setWorkspaceData] = useState({
    title: "",
    company: "",
    matchScore: 0,
    jdSummary: "",
    hrEmail: "",
    suggestedLetter: "",
  });
  const [lastCvFile, setLastCvFile] = useState<File | null>(null);

  // Init session with greeting and fetch suggestions
  useEffect(() => {
    const loadMessages = async () => {
      // 1. Try loading from DB first
      try {
        const { getConversationDetail } = await import("../apis/chatApi");
        const detail = await getConversationDetail(sessionId);
        if (detail && detail.messages && detail.messages.length > 0) {
          const dbMsgs = detail.messages.map((m: any, idx: number) => ({
            id: idx + 1,
            sender: m.role === "assistant" || m.role === "bot" ? "bot" : "user",
            text: m.content
          }));
          setAllMessages((prev) => ({ ...prev, [sessionId]: dbMsgs }));
        } else {
          // Fallback to localStorage if DB empty or failed
          const saved = localStorage.getItem("bav_chat_messages");
          if (saved) {
            try {
              const parsed = JSON.parse(saved);
              if (parsed[sessionId]) {
                setAllMessages(parsed);
              } else {
                setAllMessages((prev) => ({
                  ...prev,
                  [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
                }));
              }
            } catch (e) {
              console.error("Failed to parse local messages", e);
            }
          } else {
            setAllMessages((prev) => ({
              ...prev,
              [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
            }));
          }
        }
      } catch (e) {
        console.error("Failed to load from DB", e);
      }
    };

    loadMessages();
    getSuggestedQuestions(agent).then(setSuggestions);
    // Load workspace data from localStorage
    const savedWorkspace = localStorage.getItem("bav_workspace_data");
    if (savedWorkspace) {
      try {
        setWorkspaceData(JSON.parse(savedWorkspace));
      } catch (e) {
        console.error("Failed to parse workspace data", e);
      }
    }
  }, [sessionId, agent]);

  // Save to localStorage when workspaceData changes
  useEffect(() => {
    if (workspaceData.title) {
      localStorage.setItem("bav_workspace_data", JSON.stringify(workspaceData));
    }
  }, [workspaceData]);

  // Save to localStorage when allMessages changes
  useEffect(() => {
    if (Object.keys(allMessages).length > 0) {
      localStorage.setItem("bav_chat_messages", JSON.stringify(allMessages));
    }
  }, [allMessages]);

  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Build chat_history for the API from current session messages
  const buildHistory = (msgs: Message[]) =>
    msgs
      .filter((m) => !m.streaming)
      .map((m) => ({ role: m.sender === "user" ? "user" : "assistant", content: m.text }));

  const sendMessage = async (text: string, file?: File | null) => {
    if (isStreaming.current) return;
    isStreaming.current = true;
    if (file) setLastCvFile(file);

    const currentMsgs = allMessages[sessionId] ?? [
      { id: 1, sender: "bot", text: getBotGreeting(agent) },
    ];

    const userMsg: Message = {
      id: currentMsgs.length + 1,
      sender: "user",
      text: file ? `${text}\n*(Đính kèm tệp: ${file.name})*` : text,
    };

    const botPlaceholder: Message = {
      id: currentMsgs.length + 2,
      sender: "bot",
      text: "",
      streaming: true,
    };

    const withUser = [...currentMsgs, userMsg, botPlaceholder];
    setAllMessages((prev) => ({ ...prev, [sessionId]: withUser }));

    // Auto-update session title and save to DB if it's the first user message
    if (currentMsgs.length <= 1) {
      const topic = text.length > 30 ? text.substring(0, 30) + "..." : text;
      
      // Update local state via App.tsx prop
      if (onUpdateTitle) onUpdateTitle(topic);

      import("../apis/chatApi").then(api => {
        // 1. Create conversation in DB with the frontend sessionId (UUID)
        api.createConversation(agent, topic, sessionId).then((conv) => {
          if (conv && conv.id) {
            // Success creating conv, now save the user message
            api.saveChatMessage(conv.id, "user", userMsg.text).catch(err => console.error("DB User Msg save failed:", err));
          }
        }).catch(err => console.error("DB Create Conv failed:", err));
      });
    } else {
      // Just save message to DB
      import("../apis/chatApi").then(api => {
        api.saveChatMessage(sessionId, "user", userMsg.text).catch(err => console.error("DB User Message save failed:", err));
      });
    }

    await streamUserMessage(
      agent,
      text,
      buildHistory(currentMsgs),
      // onToken — append each streamed word
      (token) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = { ...last, text: last.text + token };
          }
          return { ...prev, [sessionId]: msgs };
        });
      },
      (sources) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = { ...last, streaming: false, sources };
            
            // RELIABLE WORKSPACE SYNC: Parse <job_metadata> tag
            const metadataMatch = last.text.match(/<job_metadata>([\s\S]*?)<\/job_metadata>/);
            if (metadataMatch) {
              try {
                let jsonStr = metadataMatch[1].trim();
                jsonStr = jsonStr.replace(/^```json\s*|```$/g, "").trim();
                const data = JSON.parse(jsonStr);
                setWorkspaceData({
                  title: data.title || data.position || "Vị trí ứng tuyển",
                  company: data.company || "Công ty",
                  matchScore: data.match_score || data.matchScore || 0,
                  jdSummary: data.jd_summary || data.jdSummary || "Phân tích JD chi tiết...",
                  hrEmail: data.hr_email || data.hrEmail || "",
                  suggestedLetter: data.suggested_letter || data.suggestedLetter || "",
                });
              } catch (e) {
                console.error("Failed to parse job metadata", e);
              }
            } else {
              // Fallback to legacy heuristic
              const emailMatch = last.text.match(/([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)/);
              const scoreMatch = last.text.match(/(\d+)\/100/);
              if (emailMatch) {
                setWorkspaceData(prevWS => ({
                  ...prevWS,
                  hrEmail: emailMatch[0],
                  matchScore: scoreMatch ? parseInt(scoreMatch[1]) : prevWS.matchScore || 85
                }));
              }
            }

            // Save final bot response to DB for persistence
            import("../apis/chatApi").then(api => {
              api.saveChatMessage(sessionId, "bot", last.text).catch(err => console.error("DB Bot save failed:", err));
            });
          }
          return { ...prev, [sessionId]: msgs };
        });
        isStreaming.current = false;
      },
      // onError
      (err) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = {
              ...last,
              text: `⚠️ ${err}`,
              streaming: false,
            };
          }
          return { ...prev, [sessionId]: msgs };
        });
        isStreaming.current = false;
      },
      file
    );
  };

  return (
    <div className="flex flex-1 min-h-0 w-full relative">
      <div className="flex flex-col flex-1 min-h-0 bg-background-light dark:bg-background-dark">
        {/* Messages area */}
        <div className="flex-1 min-h-0 overflow-y-auto px-4 md:px-12 py-8 space-y-8 custom-scrollbar">
          {/* Agent info bar */}
          <div className="flex items-center justify-between bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-2.5 shadow-sm">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-primary text-lg">description</span>
              <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                {AGENT_LABELS[agent] || agent}
              </span>
            </div>

            {/* INTEGRATION: WORKSPACE TOGGLE */}
            {agent === "tuyendung" && (
              <div className="flex bg-slate-100 dark:bg-slate-900/50 p-1 rounded-xl border border-slate-200 dark:border-slate-800">
                <button 
                  onClick={() => setWorkspaceOpen(false)}
                  className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${!workspaceOpen ? 'bg-white dark:bg-slate-800 shadow-sm text-primary' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">forum</span>
                  Hội thoại
                </button>
                <button 
                  onClick={() => setWorkspaceOpen(true)}
                  className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${workspaceOpen ? 'bg-white dark:bg-slate-800 shadow-sm text-primary' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">rocket_launch</span>
                  Workspace
                </button>
              </div>
            )}
          </div>

          {!workspaceOpen ? (
            <>
              {messages.map((msg) => {
                if (msg.sender === "bot") {
              return (
                <div key={msg.id} className="flex items-start gap-4 max-w-4xl group">
                  <div className="size-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0 border border-primary/20">
                    <span className="material-symbols-outlined text-primary">smart_toy</span>
                  </div>
                  <div className="flex flex-col gap-1 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-500 uppercase">BAV Assistant</span>
                    </div>
                    <div className="bg-white dark:bg-slate-800 p-4 rounded-2xl rounded-tl-none shadow-sm border border-slate-100 dark:border-slate-700 text-slate-800 dark:text-slate-200 leading-relaxed w-fit flex flex-col gap-2 min-w-[60px]">
                      {msg.text || !msg.streaming ? (
                        <div className="markdown-body text-[14.5px]">
                          <ReactMarkdown 
                            remarkPlugins={[remarkGfm]}
                            components={{
                              a: ({ node, ...props }) => (
                                <a {...props} target="_blank" rel="noopener noreferrer" />
                              )
                            }}
                          >
                            {msg.text.replace(/<job_metadata>[\s\S]*?<\/job_metadata>/, "").trim() + (msg.streaming ? " █" : "")}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <div className="flex gap-1.5 items-center justify-center h-5 px-1">
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "0ms" }} />
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "150ms" }} />
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "300ms" }} />
                        </div>
                      )}

                      {/* Workspace Trigger Button within the message content if email detected */}
                      {!msg.streaming && agent === "tuyendung" && msg.text.includes("@") && (
                        <button 
                          onClick={() => setWorkspaceOpen(true)}
                          className="mt-2 flex items-center gap-2 px-4 py-2 bg-primary/10 hover:bg-primary/20 text-primary rounded-xl text-xs font-bold transition-all border border-primary/20 w-fit"
                        >
                          <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
                          Mở Không gian Ứng tuyển chuyên sâu
                        </button>
                      )}
                    </div>
                    
                    {/* FEEDBACK BUTTONS */}
                    {!msg.streaming && msg.id !== 1 && (
                      <div className="flex items-center gap-2 mt-1 ml-1 opacity-0 group-hover:opacity-100 transition-opacity">
                         <button 
                           onClick={() => {
                             setAllMessages(prev => {
                               const msgs = [...(prev[sessionId] || [])];
                               const idx = msgs.findIndex(m => m.id === msg.id);
                               if (idx !== -1) msgs[idx] = { ...msgs[idx], feedback: "up" };
                               return { ...prev, [sessionId]: msgs };
                             });
                           }}
                           className={`p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors ${msg.feedback === 'up' ? 'text-green-500' : 'text-slate-400'}`}
                         >
                           <span className={`material-symbols-outlined text-[16px] ${msg.feedback === 'up' ? 'fill-1' : ''}`}>thumb_up</span>
                         </button>
                         <button 
                           onClick={() => {
                            setAllMessages(prev => {
                              const msgs = [...(prev[sessionId] || [])];
                              const idx = msgs.findIndex(m => m.id === msg.id);
                              if (idx !== -1) msgs[idx] = { ...msgs[idx], feedback: "down" };
                              return { ...prev, [sessionId]: msgs };
                            });
                           }}
                           className={`p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors ${msg.feedback === 'down' ? 'text-red-500' : 'text-slate-400'}`}
                         >
                           <span className={`material-symbols-outlined text-[16px] ${msg.feedback === 'down' ? 'fill-1' : ''}`}>thumb_down</span>
                         </button>
                         <span className="text-[10px] text-slate-400 ml-1">Cải thiện phản hồi</span>
                      </div>
                    )}
                    {/* Suggestions (only for the initial greeting or when relevant) */}
                    {msg.id === 1 && suggestions.length > 0 && (
                      <div className="mt-4 flex flex-wrap gap-2">
                        {suggestions.map((q, idx) => (
                          <button
                            key={idx}
                            onClick={() => sendMessage(q)}
                            className="bg-primary/5 hover:bg-primary/10 text-primary text-[13px] px-3.5 py-1.5 rounded-full border border-primary/20 transition-all hover:shadow-sm"
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    )}

                    {/* Sources */}
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2">
                        {msg.sources.filter(Boolean).map((src, i) => (
                          <a
                            key={i}
                            href={src}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-[11px] text-primary underline underline-offset-2 hover:text-primary/80 truncate max-w-[240px]"
                          >
                            📄 {src.split("/").pop() || src}
                          </a>
                        ))}
                      </div>
                    )}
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
          <div ref={messagesEndRef} />
            </>
          ) : (
            <div className="flex-1 min-h-0 bg-slate-50 dark:bg-slate-900 flex flex-col p-1 animate-in zoom-in-95 duration-300">
               <JobApplicationDashboard jobData={workspaceData} />
            </div>
          )}
        </div>

        {/* Chat input - Only show if not in workspace or keep it minimized? 
            Let's hide it in workspace mode for full focus as requested.
        */}
        {!workspaceOpen && (
          <div className="shrink-0">
            <ChatInput onSend={sendMessage} />
          </div>
        )}
      </div>

      {agent === "tuyendung" && !workspaceOpen && (
        <RecruitmentPanel
          onSendCV={(file) => sendMessage("Nhờ AI đánh giá CV giúp tôi", file)}
          onQuickSearch={(query) => sendMessage(query)}
        />
      )}

      {/* JOB APPLICATION WORKSPACE OVERLAY */}
      <JobApplicationWorkspace 
        isOpen={workspaceOpen}
        onClose={() => setWorkspaceOpen(false)}
        jobData={workspaceData}
        onSend={(email, title, letter) => {
          sendMessage(
            `Đồng ý. Hãy gửi email ứng tuyển tới ${email} cho vị trí ${title} với nội dung:\n\n${letter}`,
            lastCvFile
          );
        }}
      />
    </div>
  );
};

export default MainChat;
