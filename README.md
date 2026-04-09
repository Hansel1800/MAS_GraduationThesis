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

## 🏗️ Kiến trúc Hệ thống Tổng quan (Multi-Agent Architecture)

Hệ thống được thiết kế theo mô hình kiến trúc phân lớp (Layered Architecture), kết hợp kỹ thuật **Advanced RAG** (Retrieval-Augmented Generation) và hệ sinh thái đa tác nhân **LangGraph**.

### 1. Sơ đồ Kiến trúc Phân lớp (Layered Architecture)

```mermaid
flowchart TD
    %% Định nghĩa các lớp
    subgraph UserLayer ["👤 Tầng Người Dùng"]
        FE["Giao diện\n(ReactJS + Vite)"]
    end

    subgraph FastAPILayer ["⚙️ Tầng API & Xử lý (FastAPI)"]
        ChatCtr["Chat Controller\n(SSE Streaming /chats/messages)"]
        Router["Sys_Router\n(Phân loại Agent)"]
        Parser["CV/File Parser & Prompt Builder"]
        Embedder["Embedding Engine\n(OpenAI)"]
    end

    subgraph AgentLayer ["🧠 Tầng Sinh Ngôn Ngữ & LLMs (LangGraph)"]
        JobAgent["💼 Job Multi-Agent\n(Tìm việc/Phân tích CV)"]
        RegAgent["📋 Regulation Agent\n(Tư vấn quy chế)"]
        ScholarAgent["🎓 Scholarship Agent\n(Học bổng)"]
        ResearchAgent["🔬 Research Agent\n(Nghiên cứu KH)"]
        PlagAgent["⚖️ Plagiarism Agent\n(Kiểm tra đạo văn)"]
        ITAgent["💻 IT Study Agent\n(Gia sư CNTT)"]
    end

    subgraph KnowledgeLayer ["📚 Tầng Tri thức Vector (RAG)"]
        Chroma[(ChromaDB\n7 Collections riêng biệt)]
        BM25[(In-memory BM25\nRe-ranking)]
    end

    subgraph DataLayer ["🗄️ Tầng Dữ liệu & Lưu trữ (Backend)"]
        Postgres[(PostgreSQL DB\nLưu Session, User, Log)]
        MinIO[(MinIO Object Storage\nLưu File vật lý)]
        n8n["n8n Webhook\n(Gửi Email/Crawl Web)"]
    end

    %% Luồng chạy
    FE -- "POST /messages\n(JSON/FormData)" --> ChatCtr
    ChatCtr --> Router
    Router -- "Điều hướng" --> AgentLayer
    
    FE -- "Upload CV/Files" --> Parser
    Parser -- "Upload Bytes" --> MinIO
    
    AgentLayer -- "Truy vấn/Retrieve" --> Embedder
    Embedder -- "Vector Similarity" --> BM25
    BM25 -- "Top-K Chunks" --> Chroma
    
    AgentLayer -- "Persistence" --> Postgres
    JobAgent -- "Gửi Cover Letter" --> n8n
```

### 2. Biểu đồ Lớp chi tiết các Agent (Class Diagram)

Sơ đồ mô tả chi tiết chức năng Tool/Method mà mỗi con Agent sở hữu để phục vụ riêng cho Agent đó:

```mermaid
classDiagram
    class SystemRouter {
        +route_query(query: str) AgentType
        +validate_agent_status() bool
    }
    
    class BavJobAgent {
        <<Actor-Critic>>
        +SearchJobsTool(query)
        +ScrapeAndIndexJDTool(url)
        +SearchIndexedJDsTool(query)
        +SendCVToHRTool(email, cover_letter)
        -stream_evaluate_cv_vs_jd()
    }
    
    class BavRegulationAgent {
        <<RAG-based>>
        +SearchRegulationsTool(query)
        -stream_agent_response()
    }
    
    class PlagiarismAgent {
        <<Auditor>>
        +CheckPlagiarismTool(text)
        -compute_semantic_overlap()
        -sequence_matcher()
    }
    
    class ITStudyAgent {
        <<Mentor>>
        +SearchITKnowledgeTool(query)
        +CodeReviewTool(code)
    }
    
    class ScholarshipAgent {
        <<Action-Oriented>>
        +SearchScholarshipsTool(query)
        +RegisterScholarshipTool(form_data)
    }
    
    class ResearchAgent {
        <<Research Lab>>
        +SearchAcademicPaperTool(query)
        +SummarizePaperTool(paper_id)
        +PeerReviewTool(manuscript)
    }

    SystemRouter --> BavJobAgent : Routes to
    SystemRouter --> BavRegulationAgent
    SystemRouter --> PlagiarismAgent
    SystemRouter --> ITStudyAgent
    SystemRouter --> ScholarshipAgent
    SystemRouter --> ResearchAgent
```

