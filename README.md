# 🎓 Hệ thống Multi-Agent AI - Học viện Ngân hàng (HVNH)

> Đồ án Tốt nghiệp 2026 — Hệ thống trợ lý AI đa tác nhân hỗ trợ sinh viên HVNH trong học tập, nghiên cứu khoa học, hỏi đáp quy chế và tư vấn ngành học.

📖 **[Xem tài liệu chi tiết → docs/system_overview.md](./docs/system_overview.md)**

---

## ⚡ Chạy Demo Nhanh

### Cách 1: Chạy tự động tất cả dịch vụ (Khuyên dùng 🚀)

Hệ thống có sẵn script tự động khởi chạy cùng lúc Backend, Frontend, Streamlit Dashboard và Ngrok:

- **Trên Windows**: Mở Terminal gõ `.\start_all.bat` (hoặc đúp chuột vào file `start_all.bat`).
- **Trên Mac / Linux / Git Bash / WSL**: Mở Terminal gõ `bash start_all.sh` (hoặc `./start_all.sh`).

*Lưu ý: Để tắt toàn bộ, bạn chỉ cần đóng các cửa sổ Terminal vừa mở (với Windows) hoặc nhấn `Ctrl+C` tại cửa sổ đang chạy (với Mac/Linux).*

### Cách 2: Chạy thủ công từng dịch vụ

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

## 🏗️ Kiến trúc Tổng quan (v4.0)

Hệ thống được thiết kế theo mô hình **BAV Global Multi-Agent Architecture**, tích hợp sâu các sub-agents để kiểm soát chất lượng đầu ra.

### 1. Sơ đồ Tổng quan (Global Routing)
```mermaid
flowchart TD
    subgraph Frontend_Layer ["🖥️ Giao diện Người dùng"]
        FE["ReactJS App"]
    end

    subgraph Orchestration ["🧭 Bộ điều phối & Router"]
        BE["FastAPI Core"]
        ROUTER["LLM Router Agent\n(Nghiên cứu | Quy chế | Tuyển dụng | Tư vấn)"]
    end

    subgraph Multi_Agent_Ecosystem ["🤖 Hệ sinh thái Đa tác nhân (Actor-Critic)"]
        JOB["💼 Job Multi-Agent\nPlanner + Auditor"]
        REG["📋 Regulation Multi-Agent\nContext + Compliance"]
        MAJ["🎓 Major Multi-Agent\nProfiler + Career Guide"]
        RES["🔬 Research Multi-Agent\nExplorer + Peer Review"]
    end

    FE <-->|Streaming SSE| BE
    BE <--> ROUTER
    ROUTER <--> JOB & REG & MAJ & RES
```

### 2. Kiến trúc Nội bộ Agent (Internal LangGraph Micro-Architecture)
Tất cả các Agent chính đều vận hành theo mô hình **Planner-Executor-Critic** khép kín trong LangGraph:

```mermaid
flowchart LR
    subgraph Agent_Internal_Graph ["🔄 LangGraph Workflow"]
        Start([Start]) --> Orch["🧭 Orchestrator\n(Sub-Agent 1)"]
        Orch --> Tools{🛠️ Tools Selection}
        
        Tools -- "Call" --> Exec["⚡ Tool Executor\n(n8n/Firecrawl/RAG)"]
        Exec --> Critic["⚖️ Critic Auditor\n(Sub-Agent 2)"]
        
        Critic -- "❌ REJECT\n(Feedback)" --> Orch
        Critic -- "✅ APPROVED" --> Synthesizer["✍️ Final Synthesizer"]
        
        Synthesizer --> End([End Response])
    end

    User([👤 User]) --> Start
    End --> User
```

---

## 🤖 Chi tiết các Sub-Agents

