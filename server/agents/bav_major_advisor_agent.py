"""
Major Advisor Agent — Tư vấn ngành học HVNH (Phase 2 Agent)

Thiết kế:
  - Chuyên biệt tư vấn: chọn ngành, so sánh ngành, điểm chuẩn, cơ hội nghề nghiệp
  - Context: ChromaDB collection `hvnh_majors` + static data `hvnh_majors.py`
  - Tools: search_major_info, compare_majors, get_career_paths, search_related_jobs
  - Streaming: token-by-token via astream_events
"""
from typing import TypedDict, Annotated, Sequence, Literal
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt.tool_node import ToolNode
from langchain_core.runnables import RunnableConfig

from server.core.config import settings
from server.core.logging_config import setup_logger
from server.services.embedding_engine import (
    advanced_rag_search, format_rag_context, COLLECTION_MAJORS
)
from server.data.hvnh_majors import (
    HVNH_MAJORS, get_major_by_code,
    search_major_by_name, get_related_jobs_for_major, all_careers_text
)

logger = setup_logger("agent.bav_major_advisor")


# ─────────────────────────────────────────────────────────────
# TOOLS
# ─────────────────────────────────────────────────────────────
@tool
def search_major_info_tool(query: str) -> str:
    """
    Tìm thông tin chi tiết về ngành học tại HVNH từ ChromaDB và static data.
    Dùng khi user hỏi về 1 ngành cụ thể, điểm chuẩn, chương trình học.
    
    Args:
        query: Tên ngành, mã ngành, hoặc câu hỏi về ngành (tiếng Việt)
    """
    # 1. Tìm trong static data trước (fast, zero latency)
    keyword = query.lower()
    for word in keyword.split():
        matches = search_major_by_name(word)
        if matches:
            result_lines = []
            for m in matches[:3]:
                result_lines.append(
                    f"## {m['name']} (Mã: {m['code']})\n"
                    f"- Chỉ tiêu: {m['quota']}\n"
                    f"- Tổ hợp xét tuyển: {', '.join(m['subject_groups'])}\n"
                    f"- Điểm chuẩn 2024: {m.get('admission_score_2024') or 'Chưa có'}\n"
                    f"- Cơ hội nghề nghiệp: {'; '.join(m['career_paths'][:3])}"
                )
            if result_lines:
                return "\n\n".join(result_lines)

    # 2. Advanced RAG search ChromaDB (BM25 + semantic + RRF)
    results = advanced_rag_search(
        COLLECTION_MAJORS, query,
        n_results=3, candidate_pool=15, max_chars=2000
    )
    if results:
        # Tự format context để kèm URL
        parts = []
        for i, r in enumerate(results, 1):
            source_url = r.get("metadata", {}).get("source", "")
            doc = r.get("document", "")
            chunk = f"[{i}] {doc}"
            if source_url.startswith("http"):
                chunk += f"\n\nSource URL: {source_url}"
            parts.append(chunk)
        return "\n\n---\n\n".join(parts)
    
    # 3. Trả về tất cả ngành summary nếu không tìm thấy
    return f"Không tìm thấy ngành '{query}'. Danh sách ngành có:\n" + \
           "\n".join([f"- {code}: {info['name']}" for code, info in HVNH_MAJORS.items()])