### 3. Sơ đồ Hoạt động Chi tiết từng Multi-Agent (Workflow Flowcharts)

Để đảm bảo kết quả chính xác, mỗi Agent đều đóng vai trò như một hệ sinh thái thu nhỏ với nhiều Sub-Agents kiểm duyệt chéo lẫn nhau (Mô hình **Actor-Critic** trong LangGraph).

#### 3.1. 💼 Job Multi-Agent (Tư vấn Việc làm & Tuyển dụng)
```mermaid
flowchart TD
    User([Khách hàng / Sinh viên]) --> Input[Nhập JD hoặc Yêu cầu tìm việc]
    Input --> Planner["🧭 Orchestrator / Planner\n(Lập kế hoạch)"]
    
    Planner --> ToolSearch["🛠️ Tool: SearchJobs\n(Tìm 5-10 việc trên mạng)"]
    Planner --> ToolScrape["🛠️ Tool: Scrape & Index\n(Cào chi tiết JD qua n8n & Lưu ChromaDB)"]
    
    ToolSearch --> Critic["⚖️ Critic Auditor\n(Kiểm duyệt viên)"]
    ToolScrape --> Critic
    
    Critic -- "❌ Link lỗi / Web rác" --> Feedback["Gửi Feedback bắt tìm lại"]
    Feedback --> Planner
    
    Critic -- "✅ JD Hợp lệ" --> Matcher["🧠 CV Matcher\n(So khớp CV gốc của User với JD)"]
    Matcher --> SendEmail["📧 Tool: SendCVToHR\n(Kích hoạt n8n gửi Email tự động)"]
    
    SendEmail --> Output([Trả kết quả cho người dùng])
```

#### 3.2. ⚖️ Plagiarism Multi-Agent (Kiểm tra Liêm chính Học thuật)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Upload Đồ án / Bài báo]
    Input --> Extract["Trích xuất Text\n(Loại bỏ nhiễu)"]
    
    Extract --> Semantic["🔍 Semantic Overlap Matcher\n(Tìm top tài liệu giống ý nghĩa trên ChromaDB)"]
    Extract --> Sequence["✍️ Exact String Alignment\n(Dò từng câu chữ giống hệt bằng SequenceMatcher)"]
    
    Semantic --> Synthesizer["📊 Báo cáo Đạo Văn (Aggregator)"]
    Sequence --> Synthesizer
    
    Synthesizer --> Report["Tạo JSON Cấu trúc\n(Bôi đỏ câu vi phạm)"]
    Report --> Output([Hiển thị Bảng Thống kê lên UI])
```

#### 3.3. 🔬 Research Multi-Agent (Nghiên cứu Khoa học)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Tìm kiếm Paper hoặc Review Bài Viết]
    Input --> Planner["🧭 Research Orchestrator"]
    
    Planner --> ToolTavily["🛠️ Tool: Web Academic Search\n(Tìm trên Arxiv, Semantic Scholar)"]
    Planner --> ToolRAG["🛠️ Tool: ChromaDB RAG\n(Truy vấn DB nội bộ)"]
    
    ToolTavily --> Reviewer["⚖️ Peer Reviewer Auditor\n(Đánh giá logic và độ tin cậy của Nguồn)"]
    ToolRAG --> Reviewer
    
    Reviewer -- "❌ Nguồn kém uy tín" --> Refine["Tìm kiếm Nguồn khác"]
    Refine --> Planner
    
    Reviewer -- "✅ Nguồn chuẩn" --> Summary["✍️ Cấu trúc hóa Báo cáo (Tóm tắt Paper/Mock Review)"]
    Summary --> Output([Trả Báo cáo chi tiết])
```