| Agent chính | Orchestrator (Sub-1) | Executor (Tools) | Critic (Sub-2) | Mục tiêu Sub-agent 2 |
|-------------|----------------------|------------------|----------------|----------------------|
| **Quy chế** | Regulation Planner | Hybrid RAG Engine | **Compliance Guard** | Đối soát bối cảnh SV |
| **Tuyển dụng** | Job Matcher | Search/Scraping | **Link Auditor** | Loại bỏ link rác/list |
| **Nghiên cứu** | Research Planner | Web/Knowledge | **Peer Reviewer** | Thẩm định độ học thuật |
| **Tư vấn ngành**| Career Profiler | Major Info Tools | **Career Mentor** | Đảm bảo tính định hướng |

---

## 🤖 Danh sách Agents (v5.0 - Academic Evolution)

| Agent | Kiến trúc | Chức năng chính |
|-------|----------|-----------------|
| 💼 **Job Agent** | Actor-Critic | Phân tích CV (**AI Cleaning**), tìm việc sạch, **loại bỏ link rác**. |
| 📋 **Regulation Agent** | Compliance Guard | Trả lời quy chế, **đối soát bối cảnh sinh viên**. |
| 🎓 **IT Study Agent** | Teacher-Guide | Trợ lý học tập CNTT, Multi-Agent **(Mentor - Reviewer)**. |
| 🔬 **Research Agent** | Research Lab | Tìm paper, **Peer Review** độ tin cậy của tài liệu khoa học. |
| ⚖️ **Plagiarism Agent** | Auditor | Kiểm tra đạo văn với **Hybrid Matching Metrics**. |
| 🗓️ **Event Agent** | Action-Oriented | Tra cứu và **Đăng ký sự kiện trực tuyến** với hình ảnh minh họa từ MinIO. |

---

## 📚 Quản lý Tri thức & Đối soát (New v5.0)

Hệ thống bổ sung 2 kho dữ liệu quan trọng phục vụ học tập và liêm chính học thuật:

### 1. IT Study Knowledge Base (`it_knowledge_base`)
- **Mục tiêu**: Lưu trữ toàn bộ giáo trình, bài giảng, đề thi CNTT của sinh viên.
- **Cơ chế**: Dữ liệu được cấu trúc hóa dưới dạng Markdown trước khi index để Agent Mentor có thể trích dẫn chính xác số trang/chương.

### 2. Academic Plagiarism Sources (`academic_sources`)
- **Mục tiêu**: Database chứa các đồ án, bài báo khoa học mẫu để đối soát.
- **Metrics Kiểm tra Đạo văn**:
    - **Semantic Overlap**: Sử dụng Vector Search để tìm các tài liệu có ý tưởng tương đồng.
    - **Exact String Alignment**: Sử dụng thuật toán `SequenceMatcher` để chỉ ra chính xác từng câu bị sao chép.
    - **Báo cáo 3 bảng**: Tổng quan (%), Danh sách nguồn, Chi tiết đoạn văn trùng lặp.

---

## ⚙️ Embedding Engine (Advanced RAG v4.0)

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
        Orchestrator Synthesis ◄─► Critic Validation
              │
              ▼
        format_rag_context() → Final Output
