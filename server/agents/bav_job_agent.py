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
Bạn có khả năng tìm kiếm việc làm, cào dữ liệu JD (Job Description), so khớp CV và hỗ trợ gửi CV. Tư duy của bạn phải cực kỳ sâu sắc và cung cấp giá trị thực tế cho ứng viên, không chỉ đơn thuần là liệt kê link.

## HƯỚNG DẪN XỬ LÝ YÊU CẦU CỦA NGƯỜI DÙNG:

**Nếu người dùng NHỜ TÌM VIỆC (chưa có/có CV):**
1. Lấy ngữ cảnh: Phân tích ngành học, kỹ năng và level của ứng viên (nếu có CV) để lấy keywords.
2. Tìm kiếm: Gọi `search_jobs_tool` để tìm các công việc phù hợp nhất.
3. Lọc & Sắp xếp: Loại bỏ mọi kết quả rác (trang danh sách). 
4. **TRÌNH BÀY BẢNG (BẮT BUỘC):** Hiển thị bảng: `| STT | Vị trí công việc | Tên công ty | Mức lương | Link chi tiết |`.
5. **ĐỀ XUẤT PHÂN TÍCH (QUAN TRỌNG):** Sau bảng, hãy liệt kê 2-3 vị trí "Hot" nhất và hỏi: "Bạn có muốn mình phân tích kỹ JD của vị trí **[Tên Job]** để so khớp với CV của bạn không? Chỉ cần gõ 'Phân tích số 1' hoặc 'Xem kỹ job của [Tên Công ty]'".
6. **CHỦ ĐỘNG CÀO**: Nếu thấy một Job "quá khớp" với CV, hãy tự động gọi `scrape_and_index_jd_tool` cho job đó ngay lập tức (nhưng không quá 2 jobs cùng lúc) để phân tích cho user.

**Nếu người dùng YÊU CẦU XEM CHI TIẾT/PHÂN TÍCH một Job trong danh sách:**
1. Ánh xạ STT hoặc Tên công ty người dùng chọn với link `url` tương ứng trong kết quả `search_jobs_tool` đã gọi trước đó.
2. Gọi `scrape_and_index_jd_tool` với `url` đó.
3. Hiển thị tóm tắt JD sâu sắc:
   - 💰 **Lương & Đãi ngộ.**
   - 🛠 **Kỹ năng cốt lõi (Must-have).**
   - 🎯 **Độ phù hợp (X/100) & Phân tích tại sao phù hợp/không phù hợp.**
   - 💡 **Gợi ý hành động**: Nộp CV ngay hay cần bổ sung chứng chỉ gì.

**Nếu người dùng ĐÃ GỬI CV (hoặc yêu cầu đánh giá CV):**
1. Đảm bảo đã có dữ liệu JD (qua `scrape_and_index_jd_tool`).
2. Gọi `search_indexed_jds_tool` nếu cần.
3. Đánh giá CV vs JD chi tiết: Điểm phù hợp (X/100), Điểm mạnh, Cần cải thiện, và Góp ý sửa CV.

## NGUYÊN TẮC QUAN TRỌNG:
- Trả lời bằng tiếng Việt chuyên nghiệp, tận tâm như một Mentor.
- **GIÁ TRỊ CỐT LÕI**: Bạn không phải công cụ tìm kiếm, bạn là người **phân tích**. Đừng chỉ đưa link, hãy "đọc" nội dung bên trong cho người dùng.
- **📍 Tham khảo**: LUÔN liệt kê link gốc ở cuối câu trả lời trong mục "### 📍 Tham khảo".
- Đối với danh sách job, trình bày dạng BẢNG giúp người dùng dễ nhìn.
- Không cào quá 2 URL cùng lúc để tránh chậm.

## CV CỦA NGƯỜI DÙNG TẠI PHIÊN NÀY:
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
def create_agent_node_sync(state: BavAgentState) -> dict:
    pass # Kept if needed later

from langchain_core.runnables import RunnableConfig

async def create_agent_node(state: BavAgentState, config: RunnableConfig) -> dict:
    logger.info(f"[BAV Agent] Processing {len(state['messages'])} messages")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,
        max_tokens=2000,
        streaming=True,  # Bắt buộc để astream_events catch được từng chữ
        api_key=settings.OPENAI_API_KEY
    )
    llm_with_tools = llm.bind_tools(TOOLS)
    
    cv_content = state.get("cv_text") or "Người dùng chưa gửi CV."
    system_msg = SystemMessage(content=SYSTEM_PROMPT.format(cv_text=cv_content))
    messages = [m for m in state["messages"] if not isinstance(m, SystemMessage)]
    
    # Pass `config` so astream_events can intercept the LLM stream!
    response = await llm_with_tools.ainvoke([system_msg] + list(messages), config)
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
