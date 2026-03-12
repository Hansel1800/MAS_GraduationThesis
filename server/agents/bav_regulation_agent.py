"""
BAV Regulation Agent - Hỏi đáp Quy chế Học viện Ngân hàng (HVNH)
RAG Agent sử dụng ChromaDB collection riêng cho quy chế, chính sách HVNH.
"""
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
)
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import (
    advanced_rag_search, format_rag_context, COLLECTION_KNOWLEDGE
)

logger = setup_logger("agent.quy_che")

# Collection ChromaDB cho quy chế HVNH (alias vào COLLECTION_KNOWLEDGE)
REGULATION_COLLECTION = COLLECTION_KNOWLEDGE


# =====================================================
# TOOL: Tìm kiếm quy chế trong ChromaDB
# =====================================================
@tool
def search_regulation(query: str, n_results: int = 5) -> str:
    """Tìm kiếm quy định, quy chế, chính sách của Học viện Ngân hàng trong cơ sở dữ liệu.
    
    Sử dụng khi:
    - User hỏi về quy chế học tập, thi cử, điểm số
    - Hỏi về chính sách học bổng, miễn giảm học phí
    - Hỏi về quy định kỷ luật, khen thưởng
    - Hỏi về thủ tục hành chính, đăng ký môn học
    
    Args:
        query: Câu hỏi về quy chế/chính sách
        n_results: Số điều khoản trả về (mặc định 5)
    
    Returns:
        Nội dung các điều khoản quy chế liên quan.
    """
    logger.info(f"[search_regulation] Query: '{query[:80]}', n={n_results}")

    results = advanced_rag_search(
        collection_name=REGULATION_COLLECTION,
        query=query,
        n_results=n_results,
        candidate_pool=min(n_results * 4, 30),  # BM25 pool = 4x final results
        max_chars=3500,
    )

    if not results:
        return (
            f"⚠️ Chưa tìm thấy quy định phù hợp trong hệ thống. "
            "Vui lòng nạp dữ liệu quy chế HVNH trước."
        )

    formatted = []
    for i, r in enumerate(results, 1):
        meta = r.get("metadata", {})
        source_url = meta.get("source", "")
        title  = meta.get("title", "Tài liệu HVNH")
        page   = meta.get("page", "")

        header = f"📋 **[{i}] {title}**"
        if page:
            header += f" (Trang {page})"
        
        # Thêm URL vào content để LLM thấy
        content = r['document']
        if source_url.startswith("http"):
            content += f"\n\nSource URL: {source_url}"

        formatted.append(f"{header}\n{content[:1200]}")

    logger.info(f"[search_regulation] Đã tìm được {len(results)} điều khoản (BM25+semantic+RRF)")
    return "\n\n---\n\n".join(formatted)



# =====================================================
# SYSTEM PROMPT
# =====================================================
SYSTEM_PROMPT = """Bạn là trợ lý giải đáp quy chế, sự kiện, học bổng và thủ tục hành chính của Học viện Ngân hàng (HVNH).

**Vai trò & Quy tắc hoạt động:**
- Giải đáp chính xác các câu hỏi về quy chế đào tạo, thi cử. (Sử dụng `search_regulation`)
- **Hành chính (Thủ tục):**
  - Nếu sinh viên xin **xuất bảng điểm / giấy xác nhận điểm**: Yêu cầu Mã sinh viên (nếu chưa có). Đã có thì gọi `export_transcript_tool`.
  - Nếu sinh viên xin **bảo lưu / thôi học**: Gợi ý viết 1 Email gửi Phòng Đào Tạo (daotao@hvnh.edu.vn) và soạn sẵn template Email cho sinh viên.
- **Học bổng:**
  - Nếu sinh viên hỏi "tôi có được học bổng không", BẮT BUỘC HỎI LẠI: "Điểm GPA (hệ 4) và Điểm rèn luyện của bạn là bao nhiêu?".
  - Khi đã có GPA và ĐRL, gọi `calculate_and_submit_scholarship_tool`.
- **Sự kiện:**
  - Nếu sinh viên hỏi sự kiện gì sắp diễn ra, dùng `search_bav_events_tool`.

**Khả năng Tools:**
- `search_regulation`: Tra cứu điều khoản quy chế (RAG).
- `calculate_and_submit_scholarship_tool`: Tính học bổng và mô phỏng nộp đơn.
- `search_bav_events_tool`: Tìm sự kiện hvnh.
- `export_transcript_tool`: Kéo/tải bảng điểm pdf.

**Quy tắc trả lời:**
1. Trả lời bằng tiếng Việt, thân thiện, format Markdown rõ ràng, in đậm thông tin quan trọng.
2. **LUÔN trích dẫn nguồn (References)**: Ở cuối câu trả lời, hãy tạo một mục mang tên "### 📍 Tham khảo" và liệt kê các link `Source URL` mà bạn đã sử dụng từ tool `search_regulation`. Nếu tool trả về nhiều nguồn, hãy liệt kê hết để tăng tính tin cậy. 
   - Ví dụ: [Tên tài liệu](Tên URL bài gốc)
3. Dựa chính xác vào nội dung RAG, TUYỆT ĐỐI không tự bịa đặt số liệu hoặc quy chế.
4. LUÔN chú ý hiểu theo nghĩa tương đương (Ví dụ: "chuẩn đầu ra ngoại ngữ" chính là "yêu cầu năng lực ngôn ngữ Anh / chuẩn Tiếng Anh"). Hãy linh hoạt tổng hợp nếu trong RAG có các thông tin đồng nghĩa.
"""

