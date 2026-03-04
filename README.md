# 🎓 Hệ thống Multi-Agent AI - Học viện Ngân hàng (HVNH)

> Đồ án Tốt nghiệp 2026 — Hệ thống trợ lý AI đa tác nhân hỗ trợ sinh viên HVNH trong học tập, nghiên cứu khoa học, hỏi đáp quy chế và tư vấn ngành học.

---

## 🏗️ Kiến trúc Tổng quan

```mermaid
flowchart TD
    FE["🖥️ ReactJS Frontend\n(Port: 3000)"]
    BE["⚡ FastAPI Backend\n(Port: 8000)"]
    ROUTER["🧭 LLM Router Agent\n(gpt-4o-mini, <1s)"]
    PG["🗄️ PostgreSQL\n(Port: 5436)"]
    CHROMA["🔍 ChromaDB\n(Port: 8005)"]
    MINIO["📦 MinIO\n(Port: 9005)"]
    N8N["🔀 n8n Workflows\n(VPS: scraping.n8nBAV.space)"]
    FIRECRAWL["🕷️ Firecrawl API"]
    OPENAI["🤖 OpenAI GPT-4o-mini"]
    TAVILY["🔎 Tavily Search"]
    ENGINE["⚙️ Embedding Engine\n(chunk → BM25+semantic → RRF)"]

    FE -->|REST / SSE| BE
    BE --> ROUTER
    ROUTER -->|job| JOB["💼 Job Agent"]
    ROUTER -->|regulation| REG["📋 Regulation Agent"]
    ROUTER -->|major| MAJ["🎓 Major Advisor Agent"]
    ROUTER -->|research| RES["🔬 Research Agent"]
    BE --> ENGINE
    ENGINE --> CHROMA
    ENGINE --> PG
    BE -->|Webhook POST| N8N
    N8N --> FIRECRAWL
    N8N -->|Ingest chunks| BE
    BE --> OPENAI
    BE --> TAVILY
```

---

## 🤖 Danh sách Agents

| Agent | Endpoint | Mô tả |
|-------|----------|-------|
| 🧭 **LLM Router** | _(internal)_ | Phân luồng query đến đúng agent < 1s |
| 💼 **Job Agent** | `/api/v1/agents/job/evaluate/stream` | Phân tích CV, tìm việc, so khớp JD |
| 📋 **Regulation Agent** | `/api/v1/agents/regulation/chat` | Hỏi đáp quy chế, học bổng, thủ tục |
| 🎓 **Major Advisor Agent** | `/api/v1/agents/major/chat/stream` | Tư vấn 17 ngành học HVNH, điểm chuẩn |
| 🔬 **Research Agent** | `/api/v1/agents/research/chat` | Hỗ trợ NCKH, tóm tắt paper |

---

## ⚙️ Embedding Engine (Advanced RAG)

Tất cả agents đều dùng chung engine tại `server/services/embedding_engine.py`:

```
Query
  ├─► Semantic search (ChromaDB) → top-20 candidates
  └─► BM25 re-rank (in-memory, ~2ms)
              │
              ▼
        RRF Fusion → top-5 final docs
              │
              ▼
        format_rag_context() → LLM context
```

**Overhead**: chỉ +3ms so với semantic thuần — **không làm chậm response**.

---

## 🔀 n8n Workflow

```mermaid
flowchart LR
    TR["📩 Trigger nhận request\nPOST {action, url, company}"]
    SW{"Phân luồng\naction?"}

    TR --> SW
    SW -->|scrape_jd| B1A["Firecrawl scrape"]
    B1A --> B1B["Code Python\nClean + Extract\n(6 stages)"]
    B1B --> B1C["FastAPI\n/agents/job/ingest\n→ ChromaDB + PostgreSQL"]

    SW -->|crawl_hvnh| B2A["HTTP GET\nHVNH page"]
    B2A --> B2B["Code Python\nDetect PDF?"]
    B2B -->|PDF| B2C["FastAPI\n/agents/regulation/documents/ingest-pdf"]
    B2B -->|Text| B2D["FastAPI\n/agents/regulation/documents/ingest"]
```