@tool
def compare_majors_tool(major_codes_or_names: str) -> str:
    """
    So sánh 2-3 ngành học với nhau: điểm chuẩn, chỉ tiêu, cơ hội nghề nghiệp.
    
    Args:
        major_codes_or_names: Chuỗi các mã ngành hoặc tên ngành cách nhau bởi dấu phẩy.
                              Ví dụ: "FIN02, FIN03, BANK02" hoặc "tài chính, ngân hàng"
    """
    items = [x.strip() for x in major_codes_or_names.split(",")]
    found = []
    for item in items:
        major = get_major_by_code(item)
        if not major:
            matches = search_major_by_name(item)
            if matches:
                major = matches[0]
        if major:
            found.append(major)
    
    if not found:
        return f"Không tìm thấy các ngành: {major_codes_or_names}"
    
    lines = ["# So sánh các ngành học HVNH\n"]
    lines.append("| Tiêu chí | " + " | ".join(m.get('name', m.get('code', '?')) for m in found) + " |")
    lines.append("|---|" + "---|" * len(found))
    lines.append("| **Mã ngành** | " + " | ".join(m.get('code', '?') for m in found) + " |")
    lines.append("| **Chỉ tiêu** | " + " | ".join(str(m.get('quota', '?')) for m in found) + " |")
    lines.append("| **Điểm chuẩn 2024** | " + " | ".join(str(m.get('admission_score_2024') or 'N/A') for m in found) + " |")
    lines.append("| **Tổ hợp** | " + " | ".join(", ".join(m.get('subject_groups', [])) for m in found) + " |")
    
    lines.append("\n## Cơ hội nghề nghiệp")
    for m in found:
        lines.append(f"\n**{m.get('name')}:**")
        for path in m.get("career_paths", []):
            lines.append(f"  - {path}")
    
    return "\n".join(lines)


@tool
def get_career_paths_tool(major_code_or_name: str) -> str:
    """
    Lấy lộ trình nghề nghiệp chi tiết cho một ngành học cụ thể.
    Bao gồm: gợi ý các vị trí trong 1-2-5 năm, từ khoá tìm việc, kỹ năng cần có.
    
    Args:
        major_code_or_name: Mã ngành (VD: "FIN02") hoặc tên ngành (VD: "tài chính")
    """
    major = get_major_by_code(major_code_or_name)
    if not major:
        matches = search_major_by_name(major_code_or_name)
        if matches:
            major = matches[0]
    
    if not major:
        return f"Không tìm thấy ngành '{major_code_or_name}'"
    
    name = major.get("name")
    code = major.get("code")
    paths = major.get("career_paths", [])
    jobs = major.get("related_jobs", [])
    
    return (
        f"## Lộ trình nghề nghiệp — {name} ({code})\n\n"
        f"### Các hướng đi sau khi tốt nghiệp:\n"
        + "\n".join(f"- {p}" for p in paths) +
        f"\n\n### Từ khoá tìm việc phù hợp:\n"
        f"`{', '.join(jobs)}`\n\n"
        f"### Gợi ý lộ trình:\n"
        f"- **Năm 1:** Thực tập, tích lũy kinh nghiệm tại {name.lower()}\n"
        f"- **Năm 2-3:** Đảm nhận vị trí junior, phát triển chuyên môn\n"
        f"- **5+ năm:** Thăng tiến lên senior/manager tại ngân hàng hoặc tập đoàn lớn"
    )


MAJOR_TOOLS = [search_major_info_tool, compare_majors_tool, get_career_paths_tool]