#### 3.4. 📋 Regulation Multi-Agent (Quy chế & Thủ tục Hành chính)
```mermaid
flowchart TD
    User([Sinh viên Học viện]) --> Input[Hỏi Quy chế / Điểm số / Lịch thi / Tín chỉ]
    Input --> Planner["🧭 Regulation Orchestrator\n(Người điều phối)"]
    
    Planner --> ToolRAG["🛠️ Tool: ChromaDB RAG\n(Search Sổ tay SV, Khung chương trình)"]
    ToolRAG --> Critic["⚖️ Compliance Guard Auditor\n(Kiểm soát chuẩn mực)"]
    
    Critic -- "❌ Thiếu bối cảnh" --> Feedback["Gửi Feedback\n(Ví dụ: Hỏi lại SV thuộc Khóa/Ngành nào)"]
    Feedback --> Planner
    
    Critic -- "✅ Đủ điều kiện" --> Synthesizer["✍️ Rule Synthesizer"]
    Synthesizer --> Output([Trả lời rõ ràng kèm Trích dẫn Điều/Mục/Khoản luật])
```

#### 3.5. 💻 IT Study Multi-Agent (Gia sư Khoa CNTT)
```mermaid
flowchart TD
    User([Sinh viên CNTT]) --> Input[Hỏi bài tập / Sửa lỗi Bug / Tìm Slide/Lab]
    Input --> Planner["🧭 IT Mentor Orchestrator"]
    
    Planner --> ToolSearch["🛠️ Tool: Search IT Knowledge\n(Tra cứu Slide/Tài liệu nội bộ Khoa)"]
    Planner --> ToolCode["🛠️ Tool: Code Review / Debug\n(Phân tích Logic/Cú pháp code)"]
    
    ToolSearch --> Synthesizer["✍️ Pedagogical Synthesizer\n(Đóng vai Giảng viên Hướng dẫn)"]
    ToolCode --> Synthesizer
    
    Synthesizer --> Output([Giải thích theo phương pháp Socratic + Kèm Code Mẫu])
```

#### 3.6. 🎓 Scholarship & Event Agent (Nghiệp vụ Đăng ký & Học bổng)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Tìm Học bổng / Xem Sự kiện Sắp diễn ra]
    Input --> Planner["🧭 Action-Oriented Orchestrator"]
    
    Planner --> ToolSearch["🛠️ Tool: Search Active Records\n(Quét các Sự kiện/Học bổng chưa hết hạn)"]
    ToolSearch --> Condition["🧠 Eligibility Matcher\n(Đánh giá GPA/Tiêu chí của SV)"]
    
    Condition --> ToolForm["🛠️ Tool: Call Form Link / Render Button\n(Kích hoạt Nút Đăng ký Mở Popup UI)"]
    ToolForm --> Output([Hiển thị Bảng tóm tắt + Render Nút 'Ứng tuyển ngay' bên ReactJS])
```

---

## 🤖 Bảng Tổng hợp Bộ Kỹ năng từng Agent

| Agent | Kiến trúc | Cơ sở Tri thức (DB) | Kỹ năng nổi bật (Tools) |
|-------|----------|----------------------|-----------------|
| 📋 **Regulation** | Compliance Guard | `hvnh_knowledge_base` | Truy vấn quy chế, sinh viên đối soát bối cảnh. |
| 🎓 **Scholarship** | Action-Oriented | `hvnh_scholarships` | Tìm lộ trình xét học bổng, Gọi Form đăng ký. |
| 🔬 **Research** | Research Lab | `nghien_cuu_khoa_hoc` | Tìm Paper, Peer Review/Mock Review bài báo. |
| 💼 **Job** | Actor-Critic | `job_jd_cache` | Cào JD tự động (n8n), Phân tích độ khớp CV, Gửi Email HR tự động. |
| 🎓 **IT Study** | Teacher-Guide | `it_knowledge_base` | Truy vấn File giáo trình/Lab, Phân tích Source code. |
| ⚖️ **Plagiarism** | Multi-step Auditor| `academic_sources` | Check Semantic Overlap, sinh bảng Report Bôi màu câu trùng lặp. |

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

## 🔄 Data Pipeline — Kiểm soát luồng xử lý dữ liệu (NEW v6.0)

Toàn bộ dữ liệu từ mọi nguồn đều đi qua pipeline thống nhất tại `server/services/data_pipeline.py`:

```
                    ┌─────────────────────────────────────────────────────────┐
  Source            │  data_pipeline.py (Unified Pipeline)                   │
  ──────            │                                                        │
  PDF/DOCX/Image ──►│  Stage 1: EXTRACT (file_parser + PaddleOCR fallback)   │
  HTML crawl    ──►│  Stage 2: CLEAN   (data_cleaner regex → Markdown)      │
  n8n webhook   ──►│  Stage 3: CHUNK   (embedding_engine.chunk_text)        │
  Manual upload ──►│  Stage 4: ⏸️ PREVIEW / REVIEW ← Admin xem trước       │
                    │  Stage 5: COMMIT  (embed_and_upsert → ChromaDB)        │
                    └─────────────────────────────────────────────────────────┘
