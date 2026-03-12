# 🏦 HVNH Multi-Agent AI — Tổng quan Hệ thống

> **Dành cho:** Thành viên nhóm, giảng viên hướng dẫn, hội đồng phản biện  
> Tài liệu này giải thích toàn bộ kiến trúc, luồng dữ liệu và kỹ thuật của hệ thống.

---

## 1. Giới thiệu tổng quan

Hệ thống AI hỗ trợ sinh viên Học viện Ngân hàng (HVNH) bao gồm:

| Thành phần | Công nghệ | Vai trò |
|-----------|-----------|---------|
| **Client** | ReactJS + TypeScript | Giao diện chat giống ChatGPT |
| **Backend** | FastAPI + LangGraph | Xử lý agents + RAG |
| **LLM** | GPT-4o-mini (OpenAI) | Sinh ngôn ngữ tự nhiên |
| **Vector DB** | ChromaDB | Tìm kiếm ngữ nghĩa |
| **Relational DB** | PostgreSQL | Metadata & lifecycle |
| **File Storage** | MinIO | PDF, DOCX files |
| **Automation** | n8n | Crawl + Notify tự động |

---

## 2. Kiến trúc 4 tầng

```
┌─────────────────────────────────────────────────────────┐
│  TẦNG 1: CLIENT (ReactJS)                               │
│  Giao diện ChatGPT-like, SSE streaming, sidebar agents  │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP / SSE
┌────────────────────▼────────────────────────────────────┐
│  TẦNG 2: BACKEND (FastAPI + LangGraph)                  │
│  Router Agent → 5 Specialized Agents → Tools → LLM     │
└──────┬───────────────────────────────────────┬──────────┘
       │ Read/Write                             │ Automation
┌──────▼──────────────────┐   ┌────────────────▼──────────┐
│  TẦNG 3: STORAGE        │   │  TẦNG 4: n8n AUTOMATION   │
│  ChromaDB (vectors)     │   │  Crawl → Index → Telegram  │
│  PostgreSQL (metadata)  │   └───────────────────────────┘
│  MinIO (files)          │
└─────────────────────────┘
```

---

## 3. Luồng hoàn chỉnh khi User hỏi

```
[User gõ câu hỏi] 
    → [ReactJS ChatInput]
    → [chatApi.tsx: streamUserMessage()]
    → [POST /api/v1/agents/{agent}/chat/stream]
    → [FastAPI Router]
    → [LangGraph Agent xử lý]
        ├── RAG: BM25 + Semantic Search trong ChromaDB
        ├── Tools: Tavily, PDF parser, DB query...
        └── LLM: GPT-4o-mini tổng hợp + stream answer
    → [SSE response: {type: "token", content: "..."}]
    → [MainChat.tsx: nhận từng token → append vào bubble]
    → [Hiển thị sources sau khi done]
```

---

## 4. Các Agent & Endpoint

### 4.1 Regulation Agent — Quy chế HVNH
| Mục | Thông tin |
|-----|-----------|
| **Frontend key** | `chatbot`, `quydinh`, `hocbong`, `sukien`, `tailieu` |
| **Endpoint** | `POST /api/v1/agents/regulation/chat/stream` |
| **Data source** | ChromaDB collection: `hvnh_knowledge_base` |
| **Kỹ thuật** | BM25 + Semantic Search + RRF Fusion |
| **Admin crawl** | `POST /admin/deep-crawl-regulations` |

### 4.2 Research Agent — Nghiên cứu khoa học
| Mục | Thông tin |
|-----|-----------|
| **Frontend key** | `nghiencuu` |
| **Endpoint** | `POST /api/v1/agents/research/research/chat/stream` |
| **Tools** | Tavily web search, outline generator, summarize |

### 4.3 Job/Career Agent — Tuyển dụng
| Mục | Thông tin |
|-----|-----------|
| **Frontend key** | `tuyendung` |
| **Endpoint** | `POST /api/v1/agents/job/evaluate/stream` (FormData) |
| **Input** | query (text) + cv_file (Optional PDF) |
| **Tools** | Tavily job search, Firecrawl scrape JD, ChromaDB retrieve |
| **Storage** | PostgreSQL `jobs` table + ChromaDB `job_jd_cache` |

### 4.4 Major Advisor Agent — Tư vấn ngành học
| Mục | Thông tin |
|-----|-----------|
| **Frontend key** | `tuvan` |
| **Endpoint** | `POST /api/v1/agents/major/chat/stream` |
| **Data source** | ChromaDB `hvnh_majors` — 17 ngành HVNH |
| **Đặc điểm** | Biết điểm chuẩn, chỉ tiêu, cơ hội nghề nghiệp từng ngành |

---

## 5. n8n Automation Workflows

### Workflow 1 — ⏰ Crawl văn bản HVNH (mỗi 12h)
```
[Schedule 12h]
    ├──► [POST deep-crawl: Quy Chế]
    ├──► [POST deep-crawl: Thông Báo]   ← song song
    ├──► [POST deep-crawl: Học Bổng]
    └──► [POST deep-crawl: NCKH]
              ↓
    [🔀 Merge Crawl Results]
              ↓
    [🧹 Code: Validate & Preview]
              ↓
    [IF: total_new > 0]
              ↓
    [📱 Telegram: Thông báo văn bản mới]
```