### n8n Body — Zone 1 (Job ingest):
```json
{
  "url":      "{{ $('Trigger nhận request').item.json.body.url }}",
  "jd_text":  "{{ $json.jd_text }}",
  "company":  "{{ $('Trigger nhận request').item.json.body.company }}",
  "title":    "{{ $json.title }}",
  "salary":   "{{ $json.salary }}",
  "hr_email": "{{ $json.hr_email }}",
  "hr_phone": "{{ $json.hr_phone }}",
  "deadline": "{{ $json.deadline }}"
}
```

---

## 📚 Dữ liệu HVNH

- **17 ngành hệ chuẩn**: `server/data/hvnh_majors.py`
- **URLs crawl theo doc_type**: `server/data/hvnh_urls.py` ← tự cập nhật tại đây
- **ChromaDB collections**:
  - `hvnh_knowledge_base` — Quy chế, văn bản
  - `hvnh_majors` — Thông tin ngành học
  - `job_jd_cache` — JD tuyển dụng đã index


## 🔬 Research Agent — Tools Chi tiết

| Tool | Endpoint | Chức năng |
|------|----------|-----------|
| `search_knowledge_base` | *(nội bộ)* | Tìm papers trong ChromaDB |
| `search_web` | *(nội bộ)* | Tìm kiếm web qua Tavily |
| `summarize_document` | *(nội bộ)* | Tóm tắt văn bản dài |
| `summarize_url_tool` | `POST /bav-research/summarize-url` | Tóm tắt trang web/paper từ URL |
| `create_outline_tool` | `POST /bav-research/outline` | Tạo đề cương NCKH |
| `compare_papers_tool` | `POST /bav-research/compare` | So sánh 2 tài liệu |

---

## 💼 BAV Job Agent — Luồng Hoạt động

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant FE as ReactJS
    participant BE as FastAPI
    participant LG as LangGraph Agent
    participant TV as Tavily Search
    participant N8N as n8n + Firecrawl

    U->>FE: Upload CV + input query
    FE->>BE: POST /bav-job/chat (multipart)
    BE->>BE: Parse CV (pdfplumber)
    BE->>LG: Invoke agent(cv_text, query)
    LG->>TV: search_jobs_tool("AI Engineer")
    TV-->>LG: 5 URL việc làm
    LG->>N8N: scrape_jd_tool(url)
    N8N->>N8N: Firecrawl → markdown JD
    N8N-->>LG: JD text
    LG->>LG: Phân tích CV vs JD
    LG->>LG: submit_evaluation_result(JSON)
    LG-->>BE: match_score, strengths, gaps
    BE-->>FE: Streaming JSON response
    FE-->>U: Hiển thị kết quả đánh giá
```

---

## 🚀 Hướng dẫn Khởi chạy

### Yêu cầu hệ thống
- **Python** 3.10+
- **Docker Desktop** (bật trước khi chạy)
- **OpenAI API Key**, **Tavily API Key**, **Firecrawl API Key**
- **n8n** (self-hosted trên VPS hoặc localhost)

### 1. Clone & Cấu hình

```bash
git clone https://github.com/your-username/Graduation_Thesis.git
cd Graduation_Thesis
```

Tạo file `.env`:

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5436/hvnh_agent_db

# ChromaDB
CHROMA_DB_HOST=localhost
CHROMA_DB_PORT=8005

# MinIO
MINIO_ENDPOINT=localhost:9005
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# OpenAI
OPENAI_API_KEY=sk-...

# Tavily (Web Search)
TAVILY_API_KEY=tvly-...

# n8n Webhook (unified)
N8N_SCRAPE_WEBHOOK_URL=https://your-n8n.domain/webhook/scrape-jd

# Security
SECRET_KEY=your-secret-key
```

### 2. Khởi động Docker Services

```bash
docker compose up -d
docker compose ps
```

### 3. Cài thư viện Python

```bash
python -m venv .venv
.\.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r server/requirements.txt
```

### 4. Chạy Backend

```powershell
# Windows
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py
```

```bash
# Linux/Mac
PYTHONPATH=. python server/main.py
```

### 5. Truy cập

| URL | Mô tả |
|-----|-------|
| `http://localhost:8000/api/v1/docs` | 📖 Swagger API Docs |
| `http://localhost:8000/research/playground` | 🎮 Research Agent Playground |
| `http://localhost:8000/health` | ❤️ Health Check |