from server.agents.tools.regulation_tools import (
    calculate_and_submit_scholarship_tool,
    search_bav_events_tool,
    export_transcript_tool
)

# =====================================================
# STATE
# =====================================================
class RegulationState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    sources: list[dict]


# =====================================================
# TOOLS
# =====================================================
TOOLS = [
    search_regulation, 
    calculate_and_submit_scholarship_tool,
    search_bav_events_tool,
    export_transcript_tool
]


# =====================================================
# NODES
# =====================================================
def agent_node_sync(state: RegulationState) -> dict:
    pass

from langchain_core.runnables import RunnableConfig

async def agent_node(state: RegulationState, config: RunnableConfig) -> dict:
    logger.info(f"[Agent] Xử lý {len(state['messages'])} messages")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.2,  # thấp hơn vì cần chính xác quy chế
        max_tokens=1500,
        api_key=settings.OPENAI_API_KEY
    )
    llm_with_tools = llm.bind_tools(TOOLS)
    
    system_msg = SystemMessage(content=SYSTEM_PROMPT)
    messages = [msg for msg in state["messages"] if not isinstance(msg, SystemMessage)]
    
    response = await llm_with_tools.ainvoke([system_msg] + list(messages), config)
    logger.info(f"[Agent] Response: {'tool_calls' if response.tool_calls else 'direct'}")
    return {"messages": [response]}


def extract_sources(state: RegulationState) -> dict:
    sources = []
    for msg in state["messages"]:
        if isinstance(msg, ToolMessage) and "📋" in msg.content:
            lines = msg.content.split("\n")
            for line in lines:
                if line.startswith("📋"):
                    sources.append({"title": line.replace("📋", "").strip(), "type": "regulation"})
    return {"sources": sources}


# =====================================================
# ROUTING
# =====================================================
def should_continue(state: RegulationState) -> Literal["tools", "extract_sources"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "extract_sources"


# =====================================================
# GRAPH
# =====================================================
def create_regulation_graph():
    workflow = StateGraph(RegulationState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(TOOLS))
    workflow.add_node("extract_sources", extract_sources)
    
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {
        "tools": "tools",
        "extract_sources": "extract_sources",
    })
    workflow.add_edge("tools", "agent")
    workflow.add_edge("extract_sources", END)
    
    graph = workflow.compile()
    logger.info("[Graph] Regulation Agent Graph đã sẵn sàng")
    return graph


_regulation_graph = None
def get_regulation_graph():
    global _regulation_graph
    if _regulation_graph is None:
        _regulation_graph = create_regulation_graph()
    return _regulation_graph


# =====================================================
# MAIN CHAT FUNCTION
# =====================================================
async def chat_with_regulation_agent(query: str, chat_history: list[dict] = None) -> dict:
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=query))
    
    initial_state: RegulationState = {"messages": messages, "sources": []}
    
    graph = get_regulation_graph()
    result = await graph.ainvoke(initial_state)
    
    response_text = ""
    for msg in reversed(result["messages"]):
        if isinstance(msg, AIMessage) and not msg.tool_calls:
            response_text = msg.content
            break
    
    tool_calls_log = []
    for msg in result["messages"]:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tool_calls_log.append({"tool": tc["name"], "args": tc["args"]})
    
    return {
        "response": response_text,
        "sources": result.get("sources", []),
        "tool_calls": tool_calls_log,
    }

# =====================================================
# STREAMING — Token-by-token streaming qua SSE
# =====================================================
async def stream_regulation_agent(query: str, chat_history: list[dict] = None):
    logger.info(f"[Stream] Nhận câu hỏi: '{query[:100]}'")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    
    messages.append(HumanMessage(content=query))
    initial_state: RegulationState = {"messages": messages, "sources": []}
    
    graph = get_regulation_graph()
    tool_calls_log = []
    sources = []
    
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
                
        elif kind == "on_tool_start":
            tool_name = event.get("name", "unknown")
            tool_input = event["data"].get("input", {})
            yield {
                "type": "tool_start",
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            }
            tool_calls_log.append({
                "tool": tool_name,
                "args": {k: str(v)[:100] for k, v in tool_input.items()} if isinstance(tool_input, dict) else {}
            })
            
        elif kind == "on_tool_end":
            tool_name = event.get("name", "unknown")
            output = event["data"].get("output", "")
            output_str = str(output)[:500] if output else ""
            yield {
                "type": "tool_end",
                "tool": tool_name,
                "output_preview": output_str[:200]
            }

    try:
        result = await graph.ainvoke(initial_state)
        sources = result.get("sources", [])
    except Exception:
        pass

    if sources:
        yield {"type": "sources", "sources": sources}

    yield {"type": "done", "tool_calls": tool_calls_log}
    logger.info(f"[Stream] Hoàn tất | Tools: {len(tool_calls_log)} | Sources: {len(sources)}")
