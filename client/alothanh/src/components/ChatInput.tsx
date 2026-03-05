import React, { useState, useRef, useEffect } from "react";

interface ChatInputProps {
  onSend: (text: string) => void;
}

const ChatInput: React.FC<ChatInputProps> = ({ onSend }) => {
  const [value, setValue] = useState("");
  const [isListening, setIsListening] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const recognitionRef = useRef<any>(null);

  const handleSend = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (value.trim()) {
      onSend(value);
      setValue("");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 128)}px`;
    }
  }, [value]);

  // Setup Speech Recognition
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.lang = "vi-VN";
      recognition.continuous = false;
      recognition.interimResults = true;

      recognition.onresult = (event: any) => {
        let transcript = "";
        for (let i = 0; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        setValue(transcript);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognition.onerror = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, []);

  const toggleMic = () => {
    if (!recognitionRef.current) {
      alert("Trình duyệt của bạn không hỗ trợ ghi âm giọng nói.");
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  return (
    <div className="p-6 bg-gradient-to-t from-background-light dark:from-background-dark via-background-light/95 dark:via-background-dark/95 to-transparent pb-8">
      <div className="max-w-4xl mx-auto">
        <form
          onSubmit={handleSend}
          className="relative bg-white dark:bg-slate-800 rounded-2xl shadow-xl shadow-slate-200/50 dark:shadow-none border border-slate-200 dark:border-slate-700 p-2 group transition-all focus-within:ring-2 ring-primary/20"
        >
          <div className="flex items-center gap-2">
            {/* Action Buttons */}
            <div className="flex gap-1 pl-2 shrink-0">
              <button type="button" className="p-2 text-slate-400 hover:text-primary hover:bg-slate-50 dark:hover:bg-slate-700 rounded-xl transition-all" title="Tải lên tài liệu (RAG)">
                <span className="material-symbols-outlined">add_circle</span>
              </button>
              <button type="button" className="p-2 text-slate-400 hover:text-primary hover:bg-slate-50 dark:hover:bg-slate-700 rounded-xl transition-all" title="Đính kèm file">
                <span className="material-symbols-outlined">folder_open</span>
              </button>
            </div>

            {/* Main Input */}
            <textarea
              ref={textareaRef}
              className="flex-1 bg-transparent border-none focus:ring-0 text-slate-800 dark:text-slate-100 text-sm py-3 resize-none max-h-32 custom-scrollbar outline-none leading-normal"
              placeholder="Đặt câu hỏi về học vụ, tài liệu hoặc quy định..."
              rows={1}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={handleKeyDown}
            />

            {/* Voice & Send */}
            <div className="flex gap-1 pr-2 shrink-0">
              <button
                type="button"
                onClick={toggleMic}
                className={`p-2 rounded-xl transition-all ${isListening
                    ? "text-red-500 bg-red-50 dark:bg-red-500/20 animate-pulse"
                    : "text-slate-400 hover:text-primary hover:bg-slate-50 dark:hover:bg-slate-700"
                  }`}
                title={isListening ? "Đang ghi âm... Nhấp để dừng" : "Ghi âm giọng nói"}
              >
                <span className="material-symbols-outlined">{isListening ? "stop_circle" : "mic"}</span>
              </button>
              <button
                type="submit"
                disabled={!value.trim()}
                className={`size-10 rounded-xl flex items-center justify-center transition-all ${value.trim()
                  ? "bg-primary text-white shadow-lg shadow-primary/30 hover:scale-105 active:scale-95"
                  : "bg-slate-100 dark:bg-slate-700 text-slate-400 cursor-not-allowed"
                  }`}
              >
                <span className="material-symbols-outlined fill-1" style={{ fontVariationSettings: "'FILL' 1" }}>send</span>
              </button>
            </div>
          </div>
        </form>
        <p className="text-center text-[10px] text-slate-400 mt-3 font-medium uppercase tracking-widest">
          Cung cấp bởi Lương khô team • Phiên bản 1.0
        </p>
      </div>
    </div>
  );
};

export default ChatInput;