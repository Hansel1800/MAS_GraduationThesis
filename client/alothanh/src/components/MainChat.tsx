import React, { useState, useEffect, useRef } from "react";
import ChatInput from "./ChatInput";
import { streamUserMessage } from "../apis/chatApi";
import RecruitmentPanel from "./RecruitmentPanel";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface Message {
  id: number;
  sender: "user" | "bot";
  text: string;
  streaming?: boolean;
  sources?: string[];
}

interface MainChatProps {
  agent: string;
  sessionId: string;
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

const MainChat: React.FC<MainChatProps> = ({ agent, sessionId }) => {
  const [allMessages, setAllMessages] = useState<{ [sid: string]: Message[] }>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const isStreaming = useRef(false);

  const messages = allMessages[sessionId] ?? [
    { id: 1, sender: "bot", text: getBotGreeting(agent) },
  ];

  // Init session with greeting
  useEffect(() => {
    setAllMessages((prev) => {
      if (!prev[sessionId]) {
        return {
          ...prev,
          [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
        };
      }
      return prev;
    });
  }, [sessionId]);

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
      // onDone — mark streaming complete, attach sources
      (sources) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = { ...last, streaming: false, sources };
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
          </div>

          {messages.map((msg) => {
            if (msg.sender === "bot") {
              return (
                <div key={msg.id} className="flex items-start gap-4 max-w-3xl">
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
                            {msg.text + (msg.streaming ? " █" : "")}
                          </ReactMarkdown>
                        </div>
                      ) : (
                        <div className="flex gap-1.5 items-center justify-center h-5 px-1">
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "0ms" }} />
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "150ms" }} />
                          <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "300ms" }} />
                        </div>
                      )}
                    </div>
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
        </div>

        {/* Chat input */}
        <div className="shrink-0">
          <ChatInput onSend={sendMessage} />
        </div>
      </div>

      {agent === "tuyendung" && (
        <RecruitmentPanel
          onSendCV={(file) => sendMessage("Nhờ AI đánh giá CV giúp tôi", file)}
          onQuickSearch={(query) => sendMessage(query)}
        />
      )}
    </div>
  );
};

export default MainChat;
