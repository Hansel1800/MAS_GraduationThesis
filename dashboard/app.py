"""
HVNH Multi-Agent Analytics Dashboard
Streamlit dashboard lấy dữ liệu từ FastAPI admin endpoints.

Chạy: streamlit run dashboard/app.py --server.port 8501
"""
import streamlit as st
import httpx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# =====================================================
# CẤU HÌNH
# =====================================================
st.set_page_config(
    page_title="HVNH — Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = "http://localhost:8000/api/v1"

# =====================================================
# CSS
# =====================================================
st.markdown("""
<style>
    /* Dark gradient background */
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
    .main-header h1 { color: white; font-size: 1.8rem; margin: 0; font-weight: 700; }
    .main-header p  { color: rgba(255,255,255,0.85); margin: 0.3rem 0 0 0; font-size: 0.95rem; }

    /* KPI cards */
    .kpi-card {
        background: rgba(255,255,255,0.06);
        border: 1px solid rgba(167, 139, 250, 0.25);
        border-radius: 14px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
    .kpi-card h2 { color: #a78bfa; margin: 0; font-size: 2rem; }
    .kpi-card p  { color: rgba(255,255,255,0.7); margin: 0.3rem 0 0 0; font-size: 0.85rem; }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    [data-testid="stSidebar"] .stMarkdown h2,
    [data-testid="stSidebar"] .stMarkdown h3 { color: #a78bfa; }

    /* Service badge */
    .svc-online  { color: #22c55e; }
    .svc-warning { color: #f59e0b; }
    .svc-down    { color: #ef4444; }
</style>
""", unsafe_allow_html=True)


# =====================================================
# HELPERS
# =====================================================
@st.cache_data(ttl=30)
def api_get(path: str):
    """GET từ FastAPI, cache 30 giây."""
    try:
        resp = httpx.get(f"{API_BASE}{path}", timeout=5.0)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def api_post(path: str):
    """POST trigger."""
    try:
        resp = httpx.post(f"{API_BASE}{path}", timeout=30.0)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        return {"error": str(e)}
    return None


def kpi_card(label: str, value, icon: str = ""):
    st.markdown(f"""
    <div class="kpi-card">
        <h2>{icon} {value}</h2>
        <p>{label}</p>
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# SIDEBAR
# =====================================================
with st.sidebar:
    st.markdown("### 📊 HVNH Analytics")
    st.markdown("**Multi-Agent Dashboard**")
    st.markdown("---")
    st.markdown(f"🕐 {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}")
    st.markdown("---")

    if st.button("🔄 Làm mới dữ liệu", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("### 🔗 Links")
    st.markdown("""
    - 📋 [Swagger API](http://localhost:8000/api/v1/docs)
    - 💬 [Chat UI](http://localhost:3000)
    - 🗄️ [MinIO Console](http://localhost:9006)
    """)

    st.markdown("---")
    st.markdown("""
    <div style="text-align:center; color: rgba(255,255,255,0.4); font-size:0.75rem;">
        Đồ án Tốt nghiệp 2026<br>
        Multi-Agent System v2.0
    </div>
    """, unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================
st.markdown("""
<div class="main-header">
    <h1>📊 HVNH Multi-Agent Analytics</h1>
    <p>Bảng điều khiển giám sát hệ thống Multi-Agent — Người dùng, Agents, Data Pipeline, Sức khỏe dịch vụ</p>
</div>
""", unsafe_allow_html=True)


# =====================================================
# TABS
# =====================================================
tab_overview, tab_agents, tab_data, tab_health = st.tabs([
    "📊 Tổng quan", "🤖 Agent Performance", "📚 Data Pipeline", "💓 Service Health"
])


# ─── TAB 1: TỔNG QUAN ────────────────────────────────
with tab_overview:
    overview = api_get("/admin/overview")

    if overview:
        users = overview.get("users", {})
        convs = overview.get("conversations", {})

        # KPI row
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            kpi_card("Tổng người dùng", users.get("total", 0), "👥")
        with c2:
            kpi_card("Sinh viên", users.get("students", 0), "🎓")
        with c3:
            kpi_card("Tổng hội thoại", convs.get("total", 0), "💬")
        with c4:
            kpi_card("Tin nhắn hôm nay", convs.get("messages_today", 0), "📩")

        st.markdown("---")

        col_left, col_right = st.columns([1, 1])

        with col_left:
            st.subheader("📈 Xu hướng tin nhắn 7 ngày")
            trend = overview.get("weekly_trend", [])
            if trend:
                df_trend = pd.DataFrame(trend)
                fig = px.area(
                    df_trend, x="date", y="messages",
                    color_discrete_sequence=["#667eea"],
                    template="plotly_dark",
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis_title="", yaxis_title="Tin nhắn",
                    margin=dict(l=20, r=20, t=10, b=10),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Chưa có dữ liệu tin nhắn.")

        with col_right:
            st.subheader("🥧 Phân bổ Agent")
            dist = overview.get("agent_distribution", [])
            if dist:
                df_dist = pd.DataFrame(dist)
                fig = px.pie(
                    df_dist, values="conversations", names="name",
                    hole=0.45,
                    color_discrete_sequence=px.colors.qualitative.Pastel,
                    template="plotly_dark",
                )
                fig.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(font=dict(size=10)),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("Chưa có dữ liệu agent.")
    else:
        st.error("⚠️ Không kết nối được Backend API. Hãy chắc chắn server đang chạy trên port 8000.")


# ─── TAB 2: AGENT PERFORMANCE ─────────────────────────
with tab_agents:
    agents_data = api_get("/admin/agents/stats")

    if agents_data:
        agents = agents_data.get("agents", [])
        if agents:
            st.subheader("🤖 Hiệu năng từng Agent")

            # Summary KPIs
            total_calls = sum(a.get("calls", 0) for a in agents)
            avg_lat = (
                int(sum(a.get("avg_latency", 0) for a in agents) / len(agents))
                if agents else 0
            )
            total_tokens = sum(a.get("tokens_today", 0) for a in agents)
            total_cost = sum(a.get("cost_today", 0) for a in agents)

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                kpi_card("API Calls", total_calls, "📞")
            with c2:
                kpi_card("Avg Latency", f"{avg_lat} ms", "⚡")
            with c3:
                kpi_card("Tokens hôm nay", f"{total_tokens:,}", "🔤")
            with c4:
                kpi_card("Chi phí hôm nay", f"${total_cost:.4f}", "💰")

            st.markdown("---")

            # Agents table
            df_agents = pd.DataFrame(agents)
            cols_show = ["name", "status", "model", "calls", "avg_latency", "tokens_today", "cost_today", "messages_today"]
            cols_exist = [c for c in cols_show if c in df_agents.columns]
            st.dataframe(
                df_agents[cols_exist],
                use_container_width=True,
                column_config={
                    "name": st.column_config.TextColumn("Agent"),
                    "status": st.column_config.TextColumn("Trạng thái"),
                    "model": st.column_config.TextColumn("Model"),
                    "calls": st.column_config.NumberColumn("Calls"),
                    "avg_latency": st.column_config.NumberColumn("Latency (ms)"),
                    "tokens_today": st.column_config.NumberColumn("Tokens"),
                    "cost_today": st.column_config.NumberColumn("Cost ($)", format="%.6f"),
                    "messages_today": st.column_config.NumberColumn("Messages"),
                },
            )

            # Calls bar chart
            st.markdown("---")
            if total_calls > 0:
                st.subheader("📊 Số lượt gọi theo Agent")
                fig_calls = px.bar(
                    df_agents, x="name", y="calls",
                    color="name",
                    color_discrete_sequence=px.colors.qualitative.Pastel,
                    template="plotly_dark",
                )
                fig_calls.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    showlegend=False,
                    xaxis_title="", yaxis_title="Calls",
                    margin=dict(l=20, r=20, t=10, b=10),
                )
                st.plotly_chart(fig_calls, use_container_width=True)
        else:
            st.info("Chưa có agent nào trong hệ thống.")
    else:
        st.error("⚠️ Không lấy được dữ liệu Agent.")


# ─── TAB 3: DATA PIPELINE ─────────────────────────────
with tab_data:
    st.subheader("📚 ChromaDB Collections")

    chroma_data = api_get("/admin/data/chromadb-stats")

    if chroma_data:
        stats = chroma_data.get("stats", [])
        total_docs = chroma_data.get("total_documents", 0)

        kpi_card("Tổng documents trong ChromaDB", f"{total_docs:,}", "📄")
        st.markdown("")

        if stats:
            df_stats = pd.DataFrame(stats)

            # Color by status
            st.dataframe(
                df_stats,
                use_container_width=True,
                column_config={
                    "collection": st.column_config.TextColumn("Collection"),
                    "label": st.column_config.TextColumn("Loại dữ liệu"),
                    "documents": st.column_config.NumberColumn("Documents"),
                    "status": st.column_config.TextColumn("Status"),
                },
            )

            # Bar chart
            fig_chroma = px.bar(
                df_stats, x="label", y="documents",
                color="status",
                color_discrete_map={"ok": "#22c55e", "empty": "#f59e0b"},
                template="plotly_dark",
            )
            fig_chroma.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="", yaxis_title="Documents",
                margin=dict(l=20, r=20, t=10, b=10),
            )
            st.plotly_chart(fig_chroma, use_container_width=True)

        st.markdown("---")
        st.subheader("🔄 Data Ingest Triggers")
        st.markdown("Bấm nút bên dưới để nạp/reset dữ liệu mẫu vào ChromaDB.")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("📅 Nạp Sự kiện mẫu", use_container_width=True):
                with st.spinner("Đang nạp sự kiện..."):
                    result = api_post("/admin/data/ingest-events")
                if result and "error" not in result:
                    st.success(f"✅ Nạp xong! Thành công: {result.get('success', 0)}, Lỗi: {result.get('failed', 0)}")
                    st.cache_data.clear()
                else:
                    st.error(f"❌ Lỗi: {result}")

        with c2:
            if st.button("🎓 Nạp Học bổng mẫu", use_container_width=True):
                with st.spinner("Đang nạp học bổng..."):
                    result = api_post("/admin/data/ingest-scholarships")
                if result and "error" not in result:
                    st.success(f"✅ Nạp xong! Thành công: {result.get('success', 0)}, Lỗi: {result.get('failed', 0)}")
                    st.cache_data.clear()
                else:
                    st.error(f"❌ Lỗi: {result}")
    else:
        st.error("⚠️ Không kết nối được ChromaDB API.")


# ─── TAB 4: SERVICE HEALTH ────────────────────────────
with tab_health:
    st.subheader("💓 Sức khỏe Dịch vụ")

    health_data = api_get("/admin/overview/service-health")

    if health_data:
        services = health_data.get("services", [])

        for svc in services:
            name = svc.get("name", "Unknown")
            status = svc.get("status", "unknown")
            latency = svc.get("latency_ms")

            if status == "online":
                icon = "✅"
                css_class = "svc-online"
            elif status == "warning":
                icon = "⚠️"
                css_class = "svc-warning"
            else:
                icon = "❌"
                css_class = "svc-down"

            latency_text = f" — {latency}ms" if latency else ""
            st.markdown(
                f'<span class="{css_class}">{icon} **{name}**: {status.upper()}{latency_text}</span>',
                unsafe_allow_html=True,
            )

        st.markdown(f"\n🕐 Checked at: `{health_data.get('checked_at', 'N/A')}`")

        # Backend API health (direct check)
        st.markdown("---")
        st.subheader("🌐 Backend API")
        try:
            resp = httpx.get("http://localhost:8000/health", timeout=2.0)
            if resp.status_code == 200:
                st.success("✅ FastAPI Backend: Online")
            else:
                st.warning(f"⚠️ Backend responded with {resp.status_code}")
        except Exception:
            st.error("❌ Backend API: Unreachable")
    else:
        st.error("⚠️ Không lấy được dữ liệu service health.")


# =====================================================
# FOOTER
# =====================================================
st.markdown("---")
st.markdown(
    f"**Trạng thái:** Sẵn sàng | **Cập nhật:** {datetime.now().strftime('%H:%M:%S %d/%m/%Y')} | **Chế độ:** Analytics Dashboard"
)