```

### API Endpoints Pipeline

| Endpoint | Method | Mô tả |
|----------|--------|--------|
| `/api/v1/pipeline/preview` | POST | Upload file → preview (chưa lưu vào ChromaDB) |
| `/api/v1/pipeline/commit` | POST | Xác nhận commit pipeline → ChromaDB |
| `/api/v1/pipeline/quick-ingest` | POST | Pipeline nhanh (preview + commit 1 bước) |
| `/api/v1/pipeline/collections` | GET | Liệt kê tất cả ChromaDB collections + stats |
| `/api/v1/pipeline/pending` | GET | Các pipeline đang chờ commit |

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
        format_rag_context() → Final Output
```

**Overhead**: chỉ +3ms so với semantic thuần.

---

## 🔀 n8n Automation — Chi tiết 2 Workflow

> **n8n** tại `https://scraping.n8nBAV.space` — bộ điều phối trung tâm tự động phát hiện, xử lý và đẩy dữ liệu mới vào hệ thống AI.

---

### Workflow 1 — "Luồng lấy dữ liệu từ BAV" (Schedule Trigger)

Tự động crawl dữ liệu từ 4 nguồn HVNH mỗi 12 giờ, merge kết quả, validate preview rồi thông báo Telegram.

```mermaid
flowchart LR
    ST(["⏰ Schedule Trigger\nmỗi 12h"])

    ST --> CQC["🌐 Crawl quy chế\nPOST /deep-crawl-regulations\ndoc_type=quy_che"]
    ST --> CTB["🌐 Crawl thông báo\nPOST /deep-crawl-regulations\ndoc_type=thong_bao"]
    ST --> CHB["🌐 Crawl học bổng\nPOST /deep-crawl-regulations\ndoc_type=scholarship"]
    ST --> CNCKH["🌐 Crawl NCKH\nPOST /deep-crawl-regulations\ndoc_type=research"]

    CQC --> MG["🔗 Merge\nappend"]
    CTB --> MG
    CHB --> MG
    CNCKH --> MG

    MG --> VP["🧠 validate and preview\nCode Node"]
    VP --> IF{"🔍 IF\ntotal_new > 0?"}
    IF -->|True| TG["📱 Send a text message\nTelegram Bot"]
    IF -->|False| END(["No-op"])
```

**Cấu hình từng node:**

| Node | URL / Config | Body |
|------|-------------|------|
| **Crawl quy chế** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/pdt/vn/qdhvnh", "doc_type": "quy_che", "max_articles": 30}` |
| **Crawl thông báo** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/pdt/vn/tbnv", "doc_type": "thong_bao", "max_articles": 20}` |
| **Crawl học bổng** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/ctsv/vn/hocbong", "doc_type": "scholarship", "max_articles": 15}` |
| **Crawl NCKH** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/vncn/vn/nckh", "doc_type": "research", "max_articles": 15}` |
| **Merge** | Mode: `Append` | Gộp output 4 nhánh thành 1 mảng |
| **validate and preview** | Code Node (JavaScript) | Đếm `total_new`, tạo summary text |
| **IF** | `{{ $json.total_new }} > 0` | |
| **Telegram** | `sendMessage` | Gửi danh sách tài liệu mới |

**validate and preview — Code Node:**
```javascript
const items = $input.all();
let total_new = 0;
let docs = [];
for (const item of items) {
  const data = item.json;
  if (data.total_new) total_new += data.total_new;
  if (data.new_docs) docs.push(...data.new_docs);
}
return [{
  json: {
    total_new,
    new_docs: docs,
    summary: docs.map((d, i) => `${i+1}. ${d.title}\n   🔗 ${d.url}`).join('\n\n'),
    checked_at: new Date().toISOString()
  }
}];
```

---

### Workflow 2 — "Luồng lấy dữ liệu và lưu vào ChromaDB và PostgreSQL" (Webhook)

