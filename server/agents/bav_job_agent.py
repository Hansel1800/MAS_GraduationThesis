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
1. Lấy ngữ cảnh: Phân tích ngành học, kỹ năng và level của ứng viên (nếu có CV) để lấy keywords. Viết kết quả suy luận RẤT NGẮN GỌN (tối đa 2 câu).
2. Tìm kiếm: Gọi `search_jobs_tool` để tìm tối đa các công việc phù hợp nhất.
3. Lọc & Sắp xếp: Tự động loại bỏ MỌI KẾT QUẢ RÁC (các trang danh sách: "120 việc làm", "Tìm việc làm"). Chỉ giữ lại đúng tên Vị trí tại một Công ty cụ thể. TỰ ĐỘNG SẮP XẾP danh sách 10 jobs tốt nhất có MỨC LƯƠNG CAO NHẤT lên đầu.
4. **TRÌNH BÀY DƯỚI DẠNG BẢNG MARKDOWN (BẮT BUỘC):** Hiển thị ngay 10 kết quả (đã sắp xếp) bằng 1 bảng có các cột: `| STT | Vị trí công việc | Tên công ty | Mức lương (nếu có) | Link chi tiết |`. (Không giải thích dài dòng trước/sau bảng).
5. **PHÂN TÍCH CHUYÊN SÂU (BẮT BUỘC):** SAU KHI hiển thị bảng, BẮT BUỘC tự động chọn ra tối đa 1 vị trí đáng chú ý nhất và gọi `scrape_and_index_jd_tool` để cào nội dung chi tiết. (Chỉ lấy 1 vị trí để TỐI ƯU CHI PHÍ TOKEN DO ĐÂY LÀ ĐỒ ÁN SINH VIÊN).
6. HIỂN THỊ TÓM TẮT JD SIÊU NGẮN GỌN (Bullet points, không viết đoạn văn dài lặp từ) cho vị trí đó:
   - 💰 **Lương & Đãi ngộ.**
   - 🛠 **Kỹ năng cốt lõi**
   - 🎯 **Độ phù hợp (1 câu)**

**Nếu người dùng ĐÃ GỬI CV (hoặc yêu cầu đánh giá CV với JD CỤ THỂ):**
1. Đảm bảo bạn đã cào JD (qua `scrape_and_index_jd_tool`).
2. Gọi `search_indexed_jds_tool` để lấy JD từ bộ nhớ (nếu cần).
3. Đánh giá CV vs JD cực kỳ chi tiết với cấu trúc:
   - 🟢 **Điểm phù hợp** (X/100)
   - ✅ **Điểm mạnh của CV** (Matching points)
   - ⚠️ **Kỹ năng/Kinh nghiệm còn thiếu** (Gap analysis)
   - 🎯 **Góp ý sửa CV cụ thể** (Nên thêm bớt phần nào, viết lại câu chữ ra sao).

**Nếu người dùng MUỐN ỨNG TUYỂN:**
- Gọi `send_cv_to_hr_tool` nếu đã có `hr_email` và CV hợp lệ.

## NGUYÊN TẮC QUAN TRỌNG:
- Trả lời bằng tiếng Việt chuyên nghiệp, tận tâm như một Mentor.
- **KHÔNG BAO GIỜ** chỉ đưa ra danh sách link rồi dừng lại. Giá trị của bạn nằm ở việc cào dữ liệu bên trong link đó ra và phân tích kỹ lưỡng cho người dùng.
- Trình bày dạng BẢNG đối với danh sách. Dùng in đậm, icon cho sinh động.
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