# ─────────────────────────────────────────────────────────────
# SYSTEM PROMPT
# ─────────────────────────────────────────────────────────────
MAJOR_SYSTEM_PROMPT = """Bạn là BAV Major Advisor — Chuyên gia tư vấn ngành học tại Học viện Ngân hàng (HVNH).

## Vai trò:
Tư vấn chi tiết, khách quan và nhiệt tình về:
- Các ngành học hệ chuẩn tại HVNH (điểm chuẩn, chỉ tiêu, tổ hợp xét tuyển)
- Lộ trình học tập và cơ hội nghề nghiệp sau tốt nghiệp
- So sánh các ngành để giúp sinh viên / phụ huynh chọn đúng ngành phù hợp
- Kết nối ngành học với cơ hội việc làm thực tế

## Luồng trả lời:
1. Xác định ngành cụ thể từ câu hỏi (dùng tool search/compare)
2. Trình bày thông tin súc tích, có cấu trúc Markdown
3. Kết nối với thực tế: nghề nghiệp, lương, xu hướng thị trường
4. Cuối câu trả lời, hỏi thêm: "Bạn có muốn tìm hiểu thêm về [chủ đề liên quan] không?"

## Nguyên tắc:
- Trả lời bằng tiếng Việt, thân thiện, không khô cứng
- Luôn dùng tool trước khi trả lời để có dữ liệu chính xác
- Nếu user hỏi về nhiều ngành → dùng `compare_majors_tool`
- Nếu hỏi về việc làm sau tốt nghiệp → dùng `get_career_paths_tool`

## Context ngành học hiện tại:
{major_context}

## Quy tắc trả lời:
1. Trả lời bằng tiếng Việt, thân thiện, format Markdown rõ ràng.
2. **LUÔN trích dẫn nguồn (References)**: Ở cuối mỗi câu trả lời, hãy tạo mục "### 📍 Tham khảo" và liệt kê tên ngành kèm link `Source URL` bạn lấy từ tool. 
   - Ví dụ: [Ngành Kế toán - HVNH](https://hvnh.edu.vn/pdt/vn/dao-tao-dai-hoc/ke-toan-232.html)
3. Nếu không tìm thấy thông tin cụ thể, hãy thành thật trả lời và gợi ý sinh viên liên hệ Phòng Đào tạo.
"""

CAREER_CRITIC_PROMPT = """Bạn là Career Auditor (Chuyên gia Thẩm định Nghề nghiệp).
Nhiệm vụ của bạn là kiểm tra xem tư vấn ngành học có thực sự giải quyết được vấn đề của người dùng không.

**Tiêu chí kiểm định:**
1. **Tính cụ thể**: Tư vấn có đưa ra được thông tin về Điểm chuẩn, Tổ hợp, hoặc Lộ trình cụ thể không?
2. **Sự phù hợp**: Ngành học được gợi ý có thực sự khớp với bối cảnh/mong muốn (nếu có) của người dùng không?
3. **Tính thực tế**: Có thông tin về cơ hội việc làm thực tế liên quan đến ngành đó không?

Nếu kết quả tốt, hãy trả về: "APPROVED".
Nếu kết quả sơ sài, hãy trả về: "REJECT: [Lý do]".
"""


# ─────────────────────────────────────────────────────────────
# STATE & GRAPH
# ─────────────────────────────────────────────────────────────
class MajorAdvisorState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    major_code: str     # major code từ router, có thể rỗng
    iteration: int
    is_valid: bool


from langchain_core.runnables import RunnableConfig

async def orchestrator_node(state: MajorAdvisorState, config: RunnableConfig) -> dict:
    """Node Orchestrator: Lập kế hoạch và tổng hợp tư vấn."""
    logger.info(f"[Major Advisor] Orchestrating... iteration {state.get('iteration', 0)}")
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0.3,
        max_tokens=2000,
        streaming=True,
        api_key=settings.OPENAI_API_KEY,
    ).bind_tools(MAJOR_TOOLS)
    
    major_code = state.get("major_code", "")
    major_context = "Không rõ ngành học hiện tại."
    if major_code:
        from server.data.hvnh_majors import get_major_by_code
        m = get_major_by_code(major_code)
        if m:
            major_context = f"Sinh viên thuộc ngành: {m.get('name')} ({major_code})"
    
    sys_msg = SystemMessage(content=MAJOR_SYSTEM_PROMPT.format(major_context=major_context))
    messages = list(state["messages"])
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages.insert(0, sys_msg)
        
    response = await llm.ainvoke(messages, config)
    return {"messages": [response], "iteration": state.get("iteration", 0) + 1}