---

## 📁 Cấu trúc Dự án

```
Graduation_Thesis/
├── server/
│   ├── agents/
│   │   ├── bav_job_agent.py          # CV phân tích + job matching
│   │   ├── bav_research_agent.py     # Nghiên cứu khoa học
│   │   ├── bav_regulation_agent.py   # Hỏi đáp quy chế HVNH
│   │   └── tools/
│   │       ├── job_tools.py          # search_jobs, scrape_jd (n8n)
│   │       ├── research_tools.py     # summarize_url, outline, compare
│   │       ├── search_knowledge.py   # ChromaDB search
│   │       ├── web_search.py         # Tavily search
│   │       └── summarize.py          # Text summarization
│   ├── routers/
│   │   ├── bav_job_router.py         # /bav-job/*
│   │   ├── bav_research_router.py    # /bav-research/*
│   │   └── bav_regulation_router.py  # /bav-regulation/*
│   ├── services/
│   │   ├── cv_parser.py              # pdfplumber + PyPDF2 + docx
│   │   └── document_processor.py    # ChromaDB ingest
│   ├── core/
│   │   ├── config.py                 # Pydantic settings (.env)
│   │   ├── database.py               # PostgreSQL connection
│   │   └── logging_config.py
│   ├── models/                       # SQLAlchemy ORM
│   └── main.py                       # FastAPI app entry point
├── frontend/                         # ReactJS UI
├── docker-compose.yml
├── .env
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Công nghệ |
|-------|-----------|
| **Backend** | FastAPI, Python 3.10, Uvicorn |
| **AI/Agent** | LangGraph, LangChain, OpenAI GPT-4o-mini |
| **Vector DB** | ChromaDB |
| **Database** | PostgreSQL |
| **Object Storage** | MinIO |
| **Web Search** | Tavily API |
| **Web Scraping** | n8n + Firecrawl API |
| **CV Parsing** | pdfplumber, PyPDF2, python-docx |
| **Frontend** | ReactJS, Vite |
| **Automation** | n8n (self-hosted VPS) |
| **Containerization** | Docker Compose |

---

## 📊 API Endpoints

```
# ── Job Agent ──────────────────────────────────────────
POST  /api/v1/agents/job/evaluate               Upload CV + đánh giá vs JD

# ── Research Agent ─────────────────────────────────────
POST  /api/v1/agents/research/chat              Hỏi đáp nghiên cứu tổng quát
POST  /api/v1/agents/research/tools/summarize   Tóm tắt trang web/paper theo URL
POST  /api/v1/agents/research/tools/outline     Tạo đề cương NCKH từ chủ đề
POST  /api/v1/agents/research/tools/compare     So sánh 2 papers/tài liệu

# ── Regulation Agent ───────────────────────────────────
POST  /api/v1/agents/regulation/chat            Hỏi đáp quy chế HVNH (RAG)
POST  /api/v1/agents/regulation/documents/ingest   Nạp tài liệu quy chế (từ n8n)
GET   /api/v1/agents/regulation/documents/info     Thống kê knowledge base
```

---

## 🚀 Upcoming Major Refactoring (v2.1 Roadmap)

Kế hoạch nâng cấp tiếp theo đã được thiết kế sẵn (bản nháp xem trong `implementation_plan.md`):

1. **Job Agent True Streaming**:
   - Stream từng chữ (token-by-token) kết quả phân tích CV vs JD ngay lập tức để giảm thời gian chờ (hiện tại >40s).
   - In 5 jobs + Contact HR trước khi phân tích CV.
   - Thêm `send_cv_to_hr_tool` để giả lập việc soạn và gửi email xin việc tới HR.
2. **Học bổng (Scholarship Agent)**: Thêm yêu cầu nhập điểm GPA rèn luyện và tool `calculate_and_submit_scholarship_tool`.
3. **Sự kiện (Event Agent)**: Bổ sung tool `search_bav_events_tool`.
4. **Hành chính (Admin Agent)**: Thêm tool `export_transcript_tool` (trả về PDF link) và mẫu email xin bảo lưu/thôi học.

---

*Multi-Agent System v2.0 — Học viện Ngân hàng 2026*
