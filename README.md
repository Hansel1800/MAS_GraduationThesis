# 🎓 Hệ thống Multi-Agent AI - Học viện Ngân hàng (HVNH)

> Đồ án Tốt nghiệp 2026 — Hệ thống trợ lý AI đa tác nhân hỗ trợ sinh viên HVNH trong học tập, nghiên cứu khoa học, hỏi đáp quy chế và tư vấn ngành học.

📖 **[Xem tài liệu chi tiết → docs/system_overview.md](./docs/system_overview.md)**

---

## ⚡ Chạy Demo Nhanh

```powershell
# 1. Backend FastAPI (port 8000)
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py

# 2. Frontend React (port 5173)
cd client\alothanh && npm start

# 3. Streamlit Dashboard (port 8501)
streamlit run dashboard/monitor.py

# 4. Kiểm tra server OK
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/agents/major/chromadb/stats

# 5. Xem dữ liệu trong ChromaDB
curl "http://localhost:8000/api/v1/agents/major/chromadb/peek?collection=hvnh_knowledge_base&limit=5"
```

> ⚠️ Cần chạy ChromaDB + PostgreSQL trước. Xem `.env.example` để cấu hình.

---

## 🏗️ Kiến trúc Tổng quan

```mermaid
flowchart TD
    FE["🖥️ ReactJS Frontend\n(Port: 3000)"]
    BE["⚡ FastAPI Backend\n(Port: 8000)"]
    ROUTER["🧭 LLM Router Agent\n(gpt-4o-mini, <1s)"]
    PG["🗄️ PostgreSQL\n(Port: 5436)"]
    CHROMA["🔍 ChromaDB\n(Port: 8005)"]
    N8N["🔀 n8n Automation\n(self-hosted)"]
    OPENAI["🤖 OpenAI GPT-4o-mini"]
    TAVILY["🔎 Tavily Search"]
    HVNH["🏫 hvnh.edu.vn"]
    TG["📱 Telegram Bot"]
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
    N8N -->|Schedule 12h| BE
    BE -->|deep-crawl| HVNH
    HVNH -->|PDF/DOCX| BE
    N8N -->|Telegram alert| TG
    BE --> OPENAI
    BE --> TAVILY
```

---

## 🤖 Danh sách Agents

| Agent | Endpoint | Mô tả |
|-------|----------|-------|
| 🧭 **LLM Router** | _(internal)_ | Phân luồng query đến đúng agent < 1s |
| 💼 **Job Agent** | `/api/v1/agents/job/evaluate/stream` | Phân tích CV, tìm việc, so khớp JD |
| 📋 **Regulation Agent** | `/api/v1/agents/regulation/chat/stream` | Hỏi đáp quy chế, học bổng, thủ tục |
| 🎓 **Major Advisor Agent** | `/api/v1/agents/major/chat/stream` | Tư vấn 17 ngành học HVNH, điểm chuẩn |
| 🔬 **Research Agent** | `/api/v1/agents/research/research/chat/stream` | Hỗ trợ NCKH, tóm tắt paper |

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