Khi user hoặc agent gửi URL tuyển dụng → Firecrawl scrape → clean → index vào ChromaDB + PostgreSQL.

```mermaid
flowchart LR
    WH(["📩 Trigger nhận request\nWebhook POST"])
    SC["🕷️ Scrape data using\nfirecrawl\nPOST https://api.firecrawl.dev/..."]
    CD["🧠 Code in JavaScript\nClean + Extract fields\ntitle, salary, hr_email, deadline"]
    IN["⚡ FastAPI Index DB and\nChromaDB\nPOST /agents/job/ingest"]
    TG["📱 Thông báo khi có job\nTelegram sendMessage"]

    WH --> SC --> CD --> IN
    CD --> TG
```

**Cấu hình từng node:**

| Node | Config |
|------|--------|
| **Trigger** | Webhook URL: `https://scraping.n8nBAV.space/webhook/scrape-jd` |
| **Firecrawl** | `POST https://api.firecrawl.dev/v1/scrape` + API Key, body: `{"url": "{{$json.url}}", "formats": ["markdown"]}` |
| **Code** | Extract title, salary, hr_email, hr_phone, deadline từ markdown |
| **FastAPI** | `POST https://{ngrok}/api/v1/agents/job/ingest` body chứa cleaned data |
| **Telegram** | Gửi thông báo tìm thấy JD mới |

**Code Node — Clean & Extract:**
```javascript
const md = $input.item.json.data?.markdown || '';

// Extract fields
const title = md.split('\n').find(l => l.trim().length > 5)?.replace(/^#+\s*/, '') || 'Unknown';
const emailMatch = md.match(/[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}/);
const phoneMatch = md.match(/(?:0|\+84)[3-9]\d{8}/);
const salaryMatch = md.match(/(?:lương|salary|thu nhập)[:\s]*([^\n]{5,60})/i);
const deadlineMatch = md.match(/(?:hạn nộp|deadline|hết hạn)[:\s]*([^\n]{5,40})/i);

return [{
  json: {
    jd_text: md.substring(0, 5000),
    title: title.substring(0, 200),
    hr_email: emailMatch?.[0] || null,
    hr_phone: phoneMatch?.[0] || null,
    salary: salaryMatch?.[1]?.trim() || null,
    deadline: deadlineMatch?.[1]?.trim() || null,
  }
}];
```

---

## 📊 Hệ thống Giám sát & Quản trị

### 1. React Admin Portal — `client/alothanh` (route `/admin`)
- User CRUD, Event & Scholarship CRUD, Application Oversight

### 2. Streamlit Analytics — `dashboard/monitor.py` (port 8501)
- Token & Cost Analytics, Agent Performance, RAG Analytics

---

## ✅ Hành động tiếp theo bạn cần làm (Next Steps)

### Bước 1: Kiểm tra n8n Workflow 1 hoạt động đúng

1. **Mở n8n** tại `https://scraping.n8nBAV.space`
2. **Workflow 1 "Luồng lấy dữ liệu từ BAV"** — cập nhật lại URL trong 4 node crawl:
   ```
   URL = https://{ngrok-url-moi}/api/v1/agents/regulation/admin/deep-crawl-regulations
   ```
   *(Lấy ngrok URL mới từ terminal khi chạy `start_all.bat`)*
3. **Chạy test bằng tay**: Click "Execute Workflow" → xem kết quả từng node
4. **Kiểm tra Telegram**: Bot có gửi message không?

### Bước 2: Kiểm tra n8n Workflow 2 (Scrape JD)

1. **Workflow 2 "Luồng lấy dữ liệu và lưu vào ChromaDB"** — cập nhật URL node "FastAPI Index":
   ```
   URL = https://{ngrok-url-moi}/api/v1/agents/job/ingest
   ```
2. **Test**: Gửi POST request thử:
   ```bash
   curl -X POST https://scraping.n8nBAV.space/webhook/scrape-jd \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.topcv.vn/viec-lam/...", "company": "VCB"}'
   ```

### Bước 3: Nạp dữ liệu đầy đủ vào từng Agent

Chạy các script seed dữ liệu mẫu (cần ChromaDB đang chạy):