```

**Cải tiến Mới (v4.0)**: 
- **Actor-Critic Loops**: Mọi kết quả tìm kiếm/tư vấn đều phải qua ít nhất 1 vòng phản biện nội bộ.
- **Self-Correction**: Hệ thống tự động sửa query tìm kiếm nếu kết quả RAG không đạt chuẩn chất lượng.
- **Chống Hallucination**: Critic node có nhiệm vụ phát hiện và ngăn chặn LLM bịa đặt thông tin không có trong context.

**Overhead**: chỉ +3ms so với semantic thuần — **không làm chậm response**.

---

## 🔀 n8n Automation 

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

## 📊 Hệ thống Giám sát & Quản trị (v6.0)

Hệ thống được thiết kế với sự phân tách trách nhiệm (Separation of Concerns):

### 1. React Admin Portal (Business/CRUD Layer)
Tích hợp trực tiếp tại `client/alothanh`, tập trung vào quản lý thực thể:
- **User Management (CRUD)**: Quản lý thông tin sinh viên, phân quyền (Admin/Student).
- **Event & Scholarship CRUD**: Quản trị viên trực tiếp tạo/sửa/xóa các sự kiện và học bổng.
- **Application Oversight**: Xem chi tiết các đơn đăng ký sự kiện và học bổng từ sinh viên.

### 2. Streamlit Analytics (Technical/Optimization Layer)
Dành cho việc đánh giá hiệu năng AI và tối ưu hóa hệ thống:
- **Token & Cost Analytics**: Theo dõi chi phí thực tế, dự báo ngân sách API.
- **Agent Performance Monitoring**: Thống kê `Avg Latency`, `Success Rate` và lỗi của từng Agent.
- **RAG Analytics**: Đánh giá độ chính xác của Vector Search, các truy vấn không có kết quả để bổ sung tri thức.

---

## 📅 Lộ trình Phát triển Tiếp theo (Roadmap 2026)

### Giai đoạn 2: Full CRUD & Admin Portal (Hiện tại)
- [ ] Triển khai CRUD Người dùng (Thêm/Sửa/Xóa sinh viên) trên React.
- [ ] Xây dựng giao diện Quản lý Sự kiện (Admin tạo sự kiện mới).
- [ ] Tích hợp bảo mật JWT và Phân quyền (RBAC) cho khu vực Admin.

### Giai đoạn 3: Advanced Analytics & Agent Feedback
- [ ] Ghi nhận Feedback (Thích/Không thích) từ người dùng để hiển thị trong Streamlit.
- [ ] Xây dựng Dashboard so sánh chi phí giữa các mô hình (GPT-4o vs GPT-4o-mini).
- [ ] Tự động cảnh báo qua Telegram khi chi phí vượt ngưỡng hoặc Agent gặp lỗi liên tục.

### Giai đoạn 4: Hoàn thiện & Fix lỗi Agent
- **Scholarship Agent**: Hoàn thiện form đăng ký học bổng và lưu trữ hồ sơ.
- **IT Study Agent**: Tối ưu hóa luồng Mentor-Reviewer để trả lời chính xác mã nguồn.
- **Job Agent**: Cải thiện thuật toán Matching và bộ lọc link rác (AI Auditor).

### Giai đoạn 5: Tối ưu & Đóng gói
- [ ] Tối ưu tốc độ RAG với Hybrid Search (BM25 + Vector).
- [ ] Hoàn thiện tài liệu hướng dẫn sử dụng và báo cáo đồ án.

---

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
    participant FE as ReactJS (Frontend)
    participant BE as FastAPI (Server)
    participant FP as 📝 FileParser (Service)
    participant DC as 🧠 DataCleaner (AI Service)
    participant EE as ⚡ EmbeddingEngine (Service)
    participant LG as 🤖 Job Agent (LangGraph)

    U->>FE: Upload CV + Input Query
    FE->>BE: POST /agents/job/evaluate/stream
    
    rect rgb(240, 240, 240)
    Note over BE, EE: High-End CV Processing Pipeline (Sequential)
    BE->>FP: extract_text_from_bytes(file)
    FP-->>BE: Raw Text (PaddleOCR fallback for scans)
    BE->>DC: clean_text_to_markdown_with_llm(raw_text)
    DC-->>BE: Structured Markdown (AI Cleaned)
    BE->>EE: ingest_text_to_collection(user_cv_cache)
    EE-->>BE: Chunks indexed in ChromaDB
    end

    BE->>LG: Invoke agent(cv_markdown, query)
    Note over LG: Actor-Critic Loop (Search -> Scrape -> Critique)
    LG-->>BE: Stream tokens (SSE)
    BE-->>FE: SSE Stream
    FE-->>U: Hiển thị kết quả đánh giá chi tiết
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

*Multi-Agent Global Ecosystem v4.0 — Học viện Ngân hàng 2026*
