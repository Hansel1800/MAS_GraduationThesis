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
        
    # SQL stats
    with db_engine.connect() as conn:
        doc_count = conn.execute(text("SELECT count(*) FROM documents")).scalar()
        type_dist = pd.read_sql("SELECT doc_type, count(*) as count FROM documents GROUP BY doc_type", conn)
        recent_docs = pd.read_sql("SELECT title, doc_type, source_url, raw_file_path, processed_file_path, created_at, chunk_count FROM documents ORDER BY created_at DESC LIMIT 10", conn)
        
    return chroma_count, doc_count, type_dist, recent_docs

chroma_count, doc_count, type_dist, recent_docs = fetch_stats()

# --- METRICS & TABS ---
tab_ov, tab_vec, tab_file, tab_health = st.tabs(["📊 Tổng quan", "🔍 Vector Explorer", "📁 File Browser", "🛠️ Health Check"])

with tab_ov:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("Tổng văn bản (PostgreSQL)", doc_count)
    with c2:
        st.metric("Tổng Chunks (ChromaDB)", chroma_count)
    with c3:
        st.metric("Trung bình Chunks/Doc", round(chroma_count / doc_count, 1) if doc_count > 0 else 0)

    st.divider()
    col_left, col_right = st.columns([1, 1])
    with col_left:
        st.subheader("📁 Phân bổ theo loại tài liệu")
        if not type_dist.empty:
            fig = px.pie(type_dist, values='count', names='doc_type', hole=.4, color_discrete_sequence=px.colors.qualitative.Pastel)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Chưa có dữ liệu phân bổ")
    with col_right:
        st.subheader("🆕 Tài liệu mới nạp")
        st.dataframe(recent_docs, use_container_width=True, column_config={
            "source_url": st.column_config.LinkColumn("Original URL"),
            "raw_file_path": st.column_config.TextColumn("Raw Path"),
            "processed_file_path": st.column_config.TextColumn("Clean Path")
        })

with tab_vec:
    st.subheader("🕵️ Duyệt dữ liệu Vector (Top 50)")
    try:
        col = chroma_client.get_collection(collection_name)
        # Fetch actual data (Chroma doesn't support easy "get last 50", so we get 50 items)
        data = col.get(limit=50, include=["documents", "metadatas"])
        
        if data["ids"]:
            df_vec = pd.DataFrame({
                "ID": data["ids"],
                "Source": [m.get("source", "N/A") for m in data["metadatas"]],
                "Type": [m.get("doc_type", "N/A") for m in data["metadatas"]],
                "Content Preview": [d[:100] + "..." for d in data["documents"]]
            })
            
            # Filters
            search_vec = st.text_input("Lọc theo URL hoặc Nội dung:", "")
            if search_vec:
                df_vec = df_vec[df_vec.apply(lambda r: search_vec.lower() in str(r).lower(), axis=1)]
            
            st.dataframe(df_vec, use_container_width=True)
            
            # Detail view
            selected_id = st.selectbox("Chọn ID để xem chi tiết:", df_vec["ID"].tolist() if not df_vec.empty else [])
            if selected_id:
                idx = data["ids"].index(selected_id)
                st.markdown("---")
                st.markdown(f"### Chi tiết Chunk: `{selected_id}`")
                st.json(data["metadatas"][idx])
                st.markdown("**Nội dung Markdown:**")
                st.info(data["documents"][idx])
        else:
            st.warning("Collection trống hoặc không tìm thấy chunks.")
    except Exception as e:
        st.error(f"Lỗi khi truy xuất ChromaDB: {e}")

with tab_file:
    st.subheader("📂 Duyệt dữ liệu thô & Đã xử lý")
    
    col1, col2 = st.columns(2)
    with col1:
        agent_choice = st.selectbox("Chọn Agent:", ["regulation", "job", "major"])
    with col2:
        cat_choice = st.selectbox("Loại dữ liệu:", ["raw", "processed"])
    
    files = list_files(agent_choice, cat_choice)
    
    if files:
        df_files = pd.DataFrame(files)
        df_files = df_files[["name", "size", "mtime"]]
        st.dataframe(df_files, use_container_width=True)
        
        selected_file = st.selectbox("Chọn file để xem nội dung:", df_files["name"].tolist())
        if selected_file:
            file_path = os.path.join("storage/data", agent_choice, cat_choice, selected_file)
            st.markdown(f"**Path:** `{file_path}`")
            
            if selected_file.endswith(".md") or selected_file.endswith(".html"):
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    if selected_file.endswith(".md"):
                        st.markdown(content)
                    else:
                        st.code(content[:2000] + "...", language="html")
                except:
                    st.error("Không thể đọc file text này.")
            else:
                st.info("File binary (PDF/DOCX), vui lòng kiểm tra trực tiếp trong thư mục storage.")
    else:
        st.info("Chưa có file nào được lưu trữ cho mục này.")

with tab_health:
    st.subheader("💓 Trạng thái hệ thống")
    
    # 1. ChromaDB
    try:
        chroma_client.heartbeat()
        st.success("✅ ChromaDB: Kết nối ổn định")
    except:
        st.error("❌ ChromaDB: Không thể kết nối")
        
    # 2. PostgreSQL
    try:
        with db_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        st.success("✅ PostgreSQL: Kết nối ổn định")
    except:
        st.error("❌ PostgreSQL: Không thể kết nối")
    
    # 3. Backend API
    try:
        import httpx
        resp = httpx.get("http://localhost:8000/health", timeout=2.0)
        if resp.status_code == 200:
            st.success("✅ Backend API: Hoạt động")
        else:
            st.warning(f"⚠️ Backend API: Trả về {resp.status_code}")
    except:
        st.info("ℹ️ Backend API: Chờ kết nối (Có thể server chưa chạy)")

# --- SEARCH TEST ---
st.divider()
st.subheader("🔍 Retrieval Test (BM25 + Semantic)")
search_query = st.text_input("Thử nghiệm truy vấn:", placeholder="Ví dụ: Chuẩn đầu ra ngoại ngữ là gì?")

if search_query:
    try:
        # Use our advanced RAG search if possible, else fallback to simple query
        col = chroma_client.get_collection(collection_name)
        results = col.query(
            query_texts=[search_query],
            n_results=5,
            include=["documents", "metadatas", "distances"]
        )
        
        for i in range(len(results["ids"][0])):
            with st.expander(f"Chunk {i+1} - {results['metadatas'][0][i].get('title', 'N/A')} (Dist: {round(results['distances'][0][i], 4)})"):
                st.markdown(results["documents"][0][i])
                st.caption(f"Source: {results['metadatas'][0][i].get('source')}")
    except Exception as e:
        st.error(f"Lỗi tìm kiếm: {e}")

# Footer
st.divider()
st.markdown(f"**Last Sync:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