```powershell
# Terminal 1: Đảm bảo backend đang chạy
$env:PYTHONPATH="d:\Graduation_Thesis"

# Seed sự kiện
python -m server.services.event_ingest

# Seed học bổng  
python -m server.services.scholarship_ingest

# Deep crawl quy chế (lần đầu)
curl -X POST http://localhost:8000/api/v1/agents/regulation/admin/deep-crawl-regulations \
  -H "Content-Type: application/json" \
  -d '{"dry_run": false, "max_articles": 30}'

# Kiểm tra collections đã có dữ liệu
curl http://localhost:8000/api/v1/pipeline/collections
```

### Bước 4: Test Data Pipeline mới (Preview trước khi Commit)

Upload file PDF qua endpoint mới:
```bash
# Preview (chưa lưu)
curl -X POST http://localhost:8000/api/v1/pipeline/preview \
  -F "file=@path/to/document.pdf" \
  -F "collection=hvnh_knowledge_base" \
  -F "doc_type=quy_che"

# Kết quả trả về pipeline_id + chunks preview
# Nếu OK → commit:
curl -X POST http://localhost:8000/api/v1/pipeline/commit \
  -F "pipeline_id=abc123def456"
```

### Bước 5: Tối ưu từng Agent

| Ưu tiên | Agent | Việc cần làm |
|---------|-------|-------------|
| 🔴 Cao | **Regulation** | Deep crawl tất cả trang quy chế, thông báo HVNH |
| 🔴 Cao | **Event** | Chạy seed + kết nối Admin CRUD |
| 🟡 Trung bình | **Scholarship** | Chạy seed + test form đăng ký |
| 🟡 Trung bình | **Job** | Test luồng Firecrawl scrape qua n8n |
| 🟢 Thấp | **Research** | Test document_processor với tài liệu thật |
| 🟢 Thấp | **IT Study** | Upload giáo trình CNTT vào `it_knowledge_base` |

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
│   │   ├── bav_regulation_agent.py     # Quy chế HVNH
│   │   ├── bav_research_agent.py       # Nghiên cứu khoa học
│   │   ├── bav_job_agent.py            # CV + job matching
│   │   ├── bav_event_agent.py          # Sự kiện & hội thảo
│   │   ├── bav_scholarship_agent.py    # Học bổng sinh viên
│   │   ├── bav_it_study_agent.py       # Hỗ trợ học tập CNTT
│   │   ├── bav_plagiarism_agent.py     # Kiểm tra đạo văn
│   │   └── bav_router_agent.py         # LLM Router điều phối
│   ├── routers/
│   │   ├── bav_regulation_router.py    # +deep-crawl + notify
│   │   ├── bav_job_router.py
│   │   ├── bav_event_router.py
│   │   ├── bav_scholarship_router.py
│   │   ├── data_pipeline_router.py     # ✨ NEW: Preview/Commit pipeline
│   │   ├── chat_history_router.py
│   │   └── auth_router.py
│   ├── services/
│   │   ├── data_pipeline.py            # ✨ NEW: Unified pipeline orchestration
│   │   ├── deep_crawl_regulation.py    # Crawl listing→article→PDF
│   │   ├── file_parser.py              # PDF/DOCX/Image + PaddleOCR
│   │   ├── data_cleaner.py             # Regex + LLM cleaning
│   │   ├── embedding_engine.py         # ChromaDB chunk + BM25 + RRF
│   │   ├── chromadb_sync.py            # Admin CRUD → ChromaDB sync
│   │   ├── event_ingest.py             # Seed data sự kiện
│   │   ├── scholarship_ingest.py       # Seed data học bổng
│   │   └── job_indexer.py              # JD scrape + index
│   ├── data/
│   │   ├── hvnh_urls.py
│   │   └── hvnh_majors.py
│   ├── core/
│   └── main.py
├── client/alothanh/
│   └── src/
│       ├── components/
│       │   ├── Sidebar.tsx              # ✨ Three-dot menu per agent
│       │   ├── ChatHistoryModal.tsx     # ✨ NEW: Chat history modal
│       │   ├── MainChat.tsx
│       │   └── ChatInput.tsx
│       ├── pages/App.tsx
│       └── apis/chatApi.tsx
├── storage/data/                        # Raw + processed files (hậu kiểm)
├── docker-compose.yml
├── start_all.bat                        # ✨ Auto clear cache + start all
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

*Multi-Agent Global Ecosystem v6.0 — Học viện Ngân hàng 2026*

---

## 📋 Changelog — 09/04/2026 (Phiên làm việc hôm nay)

### ✅ Những gì đã thực hiện