**Backend xử lý mỗi request:**
1. Fetch listing page HVNH
2. Parse links tài liệu (PDF/DOCX/HTML)
3. Handle iframe PDF viewer (đặc biệt)
4. Extract text (PaddleOCR GPU nếu scan PDF)
5. **Clean text** (6-stage pipeline loại noise)
6. Dedup theo PostgreSQL source_url
7. Chunk → BM25 index + ChromaDB embed
8. Trả về danh sách docs mới

### Workflow 2 — 💼 Scrape Job Description (Webhook)
```
[POST /webhook/scrape-jd + body: {job_url}]
    ↓
[🌐 Firecrawl scrape → markdown]
    ↓
[🧹 Python Code: Extract title, salary, deadline, hr_email, hr_phone]
    ↓
[💾 POST /api/v1/agents/job/ingest → PostgreSQL + ChromaDB]
    ↓
[📱 Telegram: JD mới đã được index]
```

---

## 6. Deep Crawl Pipeline (kỹ thuật nổi bật)

```
Listing page (hvnh.edu.vn/pdt/vn/qdhvnh)
    ↓
_extract_article_links_from_listing()
    ↓
Article detail pages (fetch từng link)
    ↓
_extract_file_links_from_html()
    ├── <a href="*.pdf"> → download trực tiếp
    ├── <iframe src="viewer.aspx?pdf_url=REAL.pdf"> → parse URL thật ✨
    └── <embed src="*.pdf"> → embedded object
    ↓
extract_text_from_bytes()  ← PaddleOCR GPU (scan PDF) hoặc pdfplumber
    ↓
_clean_text()  ← 6-stage pipeline
    ↓
Dedup → ChromaDB → PostgreSQL
```

---

## 7. Advanced RAG — Tìm kiếm Hybrid

```python
# Mỗi query đến Regulation Agent:
bm25_results   = bm25_search(query, top_k=10)    # keyword exact match
vector_results = chromadb.query(query, top_k=10)  # semantic similarity
fused_results  = rrf_fusion(bm25_results, vector_results)  # Reciprocal Rank Fusion
context        = format_context(fused_results[:5])
answer         = llm.stream(context + query)
```

**Tại sao tốt hơn chỉ dùng vector search:**
- BM25 tốt với từ khóa pháp lý chính xác ("Điều 15", "Quyết định số...")
- Semantic tốt với câu hỏi tự nhiên ("sinh viên cần đạt bao nhiêu GPA")
- RRF kết hợp cả hai → recall cao hơn

---

## 8. Endpoints đầy đủ để test

```bash
# ── CHAT STREAMING ──────────────────────────────────────
POST /api/v1/agents/regulation/chat/stream
POST /api/v1/agents/research/research/chat/stream
POST /api/v1/agents/job/evaluate/stream           # FormData
POST /api/v1/agents/major/chat/stream

# ── ADMIN: XEM DATA ─────────────────────────────────────
GET  /api/v1/agents/regulation/documents/info     # KB stats
GET  /api/v1/agents/major/chromadb/stats          # tất cả collections
GET  /api/v1/agents/major/chromadb/peek?collection=hvnh_knowledge_base
GET  /api/v1/agents/major/majors                  # 17 ngành
GET  /api/v1/agents/job/jds                       # JD đã index

# ── ADMIN: CRAWL (gọi từ n8n) ───────────────────────────
POST /api/v1/agents/regulation/admin/deep-crawl-regulations
POST /api/v1/agents/regulation/admin/deep-crawl-all
POST /api/v1/agents/job/ingest                    # từ n8n Firecrawl

# ── HEALTH ──────────────────────────────────────────────
GET  /health
GET  /api/v1/docs                                 # Swagger UI
```

---

## 9. Cách chạy local để demo

```powershell
# Terminal 1: ChromaDB
docker run -p 8001:8000 chromadb/chroma

# Terminal 2: PostgreSQL (nếu chưa có)
docker run -e POSTGRES_PASSWORD=postgres -p 5432:5432 postgres

# Terminal 3: Backend FastAPI
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py

# Terminal 4: Frontend
cd d:\Graduation_Thesis\client\alothanh
npm start

# Terminal 5: ngrok (để n8n → backend)
ngrok http 8000
# copy URL → dán vào HTTP Request nodes trong n8n
```

**Kiểm tra nhanh:**
```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/agents/major/chromadb/stats
```

---

## 10. Điểm kỹ thuật nổi bật cho báo cáo

| # | Kỹ thuật | Mô tả |
|---|----------|-------|
| 1 | **LangGraph Multi-Agent** | Router → 4 agents chuyên biệt, ReAct pattern |
| 2 | **Hybrid RAG** | BM25 + Semantic + RRF Fusion |
| 3 | **Deep Crawl** | 2 cấp listing → article → iframe PDF viewer |
| 4 | **GPU OCR** | PaddleOCR GPU auto-detect, 10x faster |
| 5 | **SSE Streaming** | Token-by-token như ChatGPT thật |
| 6 | **n8n Automation** | 2 workflows, visual, scheduled |
| 7 | **Real User Value** | Telegram notify sinh viên HVNH thật |
| 8 | **Text Cleaning** | 6-stage pipeline trước embedding |

---

*Cập nhật: 11/03/2026 — v1.0*
