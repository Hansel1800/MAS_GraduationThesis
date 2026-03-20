import streamlit as st
import pandas as pd
import chromadb
import sys
import os
from sqlalchemy import create_engine, text
import plotly.express as px
from datetime import datetime

# Add project root to path
sys.path.append(os.getcwd())

from server.core.config import settings
from server.services.data_persistence import list_files

# Page config
st.set_page_config(
    page_title="HVNH - Data Monitoring Dashboard",
    page_icon="📊",
    layout="wide"
)

# --- CONNECTIONS ---
@st.cache_resource
def get_chroma_client():
    return chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)

@st.cache_resource
def get_db_engine():
    return create_engine(settings.DATABASE_URL)

chroma_client = get_chroma_client()
db_engine = get_db_engine()

# --- CSS ---
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 1.5rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        padding: 1rem;
        border-radius: 8px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header"><h1>📊 HVNH - Giám sát Dữ liệu</h1><p>Theo dõi chất lượng trích xuất, số lượng chunks và trạng thái nạp dữ liệu</p></div>', unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.image("https://hvnh.edu.vn/pdt/vn/home.html", width=100) # Placeholder or actual logo if possible
    st.title("⚙️ Cấu hình")
    collection_name = st.selectbox("Collection", ["hvnh_knowledge_base", "job_descriptions", "major_curriculum"], index=0)
    st.divider()
    if st.button("🔄 Làm mới dữ liệu"):
        st.cache_resource.clear()
        st.rerun()

# --- FETCH DATA ---
def fetch_stats():
    # Chroma stats
    try:
        col = chroma_client.get_collection(collection_name)
        chroma_count = col.count()
    except:
        chroma_count = 0
        
    # --- FETCH DATA ---
def fetch_stats():
    # Chroma stats
    try:
        col = chroma_client.get_collection(collection_name)
        chroma_count = col.count()
    except:
        chroma_count = 0
        
    # SQL stats
    with db_engine.connect() as conn:
        doc_count = conn.execute(text("SELECT count(*) FROM documents")).scalar() or 0
        type_dist = pd.read_sql("SELECT doc_type, count(*) as count FROM documents GROUP BY doc_type", conn)
        recent_docs = pd.read_sql("SELECT title, doc_type, source_url, created_at, chunk_count FROM documents ORDER BY created_at DESC LIMIT 10", conn)
        
        # Usage (Agent Performance)
        usage_data = pd.read_sql("SELECT * FROM usage_events ORDER BY created_at DESC", conn)
        
    return chroma_count, doc_count, type_dist, recent_docs, usage_data

chroma_count, doc_count, type_dist, recent_docs, usage_data = fetch_stats()

# --- METRICS & TABS ---
tab_ov, tab_vec, tab_cost, tab_file, tab_health = st.tabs([
    "📊 Hiệu năng Hệ thống", "🔍 Vector Explorer", "💰 Chi phí & Token", "📁 File Browser", "🛠️ Health Check"
])

with tab_ov:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Tổng văn bản nạp", doc_count)
    with c2:
        st.metric("Tổng Chunks (Vector)", chroma_count)
    with c3:
        st.metric("Tổng lượt Request Agent", len(usage_data))

    st.divider()
    col_left, col_right = st.columns([1, 1])
    with col_left:
        st.subheader("📁 Phân bổ Tri thức")
        if not type_dist.empty:
            fig = px.pie(type_dist, values='count', names='doc_type', hole=.4, color_discrete_sequence=px.colors.qualitative.Safe)
            st.plotly_chart(fig, use_container_width=True)
    with col_right:
        st.subheader("🆕 Hoạt động nạp dữ liệu gần đây")
        st.dataframe(recent_docs, use_container_width=True)

with tab_vec:
    st.subheader("🕵️ Duyệt dữ liệu Vector (Top 50)")
    try:
        col = chroma_client.get_collection(collection_name)
        data = col.get(limit=50, include=["documents", "metadatas"])
        if data["ids"]:
            df_vec = pd.DataFrame({
                "ID": data["ids"],
                "Source": [m.get("source", "N/A") for m in data["metadatas"]],
                "Type": [m.get("doc_type", "N/A") for m in data["metadatas"]],
                "Content Preview": [d[:100] + "..." for d in data["documents"]]
            })
            st.dataframe(df_vec, use_container_width=True)
        else:
            st.warning("Collection trống.")
    except Exception as e:
        st.error(f"Lỗi ChromaDB: {e}")

with tab_cost:
    st.subheader("💰 Phân tích Chi phí & Token sử dụng")
    if not usage_data.empty:
        usage_data['created_at'] = pd.to_datetime(usage_data['created_at'])
        
        # Stats By Agent
        st.markdown("### 🤖 Hiệu năng theo từng Agent")
        agent_stats = usage_data.groupby("event_type").agg({
            "tokens_used": "sum",
            "cost_usd": "sum",
            "latency_ms": "mean"
        }).reset_index()
        agent_stats.columns = ["Agent Type", "Total Tokens", "Total Cost ($)", "Avg Latency (ms)"]
        st.dataframe(agent_stats, use_container_width=True)
        
        c1, c2, c3 = st.columns(3)
        total_tokens = usage_data['tokens_used'].sum()
        total_cost = usage_data['cost_usd'].sum() or (total_tokens * 0.00001)
        
        with c1:
            st.metric("Tổng Tokens tiêu thụ", f"{total_tokens:,}")
        with c2:
            st.metric("Tổng chi phí ước tính", f"${total_cost:.4f}")
        with c3:
            st.metric("Độ trễ trung bình", f"{int(usage_data['latency_ms'].mean())} ms")
            
        st.divider()
        # Chart
        fig_cost = px.area(usage_data.sort_values('created_at'), x='created_at', y='tokens_used', color='event_type', title="Lưu lượng Token theo thời gian")
        st.plotly_chart(fig_cost, use_container_width=True)
    else:
        st.info("Chưa có dữ liệu sử dụng Agent để phân tích.")

with tab_file:
    st.subheader("📂 Duyệt file hệ thống")
    files = list_files("regulation", "processed")
    if files:
        st.dataframe(pd.DataFrame(files)[["name", "size", "mtime"]], use_container_width=True)
    else:
        st.info("Thư mục trống.")

with tab_health:
    st.subheader("💓 Sức khỏe dịch vụ")
    c1, c2 = st.columns(2)
    with c1:
        try:
            chroma_client.heartbeat()
            st.success("✅ ChromaDB: Online")
        except: st.error("❌ ChromaDB: Offline")
        try:
            with db_engine.connect() as conn: conn.execute(text("SELECT 1"))
            st.success("✅ PostgreSQL: Online")
        except: st.error("❌ PostgreSQL: Offline")
    with c2:
        try:
            import httpx
            resp = httpx.get("http://localhost:8000/health", timeout=2.0)
            st.success("✅ Backend API: Active") if resp.status_code == 200 else st.error("❌ Backend Error")
        except: st.info("ℹ️ Backend: Unreachable")

st.divider()
st.markdown(f"**Trạng thái:** Sẵn sàng | **Thời gian:** {datetime.now().strftime('%H:%M:%S')} | **Chế độ:** Giám sát Agent")