#### 1. 🗄️ MinIO Integration — Lưu trữ file gốc song song ChromaDB
Tất cả 3 admin ingest endpoints giờ đây **tự động upload file lên MinIO** trước khi embed vào ChromaDB.

| Agent | Bucket MinIO | Collection ChromaDB |
|-------|-------------|---------------------|
| IT Study | `it-materials` | `it_knowledge_base` |
| Plagiarism | `academic-sources` | `academic_sources` |
| Research NCKH | `research-papers` | `nghien_cuu_khoa_hoc` |

**Files đã sửa:**
- `server/core/minio_client.py` — Thêm method `upload_bytes()` cho upload từ memory
- `server/routers/it_study_router.py` — Admin ingest: lưu MinIO → embed ChromaDB
- `server/routers/bav_plagiarism_router.py` — Admin ingest: lưu MinIO → embed ChromaDB
- `server/routers/bav_research_router.py` — Thêm mới endpoint `POST /admin/ingest` + MinIO

#### 2. 📚 Seed Dữ liệu Học bổng
Đã seed thành công 6 học bổng thật 2026 vào `hvnh_scholarships`:
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
python -m server.services.scholarship_ingest
# Output: ✅ Thành công: 6 | Thất bại: 0
```

#### 3. 🔐 Fix Login "Not Found"
**Root cause:** Frontend gọi `http://localhost:8000/auth/login` (thiếu `/api/v1` prefix).

**File đã sửa:** `client/alothanh/src/pages/Login.tsx`
```tsx
// TRƯỚC (sai — 404)
const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

// SAU (đúng — 200 OK)
const API_BASE = (process.env.REACT_APP_API_URL || "http://localhost:8000") + "/api/v1";
```

#### 4. 🔀 Fix Frontend Proxy — HTTP 404 khi gọi API
**Root cause:** `package.json` không có `"proxy"` field → relative URL `/api/v1/...` không được forward tới backend.

**Giải pháp:** Tạo `client/alothanh/src/setupProxy.js` (thay vì dùng `"proxy"` trong `package.json` gây bug với react-scripts 5.x):
```js
// client/alothanh/src/setupProxy.js
const { createProxyMiddleware } = require("http-proxy-middleware");
module.exports = function(app) {
  app.use("/api/v1", createProxyMiddleware({
    target: "http://localhost:8000",
    changeOrigin: true,
  }));
};
```

#### 5. ⚡ Tối ưu Job Agent — Giảm thời gian chờ
**Vấn đề:** Critic quá strict → reject aggregator sites → retry 3 lần → user chờ ~20s.

**Files đã sửa:** `server/agents/bav_job_agent.py`
- Nới lỏng `CRITIC_PROMPT`: chỉ REJECT nếu TẤT CẢ kết quả là aggregator
- Giảm max retry: `3 lần → 1 lần` (tiết kiệm ~10-15s)
- Thêm `friendly_message` trong `tool_start` events

**File đã sửa:** `client/alothanh/src/apis/chatApi.tsx`
- Xử lý `tool_start` event → hiển thị loading message thân thiện:
  - `🔍 Đang tìm kiếm việc làm phù hợp...`
  - `📄 Đang đọc chi tiết Job Description...`
  - `🧠 Đang phân tích độ phù hợp CV...`

---

## 🚀 Hướng dẫn DevOps — Deploy các thay đổi

### Bước 1: Pull code mới nhất (nếu dùng Git)
```bash
git pull origin main
# hoặc branch của bạn
```

### Bước 2: Restart Backend (bắt buộc)
Backend đọc lại code khi restart — không cần build:
```powershell
# Dừng backend cũ (Ctrl+C), sau đó:
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py
```
> ⚠️ **Quan trọng**: MinIO phải đang chạy! Kiểm tra `docker compose ps`.

### Bước 3: Restart Frontend (bắt buộc do thay đổi proxy)
`setupProxy.js` chỉ có hiệu lực khi **restart** react-scripts (hot-reload không đủ):
```powershell
# 1. Dừng npm start (Ctrl+C)
# 2. Chạy lại từ đúng thư mục:
cd d:\Graduation_Thesis\client\alothanh
npm start
```
> ✅ Proxy tự động forward `/api/v1/*` → `http://localhost:8000`