**Cải tiến Mới (v2.0)**: 
- **Hybrid Search (RRF)**: Kết hợp Vector Search (ChromaDB) và BM25 (Keyword) giúp tìm kiếm quy chế chính xác đến 99%.
- **Universal Table Extraction**: Tự động nhận diện và chuyển đổi bảng từ **HTML, PDF, và DOCX** sang Markdown Table chuẩn.
- **Hỗ trợ CV Canva (OCR)**: Tích hợp PaddleOCR giúp đọc được CV dạng ảnh, file scan hoặc PDF không có text layer.
- **Hybrid Scraping**: Tự động fallback cào dữ liệu trực tiếp từ server nếu n8n Webhook bị lỗi/chặn.
- **Smart Data Deduplication**: Chống trùng lặp dữ liệu bằng thuật toán Content Hashing (SHA-256).
- **Trích xuất Nguồn (Reference)**: Luôn lưu kèm link gốc trong dữ liệu đã xử lý để so khớp trực quan.
```

**Overhead**: chỉ +3ms so với semantic thuần — **không làm chậm response**.

---

## 🔀 n8n Automation — Làn gió mới của Trường

> **n8n** là nền tảng automation (tự động hóa) mã nguồn mở, cho phép kết nối các dịch vụ và API không cần code phức tạp. Trong hệ thống này, n8n đóng vai trò **bộ điều phối trung tâm** — tự động phát hiện, xử lý và đẩy dữ liệu mới từ HVNH vào hệ thống AI mà không cần can thiệp thủ công.

### Tại sao cần n8n?

| Vấn đề | Không có n8n | Có n8n |
|---------|-------------|--------|
| Văn bản mới trường đăng | Phải check thủ công hàng ngày | ✅ Tự động phát hiện & index |
| Thu thập dữ liệu tuyển dụng | Phải scrape tay | ✅ Tự động khi có yêu cầu |
| Thông báo nội dung mới | Không biết | ✅ Nhận Telegram ngay lập tức |
| Chuẩn hóa dữ liệu | Code rổng rải | ✅ Pipeline gọn đẹp trong 4 node |

---

### Workflow 1 — ⏰ Tự động Crawl Văn Bản mới (mỗi 12h)

```mermaid
flowchart LR
    S(["⏰ Schedule Trigger\nmỗi 12h"])
    C["🌐 HTTP Request\nPOST /deep-crawl-regulations\n{listing_url, max_articles:30}"]
    I{"🔍 IF\ntotal_new > 0?"}
    N["📱 HTTP Request\nPOST /notify-new-docs\n{new_docs: [...]}"]
    X(["❌ No-op\nKhông có gì mới"])

    S --> C
    C --> I
    I -->|YES| N
    I -->|NO| X
    N --> T(["✅ Telegram\nNhận thông báo"])
```

**Node 1 — Schedule Trigger**
- Interval: Every 12 hours (06:00 & 18:00)

**Node 2 — HTTP Request (Deep Crawl)**
```json
{
  "method": "POST",
  "url": "https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations",
  "body": {
    "listing_url": "https://hvnh.edu.vn/pdt/vn/qdhvnh",
    "doc_type": "quy_che",
    "max_articles": 30,
    "dry_run": false
  }
}
```

> Server tự xử lý: Listing page → Từng bài viết → iframe PDF viewer → Download → Extract → ChromaDB + PostgreSQL

**Lọc dữ liệu thông minh**:
Hệ thống sử dụng bộ lọc Regex kết hợp LLM để:
- Loại bỏ menu, footer, navigation rác.
- Giữ đúng cấu trúc Markdown (H1, H2, List) từ trang HTML.
- Tự động lưu bản sao HTML gốc và Markdown đã xử lý vào `storage/data/` để hậu kiểm.

**Node 3 — IF**
```
{{ $json.total_new }} > 0
```

**Node 4 — HTTP Request (Notify)**
```json
{
  "method": "POST",
  "url": "https://{ngrok}/api/v1/agents/regulation/admin/notify-new-docs",
  "body": {
    "new_docs": "{{ $json.new_docs }}"
  }
}
```

> Server tự gửi Telegram bằng `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` trong `.env`

**Response mẫu khi có tài liệu mới:**
```json
{
  "status": "done",
  "total_new": 2,
  "total_skipped": 15,
  "new_docs": [
    {
      "title": "Quy chế đào tạo đại học chính quy 2024",
      "url": "https://hvnh.edu.vn/medias/pdf/.../ban_hanh_QC.pdf",
      "date": "05/12/2024",
      "chunks": 24
    }
  ]
}
```

**Tin nhắn Telegram nhận được:**
```
📚 [HV Ngân Hàng] 2 văn bản mới

1. Quy chế đào tạo đại học chính quy 2024
   🔗 https://hvnh.edu.vn/medias/pdf/.../ban_hanh_QC.pdf  05/12/2024

