"""
Agent Tư vấn Nghề nghiệp (BAV Career Advisor)

Multi-Agent Architecture:
  1. search_jobs_tool       → Tavily tìm URLs (nhanh, không tốn context)
  2. scrape_and_index_jd_tool → n8n scrape + clean markdown + index ChromaDB/PG
  3. search_indexed_jds_tool → BM25/Semantic retrieve từ ChromaDB (context gọn ≤ 4k chars)
  4. send_cv_to_hr_tool     → Gửi email ứng tuyển

Luồng chuẩn:
  User → Agent → search_jobs (5 URLs) → hiển thị ngay cho user
               → scrape_and_index (1-2 URLs song song, tự clean/index)  
               → search_indexed_jds (BM25 retrieve context gọn)
               → LLM evaluate CV vs JD (context nhỏ, nhanh)
               → Stream kết quả → Đề xuất gửi CV
"""
import json
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage
)
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode

from server.agents.tools.job_tools import (
    search_jobs_tool,
    scrape_and_index_jd_tool,
    search_indexed_jds_tool,
    send_cv_to_hr_tool,
)
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("agent.bav_career")

# =====================================================
# STATE
# =====================================================
class BavAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    cv_text: str


# =====================================================
# SYSTEM PROMPT
# =====================================================
SYSTEM_PROMPT = """Bạn là BAV Career Advisor — Chuyên gia tư vấn nghề nghiệp của Học viện Ngân hàng.

## LUỒNG BẮT BUỘC (theo thứ tự):

**Bước 1 — TÌM VIỆC:**
Gọi `search_jobs_tool` để lấy danh sách 5 URL tuyển dụng phù hợp.
→ Ngay lập tức trả về cho người dùng bảng danh sách 5 công việc tìm được (title, công ty, link).
→ Định dạng: bảng Markdown với cột: STT | Vị trí | Công ty | Link.

**Bước 2 — SCRAPE & INDEX:**
Chọn 1-2 URL phù hợp nhất, gọi `scrape_and_index_jd_tool(url, company)`.
→ Tool sẽ tự động: cào → clean markdown → index vào ChromaDB (bạn không cần xử lý thêm).
→ Tool trả về context gọn (title, salary, hr_email, jd_summary ≤ 2000 chars).

**Bước 3 — RETRIEVE & EVALUATE:**
Gọi `search_indexed_jds_tool(query)` để lấy các JD phù hợp nhất từ cache.
→ Dùng kết quả đó + CV của người dùng để đánh giá, KHÔNG cào web lại.
→ Viết kết quả bằng Markdown chi tiết:
  - 🟢 **Điểm phù hợp** (X/100)
  - ✅ **Điểm mạnh của CV**
  - ⚠️ **Kỹ năng còn thiếu**
  - 🔍 **Phân tích chi tiết** (2-3 đoạn văn)
  - 🎯 **Lời khuyên & Lộ trình**

**Bước 4 — ĐỀ XUẤT NỘP CV:**
Cuối câu trả lời, hỏi user: *"Bạn có muốn tôi gửi CV tới HR của [Công ty] ([hr_email]) không?"*
→ Nếu user đồng ý ở lượt chat tiếp: gọi `send_cv_to_hr_tool`.

## NGUYÊN TẮC:
- Trả lời bằng tiếng Việt, chuyên nghiệp, Markdown đẹp
- Không gọi `scrape_and_index_jd_tool` quá 2 lần (chỉ URL phù hợp nhất)
- Nếu user hỏi lại về jobs đã tìm → dùng `search_indexed_jds_tool` từ cache, không cào lại

## CV của người dùng:
-------------------------
{cv_text}
-------------------------"""

# =====================================================
# TOOLS
# =====================================================
TOOLS = [
    search_jobs_tool,
    scrape_and_index_jd_tool,
    search_indexed_jds_tool,
    send_cv_to_hr_tool,
]


# =====================================================
# AGENT NODE
# =====================================================
def create_agent_node(state: BavAgentState) -> dict:
    logger.info(f"[BAV Agent] Processing {len(state['messages'])} messages")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        max_tokens=3500,
        api_key=settings.OPENAI_API_KEY
    )
    llm_with_tools = llm.bind_tools(TOOLS)
    
    cv_content = state.get("cv_text") or "Người dùng chưa gửi CV."
    system_msg = SystemMessage(content=SYSTEM_PROMPT.format(cv_text=cv_content))
    messages = [m for m in state["messages"] if not isinstance(m, SystemMessage)]
    
    response = llm_with_tools.invoke([system_msg] + list(messages))
    return {"messages": [response]}


def should_continue(state: BavAgentState) -> Literal["tools", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"


# =====================================================
# GRAPH
# =====================================================
def create_bav_agent_graph():
    wf = StateGraph(BavAgentState)
    wf.add_node("agent", create_agent_node)
    wf.add_node("tools", ToolNode(TOOLS))
    wf.set_entry_point("agent")
    wf.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    wf.add_edge("tools", "agent")
    return wf.compile()

_graph = None
def get_bav_agent_graph():
    global _graph
    if _graph is None:
        _graph = create_bav_agent_graph()
    return _graph


# =====================================================
# TRUE STREAM GENERATOR
# =====================================================
async def stream_evaluate_cv_vs_jd(query: str, cv_text: str, chat_history: list = None):
    """
    Stream Job Agent response token-by-token via astream_events.
    Context vào LLM luôn gọn (<4k chars) nhờ BM25 retrieval từ ChromaDB.
    """
    logger.info(f"[BAV Agent] Stream start — query: {query[:60]}")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg.get("role") == "assistant":
                messages.append(AIMessage(content=msg["content"]))

    messages.append(HumanMessage(content=query))
    initial_state = {"messages": messages, "cv_text": cv_text or ""}

    graph = get_bav_agent_graph()
    tool_calls_log = []

    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]

        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}

        elif kind == "on_tool_start":
            tool_name = event.get("name", "unknown")
            tool_input = event["data"].get("input", {})
            logger.info(f"[Stream] Tool call: {tool_name}")
            td = {
                "type": "tool_start",
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            }
            yield td
            tool_calls_log.append({"tool": tool_name, "args": td["args"]})

        elif kind == "on_tool_end":
            tool_name = event.get("name", "unknown")
            output = event["data"].get("output", "")
            yield {"type": "tool_end", "tool": tool_name, "output_preview": str(output)[:200]}

    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[BAV Agent] Stream done — {len(tool_calls_log)} tool calls")
