"""
HVNH — Data Monitor Dashboard v2.1 (Light Theme)
"""
import streamlit as st
import pandas as pd
import chromadb
import httpx
import sys, os
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from server.core.config import settings

st.set_page_config(
    page_title="HVNH — Vector DB Monitor",
    page_icon="🧠",
    layout="wide",
)

# ── Light Theme CSS ───────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Nền tổng thể trắng */
    .stApp { background-color: #f8fafc; }

    /* Header gradient xanh nhạt */
    .dashboard-header {
        background: linear-gradient(135deg, #1d4ed8 0%, #3b82f6 50%, #60a5fa 100%);
        padding: 1.5rem 2rem;
        border-radius: 16px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(59,130,246,0.3);
    }
    .dashboard-header h1 { margin:0; font-size:2rem; font-weight:800; }
    .dashboard-header p  { margin:4px 0 0; opacity:0.85; font-size:14px; }

    /* Metric cards */
    div[data-testid="stMetric"] {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1rem 1.5rem;
        box-shadow: 0 1px 8px rgba(0,0,0,0.06);
    }
    div[data-testid="stMetricValue"] { color: #1d4ed8; font-weight: 800; }
    div[data-testid="stMetricLabel"] { color: #64748b; font-size: 13px; }

    /* Collection cards */
    .col-card {
        background: white;
        border: 1.5px solid #e2e8f0;
        border-radius: 14px;
        padding: 18px;
        margin: 6px 0;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        transition: box-shadow 0.2s;
    }
    .col-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,0.1); }
    .col-card-title { font-size: 17px; font-weight: 700; margin-bottom: 4px; }
    .col-card-agent { font-size: 12px; color: #94a3b8; margin-bottom: 10px; }
    .col-card-count { font-size: 38px; font-weight: 900; color: #1e293b; line-height: 1; }
    .col-card-label { font-size: 11px; color: #94a3b8; margin-top: 2px; }
    .badge-ok    { background:#dcfce7; color:#16a34a; padding:3px 10px;
                   border-radius:20px; font-size:11px; font-weight:600;
                   display:inline-block; margin-top:8px; }
    .badge-empty { background:#fee2e2; color:#dc2626; padding:3px 10px;
                   border-radius:20px; font-size:11px; font-weight:600;
                   display:inline-block; margin-top:8px; }

    /* Chunk cards */
    .chunk-box {
        background: #f1f5f9;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #3b82f6;
        border-radius: 8px;
        padding: 12px 16px;
        margin: 8px 0;
        font-size: 13px;
        color: #1e293b;
    }

    /* Search result cards */
    .result-card {
        background: white;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 16px;
        margin: 8px 0;
        box-shadow: 0 1px 6px rgba(0,0,0,0.05);
    }
    .result-rank  { font-size: 22px; font-weight: 800; color: #1d4ed8; }
    .result-file  { font-size: 14px; font-weight: 600; color: #1e293b; }
    .result-score { font-size: 12px; color: #64748b; }
    .result-body  { color: #374151; font-size: 13px; line-height: 1.6;
                    margin-top: 8px; white-space: pre-wrap; }

    /* Tab bar */
    .stTabs [data-baseweb="tab-list"] {
        background: white;
        border-radius: 10px;
        padding: 4px;
        border: 1px solid #e2e8f0;
    }
    .stTabs [data-baseweb="tab"] { border-radius: 8px; }

    /* Buttons */
    .stButton > button {
        background: #1d4ed8;
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    .stButton > button:hover { background: #1e40af; }

    /* Sidebar */
    section[data-testid="stSidebar"] { background: #f1f5f9; }

    /* Expander */
    div[data-testid="stExpander"] {
        background: white;
        border: 1px solid #e2e8f0 !important;
        border-radius: 10px;
    }

    /* Dataframe */
    .stDataFrame { border: 1px solid #e2e8f0; border-radius: 10px; }

    /* Divider */
    hr { border-color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)

API_BASE = "http://localhost:8000/api/v1"

COLLECTIONS = {
    "it_knowledge_base":   {"label": "📚 Tài liệu CNTT",  "agent": "IT Study",    "color": "#6366f1"},
    "academic_sources":    {"label": "⚖️ Nguồn đạo văn",  "agent": "Plagiarism",  "color": "#f59e0b"},
    "hvnh_knowledge_base": {"label": "📋 Quy chế HVNH",   "agent": "Regulation",  "color": "#10b981"},
    "hvnh_events":         {"label": "🗓️ Sự kiện",         "agent": "Event",       "color": "#3b82f6"},
    "hvnh_scholarships":   {"label": "🎓 Học bổng",        "agent": "Scholarship", "color": "#ec4899"},
    "job_jd_cache":        {"label": "💼 JD Tuyển dụng",   "agent": "Job",         "color": "#f97316"},
    "nghien_cuu_khoa_hoc": {"label": "🔬 Nghiên cứu KH",  "agent": "Research",    "color": "#8b5cf6"},
}

@st.cache_resource
def get_chroma():
    return chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)

@st.cache_data(ttl=15)
def get_all_stats():
    try:
        resp = httpx.get(f"{API_BASE}/pipeline/collections", timeout=5)
        if resp.status_code == 200:
            return resp.json().get("collections", [])
    except Exception:
        pass
    client = get_chroma()
    results = []
    for name, info in COLLECTIONS.items():
        try:
            col   = client.get_collection(name)
            count = col.count()
            results.append({"name": name, "label": info["label"],
                            "agent": info["agent"], "document_count": count})
        except Exception:
            results.append({"name": name, "label": info["label"],
                            "agent": info["agent"], "document_count": 0})
    return results

@st.cache_data(ttl=15)
def peek_collection(name: str, limit: int = 20, offset: int = 0):
    try:
        client = get_chroma()
        col    = client.get_collection(name)
        total  = col.count()
        if total == 0:
            return None, 0
        data = col.get(
            limit=min(limit, total),
            offset=min(offset, max(0, total - 1)),
            include=["documents", "metadatas"],
        )
        return data, total
    except Exception:
        return None, 0

@st.cache_data(ttl=15)
def search_collection(name: str, query: str, n: int = 5):
    try:
        resp = httpx.get(
            f"{API_BASE}/pipeline/search/{name}",
            params={"q": query, "n": n}, timeout=15,
        )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None

# ━━━━━━━━━━━━━━━━━━━━━━━ HEADER ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
st.markdown("""
<div class="dashboard-header">
    <h1>🧠 HVNH — Vector DB Monitor</h1>
    <p>Theo dõi dữ liệu đã index vào ChromaDB · Hệ thống Multi-Agent v6.0</p>
</div>
""", unsafe_allow_html=True)

col_r1, col_r2 = st.columns([5, 1])
with col_r2:
    if st.button("🔄 Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

# ━━━━━━━━━━━━━━━━━━━━━━━ TABS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
tab_ov, tab_browse, tab_search, tab_health = st.tabs([
    "📊 Tổng quan Collections",
    "🔍 Browse Chunks",
    "🔎 Semantic Search",
    "💓 Health Check",
])

# ──────────────────────────────────────────────────────────
# TAB 1 — TỔNG QUAN
# ──────────────────────────────────────────────────────────
with tab_ov:
    stats = get_all_stats()
    total_chunks = sum(s.get("document_count", 0) for s in stats)
    active_cols  = sum(1 for s in stats if s.get("document_count", 0) > 0)

    m1, m2, m3 = st.columns(3)
    m1.metric("🧩 Tổng số Chunks", f"{total_chunks:,}")
    m2.metric("✅ Collections có dữ liệu", f"{active_cols} / {len(stats)}")
    m3.metric("🕐 Cập nhật lúc", datetime.now().strftime("%H:%M:%S"))

    st.divider()
    st.markdown("### 📦 Chi tiết từng Collection")

    cols = st.columns(3)
    for idx, s in enumerate(stats):
        name  = s.get("name", "")
        count = s.get("document_count", 0)
        info  = COLLECTIONS.get(name, {})
        label = info.get("label", name)
        agent = info.get("agent", s.get("agent", ""))
        color = info.get("color", "#3b82f6")

        with cols[idx % 3]:
            badge_cls  = "badge-ok"    if count > 0 else "badge-empty"
            badge_text = "✅ Có dữ liệu" if count > 0 else "⚠️ Chưa có dữ liệu"
            st.markdown(f"""
            <div class="col-card" style="border-top: 4px solid {color};">
                <div class="col-card-title" style="color:{color};">{label}</div>
                <div class="col-card-agent">Agent: {agent}</div>
                <div class="col-card-count">{count:,}</div>
                <div class="col-card-label">chunks đã index</div>
                <span class="{badge_cls}">{badge_text}</span>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    st.markdown("### 📋 Bảng tổng hợp")
    df = pd.DataFrame([{
        "Label":      COLLECTIONS.get(s.get("name",""),{}).get("label", s.get("label","")),
        "Collection": s.get("name",""),
        "Agent":      s.get("agent",""),
        "Chunks":     s.get("document_count", 0),
        "Trạng thái": "✅ Có dữ liệu" if s.get("document_count",0) > 0 else "⚠️ Trống",
    } for s in stats])
    st.dataframe(df, use_container_width=True, hide_index=True)

# ──────────────────────────────────────────────────────────
# TAB 2 — BROWSE CHUNKS
# ──────────────────────────────────────────────────────────
with tab_browse:
    st.markdown("### 🔍 Duyệt nội dung chunks đã index")

    all_names = [s["name"] for s in get_all_stats() if s.get("document_count",0) > 0]
    if not all_names:
        all_names = list(COLLECTIONS.keys())

    col_a, col_b = st.columns([3, 1])
    with col_a:
        sel_col = st.selectbox(
            "Chọn Collection",
            all_names,
            format_func=lambda n: COLLECTIONS.get(n,{}).get("label", n)
        )
    with col_b:
        limit = st.number_input("Số chunks", min_value=5, max_value=100, value=15, step=5)

    data, total = peek_collection(sel_col, limit=limit)

    if data and data.get("documents"):
        docs  = data["documents"]
        metas = data["metadatas"]

        # Thống kê môn học
        subjects = sorted(set(m.get("subject","") for m in metas if m.get("subject","")))

        col_stat1, col_stat2, col_stat3 = st.columns(3)
        col_stat1.metric("Tổng chunks", f"{total:,}")
        col_stat2.metric("Đang xem",    f"{len(docs)}")
        col_stat3.metric("Môn học",     f"{len(subjects)}")

        if subjects:
            st.markdown("**📚 Môn học đã index:** " +
                        " ".join(f"`{s}`" for s in subjects))
        st.divider()

        for i, (doc, meta) in enumerate(zip(docs, metas)):
            filename = meta.get("filename") or meta.get("source","").split("/")[-1]
            subject  = meta.get("subject","")
            chunk_i  = meta.get("chunk_index", i)
            doc_type = meta.get("doc_type","")
            chunk_num = int(chunk_i)+1 if str(chunk_i).isdigit() else i+1

            tag = f"[{subject}]" if subject else ""
            with st.expander(
                f"**#{chunk_num}** `{filename[:55]}` {tag}  —  {len(doc):,} ký tự",
                expanded=(i < 2)
            ):
                c_meta, c_body = st.columns([1, 3])
                with c_meta:
                    st.markdown("**📌 Metadata**")
                    if subject:  st.markdown(f"- 🏫 Môn: **{subject}**")
                    if doc_type: st.markdown(f"- 📄 Loại: `{doc_type}`")
                    if filename: st.markdown(f"- 📁 File: `{filename[:40]}`")
                    st.markdown(f"- 📏 {len(doc):,} ký tự")
                with c_body:
                    st.markdown("**📝 Nội dung chunk**")
                    st.markdown(f"""<div class="chunk-box">{doc[:600]}{"..." if len(doc)>600 else ""}</div>""",
                                unsafe_allow_html=True)
    else:
        st.info("⚠️ Collection này chưa có dữ liệu. Hãy upload tài liệu trước.")

# ──────────────────────────────────────────────────────────
# TAB 3 — SEMANTIC SEARCH
# ──────────────────────────────────────────────────────────
with tab_search:
    st.markdown("### 🔎 Demo RAG Retrieval — Semantic Search")
    st.markdown("*Nhập câu hỏi → AI tìm đúng đoạn tài liệu liên quan nhất trong ChromaDB*")

    c1, c2, c3 = st.columns([4, 2, 1])
    with c1:
        query = st.text_input("💬 Câu hỏi",
                              placeholder="VD: lập trình hướng đối tượng là gì?")
    with c2:
        all_names2 = [s["name"] for s in get_all_stats()]
        search_col = st.selectbox(
            "Collection",
            all_names2,
            format_func=lambda n: COLLECTIONS.get(n,{}).get("label", n),
            key="sc2"
        )
    with c3:
        n_res = st.number_input("Top N", 1, 10, 5)

    if st.button("🚀 Tìm kiếm", type="primary", use_container_width=True) and query:
        with st.spinner("Đang tìm kiếm..."):
            result = search_collection(search_col, query, n_res)

        if result and result.get("results"):
            st.success(f"✅ **{len(result['results'])} kết quả** cho: *\"{query}\"*")
            st.divider()
            for r in result["results"]:
                rank    = r.get("rank", 0)
                score   = r.get("rrf_score", 0)
                fname   = r.get("filename", r.get("source","").split("/")[-1])
                subject = r.get("subject","")
                content = r.get("content_preview","")
                color_info = COLLECTIONS.get(search_col, {})
                border_color = color_info.get("color", "#3b82f6")

                subj_tag = (f'<span style="background:#eff6ff;color:#1d4ed8;'
                            f'padding:2px 8px;border-radius:10px;font-size:11px;">'
                            f'📚 {subject}</span>') if subject else ""

                st.markdown(f"""
                <div class="result-card" style="border-left:4px solid {border_color};">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <span class="result-rank">#{rank}</span>
                        <span class="result-score">RRF Score: {score:.5f}</span>
                    </div>
                    <div class="result-file">📄 {fname[:70]}</div>
                    {subj_tag}
                    <div class="result-body">{content[:600]}{"..." if len(content)>600 else ""}</div>
                </div>
                """, unsafe_allow_html=True)
        elif result:
            st.warning("Không tìm thấy kết quả phù hợp.")
        else:
            st.error("Không kết nối được Backend API.")
    else:
        suggestions = {
            "it_knowledge_base":   ["lập trình hướng đối tượng", "kho dữ liệu thông minh"],
            "academic_sources":    ["phân tích yêu cầu phần mềm", "kiến trúc hệ thống"],
            "hvnh_knowledge_base": ["quy chế đào tạo tín chỉ"],
            "hvnh_scholarships":   ["học bổng xuất sắc GPA 3.6"],
            "hvnh_events":         ["hackathon fintech 2026"],
        }
        sugs = suggestions.get(search_col, ["tìm kiếm thông tin"])
        st.info("💡 **Gợi ý:** " + " · ".join(f"*{s}*" for s in sugs))

# ──────────────────────────────────────────────────────────
# TAB 4 — HEALTH CHECK
# ──────────────────────────────────────────────────────────
with tab_health:
    st.markdown("### 💓 Trạng thái dịch vụ")
    rows = []

    try:
        get_chroma().heartbeat()
        rows.append(("🗄️ ChromaDB", "🟢 Online",  f"localhost:{settings.CHROMA_DB_PORT}"))
    except Exception as e:
        rows.append(("🗄️ ChromaDB", "🔴 Offline", str(e)[:60]))

    try:
        r = httpx.get("http://localhost:8000/health", timeout=3)
        rows.append(("⚡ FastAPI Backend", "🟢 Online" if r.status_code == 200 else f"⚠️ {r.status_code}", "localhost:8000"))
    except Exception:
        rows.append(("⚡ FastAPI Backend", "🔴 Offline", "localhost:8000"))

    try:
        from sqlalchemy import create_engine, text
        eng = create_engine(settings.DATABASE_URL)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        rows.append(("🐘 PostgreSQL", "🟢 Online", "localhost:5436"))
    except Exception as e:
        rows.append(("🐘 PostgreSQL", "🔴 Offline", str(e)[:60]))

    try:
        r = httpx.get(f"http://{settings.MINIO_ENDPOINT}/minio/health/live", timeout=2)
        rows.append(("🪣 MinIO", "🟢 Online" if r.status_code == 200 else f"⚠️ {r.status_code}", settings.MINIO_ENDPOINT))
    except Exception:
        rows.append(("🪣 MinIO", "⚠️ Unreachable", settings.MINIO_ENDPOINT))

    df_h = pd.DataFrame(rows, columns=["Dịch vụ", "Trạng thái", "Địa chỉ"])
    st.dataframe(df_h, use_container_width=True, hide_index=True)
    st.caption(f"Kiểm tra lúc: {datetime.now().strftime('%H:%M:%S %d/%m/%Y')}")

st.divider()
st.caption(f"HVNH Multi-Agent v6.0 · Vector DB Monitor · {datetime.now().strftime('%H:%M:%S')}")