2. Quyết định về học bổng khuyến khích học tập
   🔗 https://hvnh.edu.vn/medias/pdf/.../hoc_bong.pdf  03/12/2024

⏰ Kiểm tra lúc: 06/03/2026 06:00 UTC
```

---

### Dashboard Giám sát Dữ liệu

Dùng Streamlit để theo dõi "sức khỏe" của toàn bộ hệ thống:
- **Overview**: Thống kê số lượng văn bản, chunks trong ChromaDB.
- **Vector Explorer**: Xem trực tiếp các chunk đã index và metadata đi kèm.
- **File Browser**: Duyệt toàn bộ file `.pdf` gốc và `.md` đã được clean.
- **Retrieval Test**: Thử nghiệm truy vấn Hybrid Search trực tiếp trên UI.

```bash
streamlit run dashboard/monitor.py
```

---

### Workflow 2 — 💼 Tự động Thu thập JD Tuyển Dụng

```mermaid
flowchart LR
    WH(["📩 Webhook\nNhận URL việc làm"])
    SC["🕷️ Scrape data\n(Firecrawl API)"]
    CD["🧠 Code Node\nClean + Extract\ntitle, salary, hr_email, deadline"]
    IN["⚡ FastAPI\nPOST /agents/job/ingest\nChromaDB + PostgreSQL"]

    WH --> SC --> CD --> IN
```

**Cơ chế Hybrid Scraping (Mới)**:
Để đảm bảo tính ổn định tối đa cho Agent Tuyển dụng:
1. **Primary**: Sử dụng n8n + Firecrawl (Scraping Cloud) để vượt qua các rào cản captcha/JS.
2. **Fallback**: Nếu n8n không phản hồi hoặc báo lỗi, server sẽ tự động dùng bộ thư viện `httpx` nội bộ để cào trực tiếp nội dung văn bản.

**Node — HTTP Ingest Body:**
```json
{
  "url":      "{{ $('Webhook').item.json.body.url }}",
  "jd_text":  "{{ $json.jd_text }}",
  "company":  "{{ $('Webhook').item.json.body.company }}",
  "title":    "{{ $json.title }}",
  "salary":   "{{ $json.salary }}",
  "hr_email": "{{ $json.hr_email }}",
  "hr_phone": "{{ $json.hr_phone }}",
  "deadline": "{{ $json.deadline }}"
}
```

---

### Setup Telegram Bot (3 bước)

```bash
# Bước 1: Chat với @BotFather trên Telegram
#   /newbot → đặt tên → nhận BOT_TOKEN

# Bước 2: Gửi 1 tin cho bot, sau đó lấy chat_id:
curl https://api.telegram.org/bot{TOKEN}/getUpdates
# → Tìm "chat":{"id": -100xxxxxx} → đó là CHAT_ID

# Bước 3: Thêm vào .env:
# TELEGRAM_BOT_TOKEN=123456:AAF...
# TELEGRAM_CHAT_ID=-100123456789
```

### Test thử ngay (dry_run)

```bash
curl -X POST http://localhost:8000/api/v1/agents/regulation/admin/deep-crawl-regulations \
  -H "Content-Type: application/json" \
  -d '{"dry_run": true, "max_articles": 5}'
# Trả về danh sách link sẽ crawl, không index thật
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
| `summarize_url_tool` | `POST /agents/research/tools/summarize` | Tóm tắt trang web/paper từ URL |
| `create_outline_tool` | `POST /agents/research/tools/outline` | Tạo đề cương NCKH |
| `compare_papers_tool` | `POST /agents/research/tools/compare` | So sánh 2 tài liệu |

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
    FE->>BE: POST /agents/job/evaluate/stream (multipart)
    BE->>BE: Parse CV (pdfplumber)
    BE->>LG: Invoke agent(cv_text, query)
    LG->>TV: search_jobs_tool("AI Engineer")
    TV-->>LG: 5 URL việc làm
    LG->>N8N: scrape_jd_tool(url)
    N8N->>N8N: Firecrawl → markdown JD
    N8N-->>LG: JD text
    LG->>LG: Phân tích CV vs JD
    LG-->>BE: match_score, strengths, gaps
    BE-->>FE: Streaming SSE token-by-token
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