### Bước 4: Tạo MinIO Buckets (lần đầu deploy)
Buckets sẽ tự tạo khi upload lần đầu (code có `create_bucket_if_not_exists`), tuy nhiên có thể tạo thủ công qua MinIO Console `http://localhost:9001`:

| Bucket | Access Policy |
|--------|---------------|
| `it-materials` | private |
| `academic-sources` | private |
| `research-papers` | private |

Hoặc tạo qua API:
```bash
# Upload thử để trigger tự tạo bucket
curl -X POST http://localhost:8000/api/v1/agents/it-study/admin/ingest \
  -F "file=@test.pdf" \
  -F "subject=test" \
  -F "doc_type=giao_trinh"
```

### Bước 5: Upload tài liệu theo từng Agent

**IT Study — Upload giáo trình:**
```bash
curl -X POST http://localhost:8000/api/v1/agents/it-study/admin/ingest \
  -F "file=@GiaoTrinhLTHDT.pdf" \
  -F "subject=lap_trinh_huong_doi_tuong" \
  -F "doc_type=giao_trinh"
```

**Plagiarism — Upload tài liệu đối soát:**
```bash
curl -X POST http://localhost:8000/api/v1/agents/plagiarism/admin/ingest \
  -F "file=@DoAnMau.pdf" \
  -F "source_type=do_an" \
  -F "author=Nguyen Van A" \
  -F "year=2025"
```

**Research NCKH — Upload bài báo (mới):**
```bash
curl -X POST http://localhost:8000/api/v1/agents/research/admin/ingest \
  -F "file=@BaiBaoFintech.pdf" \
  -F "title=Tac dong cua Fintech den NHTM" \
  -F "author=Nguyen Van B" \
  -F "year=2025" \
  -F "topic=fintech" \
  -F "doc_type=research_paper"
```

**Hoặc upload cả folder bằng script:**
```powershell
# Upload folder IT Study
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe scripts\upload_folder.py `
  --agent it_study `
  --folder "D:\TaiLieu\CNTT" `
  --recursive

# Upload folder NCKH (sẽ update script)
d:\Graduation_Thesis\.venv\Scripts\python.exe scripts\upload_folder.py `
  --agent plagiarism `
  --folder "D:\TaiLieu\DoAn"
```

### Bước 6: Seed dữ liệu học bổng
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe -m server.services.scholarship_ingest
```

### Bước 7: Kiểm tra toàn bộ hệ thống
```powershell
# Kiểm tra backend healthy
curl http://localhost:8000/health

# Kiểm tra tất cả collections ChromaDB
curl http://localhost:8000/api/v1/pipeline/collections

# Kiểm tra MinIO buckets (qua Admin UI)
# Truy cập: http://localhost:9001
# Login: minioadmin / minioadmin
```

### Bước 8: Xem Dashboard Giám sát
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\streamlit.exe run dashboard\monitor.py
# Truy cập: http://localhost:8501
```

### Checklist Deploy ✅

```
□ Docker services đang chạy (ChromaDB, PostgreSQL, MinIO)
□ Backend restart sau khi pull code
□ Frontend restart để apply proxy mới (setupProxy.js)
□ Buckets MinIO đã tạo (it-materials, academic-sources, research-papers)
□ Học bổng đã seed (scholarship_ingest.py)
□ Tài liệu IT Study đã upload vào it_knowledge_base
□ Tài liệu đối soát đã upload vào academic_sources
□ Dashboard hiển thị số chunks > 0 cho tất cả collections
□ Test login với sinh viên: b.tt23@hvnh.edu.vn / Hvnh@2024
□ Test Job Agent với CV upload → không còn HTTP 404
```

---

### ⚠️ Lưu ý khi deploy lên Production / VPS

1. **Proxy chỉ dùng cho Development** — khi build production (`npm run build`), cần config Nginx reverse proxy:
```nginx
location /api/v1/ {
    proxy_pass http://localhost:8000/api/v1/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    # Cho SSE streaming:
    proxy_buffering off;
    proxy_cache off;
}
```

2. **MinIO production** — nên dùng presigned URLs thay vì expose trực tiếp:
```python
# Tạo presigned URL download (7 ngày)
url = minio_client.client.presigned_get_object("it-materials", "subject/file.pdf", expires=timedelta(days=7))
```

3. **Biến môi trường Frontend** — tạo `.env.production`:
```env
REACT_APP_API_URL=https://your-domain.com
```

---

*Cập nhật lần cuối: 09/04/2026 — v6.1*
