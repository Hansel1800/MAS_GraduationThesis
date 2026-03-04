"""
Giao diện Chat - Agent Nghiên cứu Khoa học HVNH
Streamlit UI kết nối trực tiếp với FastAPI Backend
"""
import streamlit as st
import httpx

# =====================================================
# CẤU HÌNH TRANG
# =====================================================
st.set_page_config(
    page_title="HVNH - Trợ lý Nghiên cứu Khoa học",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_BASE = "http://localhost:8000/api/v1"

# =====================================================
# CSS TÙY CHỈNH
# =====================================================
st.markdown("""
<style>
    /* Toàn bộ trang */
    .stApp {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    }
    
    /* Header */
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem 2rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
    }
    .main-header h1 {
        color: white;
        font-size: 1.8rem;
        margin: 0;
        font-weight: 700;
    }
    .main-header p {
        color: rgba(255,255,255,0.85);
        margin: 0.3rem 0 0 0;
        font-size: 0.95rem;
    }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 {
        color: #a78bfa;
    }
    
    /* Chat messages */
    .stChatMessage {
        border-radius: 12px;
        margin-bottom: 0.5rem;
    }
    
    /* Agent info card */
    .agent-card {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(167, 139, 250, 0.3);
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
    .agent-card h4 {
        color: #a78bfa;
        margin: 0 0 0.5rem 0;
    }
    .agent-card p {
        color: rgba(255,255,255,0.7);
        font-size: 0.85rem;
        margin: 0.2rem 0;
    }
    
    /* Status badge */
    .status-badge {
        display: inline-block;
        padding: 0.2rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .status-online {
        background: rgba(34, 197, 94, 0.2);
        color: #22c55e;
        border: 1px solid rgba(34, 197, 94, 0.3);
    }

    /* Sources card */
    .sources-card {
        background: rgba(102, 126, 234, 0.1);
        border: 1px solid rgba(102, 126, 234, 0.3);
        border-radius: 8px;
        padding: 0.8rem 1rem;
        margin-top: 0.5rem;
        font-size: 0.82rem;
    }
    .sources-card h5 {
        color: #667eea;
        margin: 0 0 0.4rem 0;
        font-size: 0.85rem;
    }
    .sources-card ul {
        margin: 0;
        padding-left: 1.2rem;
    }
    .sources-card li {
        color: rgba(255,255,255,0.7);
        margin: 0.15rem 0;
    }
    .sources-card a {
        color: #a78bfa;
        text-decoration: none;
    }
    
    /* Tool badge */
    .tool-badge {
        display: inline-block;
        padding: 0.15rem 0.5rem;
        border-radius: 4px;
        font-size: 0.7rem;
        font-weight: 600;
        margin-right: 0.3rem;
        background: rgba(167, 139, 250, 0.15);
        color: #a78bfa;
        border: 1px solid rgba(167, 139, 250, 0.3);
    }
</style>
""", unsafe_allow_html=True)


# =====================================================
# SIDEBAR
# =====================================================
with st.sidebar:
    st.markdown("### 🎓 Học viện Ngân hàng")
    st.markdown("**Hệ thống Multi-Agent AI**")
    st.markdown("---")
    
    # Agent info
    st.markdown("### 🔬 Agent hiện tại")
    st.markdown("""
    <div class="agent-card">
        <h4>🔬 Nghiên cứu Khoa học</h4>
        <p>Hỗ trợ tìm kiếm tài liệu, paper và phương pháp nghiên cứu trong lĩnh vực Tài chính Ngân hàng</p>
        <br>
        <span class="status-badge status-online">● Online</span>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown("### 🛠️ Tools")
    st.markdown("""
    - 📚 `search_knowledge_base` — ChromaDB
    - 🌐 `search_web` — Internet (Tavily)
    - 📝 `summarize_document` — Tóm tắt
    """)
    
    st.markdown("---")
    st.markdown("### ⚙️ Khả năng")
    st.markdown("""
    - 📚 Tìm kiếm tài liệu nghiên cứu
    - 🌐 Tìm papers mới trên internet
    - 📝 Tóm tắt tài liệu dài
    - 💡 Tư vấn đề tài nghiên cứu
    - 📋 Hỗ trợ viết đề cương
    - 🔍 Giải thích khái niệm
    """)
    
    st.markdown("---")
    if st.button("🗑️ Xóa lịch sử chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.sources_map = {}
        st.rerun()
    
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; color: rgba(255,255,255,0.4); font-size:0.75rem;">
        Đồ án Tốt nghiệp 2026<br>
        Multi-Agent System v2.0
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# HELPER: Render sources
# =====================================================
def render_sources(sources: list[dict], tool_calls: list[dict]):
    """Hiển thị sources và tool calls dưới câu trả lời."""
    if not sources and not tool_calls:
        return
    
    html_parts = []
    
    # Tool badges
    if tool_calls:
        badges = ""
        for tc in tool_calls:
            badges += f'<span class="tool-badge">🔧 {tc.get("tool", "")}</span>'
        html_parts.append(f"<div style='margin-bottom: 0.4rem'>{badges}</div>")
    
    # Sources list
    if sources:
        items = ""
        for src in sources:
            title = src.get("title", "Nguồn không rõ")
            url = src.get("url", "")
            src_type = "📚" if src.get("type") == "knowledge_base" else "🌐"
            
            if url:
                items += f'<li>{src_type} <a href="{url}" target="_blank">{title}</a></li>'
            else:
                items += f'<li>{src_type} {title}</li>'
        
        html_parts.append(f"""
        <div class="sources-card">
            <h5>📎 Nguồn tham khảo</h5>
            <ul>{items}</ul>
        </div>
        """)
    
    st.markdown("".join(html_parts), unsafe_allow_html=True)


# =====================================================
# MAIN CONTENT
# =====================================================
# Header
st.markdown("""
<div class="main-header">
    <h1>🔬 Trợ lý Nghiên cứu Khoa học</h1>
    <p>Hỗ trợ sinh viên HVNH trong nghiên cứu khoa học — Tìm kiếm tài liệu, phương pháp nghiên cứu, tóm tắt papers</p>
</div>
""", unsafe_allow_html=True)

# Khởi tạo session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "sources_map" not in st.session_state:
    st.session_state.sources_map = {}  # msg_index → {sources, tool_calls}

# Hiển thị lịch sử chat
for i, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"], avatar="🧑‍🎓" if message["role"] == "user" else "🤖"):
        st.markdown(message["content"])
        # Hiển thị sources cho assistant messages
        if message["role"] == "assistant" and i in st.session_state.sources_map:
            meta = st.session_state.sources_map[i]
            render_sources(meta.get("sources", []), meta.get("tool_calls", []))

# Chat input
if prompt := st.chat_input("Hỏi về nghiên cứu khoa học... (VD: Tìm papers về Fintech ở Việt Nam)"):
    # Hiển thị tin nhắn user
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🧑‍🎓"):
        st.markdown(prompt)
    
    # Gọi API Backend
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("🔍 Đang tìm kiếm và phân tích..."):
            try:
                response = httpx.post(
                    f"{API_BASE}/agent/research/chat",
                    json={
                        "query": prompt,
                        "chat_history": st.session_state.messages[:-1]
                    },
                    timeout=120.0  # Tăng timeout vì agent có thể gọi nhiều tools
                )
                
                if response.status_code == 200:
                    data = response.json()
                    assistant_msg = data["response"]
                    sources = data.get("sources", [])
                    tool_calls = data.get("tool_calls", [])
                else:
                    assistant_msg = f"⚠️ Lỗi API: {response.status_code} - {response.text}"
                    sources = []
                    tool_calls = []
                    
            except httpx.ConnectError:
                assistant_msg = "⚠️ Không kết nối được Backend. Hãy chắc chắn server đang chạy:\n```\nuvicorn server.main:app --reload\n```"
                sources = []
                tool_calls = []
            except httpx.ReadTimeout:
                assistant_msg = "⚠️ Timeout — Agent đang xử lý quá lâu. Hãy thử câu hỏi ngắn hơn."
                sources = []
                tool_calls = []
            except Exception as e:
                assistant_msg = f"⚠️ Lỗi: {str(e)}"
                sources = []
                tool_calls = []
        
        st.markdown(assistant_msg)
        
        # Render sources
        render_sources(sources, tool_calls)
        
        # Lưu vào session state
        msg_index = len(st.session_state.messages)
        st.session_state.messages.append({"role": "assistant", "content": assistant_msg})
        if sources or tool_calls:
            st.session_state.sources_map[msg_index] = {
                "sources": sources,
                "tool_calls": tool_calls,
            }