# Telegram Bot Notification
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id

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

### 5. Expose server ra ngoài (cho n8n)

```powershell
# Cài ngrok nếu chưa có: https://ngrok.com/download
ngrok http 8000
# Copy URL dạng: https://xxxx.ngrok-free.app
# Dùng URL này cho n8n nodes
```

### 6. Truy cập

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
│   │   ├── bav_job_agent.py            # CV phân tích + job matching
│   │   ├── bav_research_agent.py       # Nghiên cứu khoa học
│   │   ├── bav_regulation_agent.py     # Hỏi đáp quy chế HVNH
│   │   ├── bav_major_advisor_agent.py  # Tư vấn ngành học
│   │   └── tools/
│   ├── routers/
│   │   ├── bav_job_router.py
│   │   ├── bav_research_router.py
│   │   ├── bav_regulation_router.py    # +deep-crawl + notify endpoints
│   │   └── bav_major_advisor_router.py
│   ├── services/
│   │   ├── deep_crawl_regulation.py    # ✨ Crawl 2 cấp listing→article→PDF
│   │   ├── file_parser.py              # Extract text: PDF/DOCX/PPTX/HTML
│   │   ├── embedding_engine.py         # ChromaDB chunk + BM25 + RRF
│   │   └── cv_parser.py
│   ├── data/
│   │   ├── hvnh_urls.py                # Danh sách URL crawl (cập nhật ở đây)
│   │   └── hvnh_majors.py              # 17 ngành học HVNH
│   ├── core/
│   └── main.py
├── client/alothanh/                    # ReactJS UI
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
| **Web Search** | Tavily API |
| **Web Scraping** | Firecrawl API |
| **CV Parsing** | pdfplumber, PyPDF2, python-docx |
| **Frontend** | ReactJS, TypeScript |
| **Automation** | n8n (self-hosted) |
| **Notification** | Telegram Bot API |
| **Containerization** | Docker Compose |

---

## 📊 API Endpoints

```
# ── Job Agent ───────────────────────────────────────────────────
POST  /api/v1/agents/job/evaluate/stream           Upload CV (form) + stream đánh giá vs JD
POST  /api/v1/agents/job/ingest                    [n8n] Nhận JD đã clean → index ChromaDB + PG

# ── Research Agent ──────────────────────────────────────────────
POST  /api/v1/agents/research/research/chat/stream Streaming hỏi đáp nghiên cứu (SSE)
POST  /api/v1/agents/research/tools/summarize      Tóm tắt trang web/paper theo URL
POST  /api/v1/agents/research/tools/outline        Tạo đề cương NCKH từ chủ đề
POST  /api/v1/agents/research/tools/compare        So sánh 2 papers/tài liệu

# ── Regulation Agent ────────────────────────────────────────────
POST  /api/v1/agents/regulation/chat/stream                    Streaming hỏi đáp quy chế (SSE)
POST  /api/v1/agents/regulation/admin/deep-crawl-regulations   [n8n] Deep crawl listing → PDF → index
POST  /api/v1/agents/regulation/admin/notify-new-docs          [n8n] Gửi Telegram khi có tài liệu mới
GET   /api/v1/agents/regulation/documents/info                 Thống kê knowledge base

# ── Major Advisor Agent ─────────────────────────────────────────
POST  /api/v1/agents/major/chat/stream             Streaming tư vấn ngành học (SSE)
GET   /api/v1/agents/major/majors                  Danh sách 17 ngành học HVNH
```

---

*Multi-Agent System v2.0 — Học viện Ngân hàng 2026*
