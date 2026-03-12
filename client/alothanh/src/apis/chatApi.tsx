const BASE_URL = "http://14.225.222.234:8000/api/v1";

// Map frontend agent keys → correct server SSE streaming endpoints
// - regulation router: prefix=/agents/regulation → POST /agents/regulation/chat/stream  ✅
// - research router:   prefix=/agents/research   → POST /agents/research/research/chat/stream (path includes /research/ prefix)
// - job router:        prefix=/agents/job        → POST /agents/job/evaluate/stream (uses FormData)
const AGENT_ENDPOINT_MAP: Record<string, string> = {
  chatbot: `${BASE_URL}/agents/regulation/chat/stream`,
  quydinh: `${BASE_URL}/agents/regulation/chat/stream`,
  hocbong: `${BASE_URL}/agents/regulation/chat/stream`,
  sukien: `${BASE_URL}/agents/regulation/chat/stream`,
  tailieu: `${BASE_URL}/agents/regulation/chat/stream`,
  nghiencuu: `${BASE_URL}/agents/research/research/chat/stream`,
  tuyendung: `${BASE_URL}/agents/job/evaluate/stream`,      // FormData endpoint
  tuvan: `${BASE_URL}/agents/major/chat/stream`,         // Major Advisor
};

const JOB_AGENT_KEYS = new Set(["tuyendung"]);

/**
 * Sends a user message to the correct agent endpoint via SSE.
 * Calls onToken for each streamed word, then onDone with sources.
 */
export async function streamUserMessage(
  agent: string,
  message: string,
  chatHistory: { role: string; content: string }[],
  onToken: (token: string) => void,
  onDone: (sources?: string[]) => void,
  onError: (err: string) => void,
  file?: File | null
) {
  const url = AGENT_ENDPOINT_MAP[agent] ?? `${BASE_URL}/agents/regulation/chat/stream`;

  let fetchInit: RequestInit;

  if (JOB_AGENT_KEYS.has(agent)) {
    // Job agent takes multipart/form-data
    const form = new FormData();
    form.append("query", message);
    form.append("chat_history", JSON.stringify(chatHistory));
    if (file) {
      form.append("cv_file", file);
    }
    fetchInit = {
      method: "POST",
      body: form,
      headers: { Accept: "text/event-stream" }
    };
  } else {
    // All other agents take JSON
    fetchInit = {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ query: message, chat_history: chatHistory }),
    };
  }

  try {
    const res = await fetch(url, fetchInit);

    if (!res.ok || !res.body) {
      onError(`Lỗi kết nối server (HTTP ${res.status}). Đảm bảo server đang chạy tại localhost:8000.`);
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    const sources: string[] = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      // SSE messages are separated by double newlines
      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";

      for (const part of parts) {
        const line = part.replace(/^data: /, "").trim();
        if (!line) continue;
        try {
          const event = JSON.parse(line);
          if (event.type === "token") {
            onToken(event.content ?? "");
          } else if (event.type === "sources" && Array.isArray(event.sources)) {
            sources.push(
              ...event.sources.map((s: { source?: string } | string) =>
                typeof s === "string" ? s : s?.source ?? ""
              )
            );
          } else if (event.type === "done") {
            onDone(sources);
          } else if (event.type === "error") {
            onError(event.message ?? "Lỗi không xác định từ server.");
          }
        } catch {
          // ignore malformed SSE lines
        }
      }
    }
    onDone(sources);
  } catch (err) {
    onError("Không thể kết nối đến máy chủ. Hãy chắc chắn server đang chạy tại localhost:8000.");
  }
}