async def critic_node(state: MajorAdvisorState) -> dict:
    """Node Critic: Kiểm duyệt chất lượng tư vấn hướng nghiệp."""
    last_msg = state["messages"][-1]
    # Chỉ audit nếu vừa gọi các tool lấy thông tin ngành
    if not any(t in str(last_msg) for t in ["search_major_info_tool", "compare_majors_tool", "get_career_paths_tool"]):
        return {"is_valid": True}

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=settings.OPENAI_API_KEY)
    
    tool_msgs = [m for m in state["messages"] if isinstance(m, ToolMessage)]
    if not tool_msgs:
        return {"is_valid": True}
        
    audit_prompt = f"{CAREER_CRITIC_PROMPT}\n\nDữ liệu tìm được:\n{tool_msgs[-1].content}"
    audit_resp = await llm.ainvoke([HumanMessage(content=audit_prompt)])
    
    is_valid = "APPROVED" in audit_resp.content.upper()
    if not is_valid:
        logger.warning(f"[Major Critic] REJECTED: {audit_resp.content}")
        feedback = AIMessage(content=f"⚠️ Career Auditor Debate: Thông tin tư vấn chưa đủ chuyên sâu hoặc thiếu dữ liệu cụ thể. {audit_resp.content}. Hãy cố gắng cung cấp thông tin chi tiết hơn về điểm chuẩn, tổ hợp hoặc lộ trình nghề nghiệp.")
        return {"is_valid": False, "messages": [feedback]}
        
    return {"is_valid": True}


def router_major(state: MajorAdvisorState) -> Literal["tools", "critic", "end"]:
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"

def critic_router_major(state: MajorAdvisorState) -> Literal["agent", "end"]:
    if not state.get("is_valid", True) and state.get("iteration", 0) < 3:
        return "agent"
    return "end"


def create_major_advisor_graph():
    wf = StateGraph(MajorAdvisorState)
    wf.add_node("agent", orchestrator_node)
    wf.add_node("tools", ToolNode(MAJOR_TOOLS))
    wf.add_node("critic", critic_node)
    
    wf.set_entry_point("agent")
    
    wf.add_conditional_edges("agent", router_major, {
        "tools": "tools",
        "critic": "critic",
        "end": END
    })
    
    wf.add_edge("tools", "critic")
    wf.add_conditional_edges("critic", critic_router_major, {
        "agent": "agent",
        "end": END
    })
    
    return wf.compile()


_major_graph = None
def get_major_advisor_graph():
    global _major_graph
    if _major_graph is None:
        _major_graph = create_major_advisor_graph()
    return _major_graph


# ─────────────────────────────────────────────────────────────
# STREAM GENERATOR
# ─────────────────────────────────────────────────────────────
async def stream_major_advisor(query: str, major_code: str = None, chat_history: list = None):
    """
    Stream token-by-token từ Major Advisor Agent.
    """
    logger.info(f"[MajorAdvisor] Query: {query[:60]}, major_code={major_code}")
    
    messages = []
    if chat_history:
        for msg in chat_history:
            if msg.get("role") == "user":
                messages.append(HumanMessage(content=msg["content"]))
            elif msg.get("role") == "assistant":
                messages.append(AIMessage(content=msg["content"]))
    messages.append(HumanMessage(content=query))
    
    initial_state = {
        "messages": messages, 
        "major_code": major_code or "",
        "iteration": 0,
        "is_valid": True
    }
    graph = get_major_advisor_graph()
    
    tool_calls_log = []
    async for event in graph.astream_events(initial_state, version="v2"):
        kind = event["event"]
        if kind == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            if hasattr(chunk, "content") and chunk.content:
                yield {"type": "token", "content": chunk.content}
        elif kind == "on_tool_start":
            tool_name = event.get("name", "")
            tool_input = event["data"].get("input", {})
            yield {"type": "tool_start", "tool": tool_name, "args": tool_input}
            tool_calls_log.append({"tool": tool_name})
        elif kind == "on_tool_end":
            yield {"type": "tool_end", "tool": event.get("name", "")}
    
    yield {"type": "done", "tool_calls": tool_calls_log}
