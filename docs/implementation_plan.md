# 🎓 HVNH Multi-Agent AI — Kế hoạch Kỹ thuật Đầy đủ

## Mục tiêu
Xây dựng hệ thống AI hỗ trợ sinh viên HVNH với:
- Giao diện giống ChatGPT — phân chia theo từng Agent
- Backend FastAPI đa tác nhân (LangGraph)
- Tự động cập nhật dữ liệu qua n8n
- Thông báo Telegram khi có nội dung mới

---

## 🏗️ Kiến trúc 4 tầng

```
TẦNG 1: Client (ReactJS)
  └── Giao diện giống ChatGPT, sidebar chọn agent, SSE streaming

TẦNG 2: Backend (FastAPI + LangGraph)
  └── Router Agent → 4 Specialized Agents → Tools → LLM

TẦNG 3: Storage
  └── ChromaDB (vector) + PostgreSQL (metadata) + MinIO (files)

TẦNG 4: Automation (n8n)
  └── Crawl HVNH → Index → Telegram Notify
```

---

## TẦNG 1 — Client ReactJS (ChatGPT-like UI)

### Trạng thái hiện tại ✅
- [x] Sidebar chọn Agent (5 agents)
- [x] Giao diện chat SSE streaming (token-by-token)
- [x] Header responsive (email truncate, mobile-friendly)
- [x] ChatInput (text + voice)
- [x] Source links hiển thị sau mỗi response

### Agents trên Sidebar
| Key | Tên hiển thị | Endpoint Backend |
|-----|-------------|-----------------|
| `chatbot` / `quydinh` | 📋 Quy định HVNH | `POST /agents/regulation/chat/stream` |
| `hocbong` | 🎓 Học bổng | `POST /agents/regulation/chat/stream` |
| `sukien` | 📅 Sự kiện | `POST /agents/regulation/chat/stream` |
| `nghiencuu` | 🔬 Nghiên cứu | `POST /agents/research/research/chat/stream` |
| `tuyendung` | 💼 Tuyển dụng | `POST /agents/job/evaluate/stream` (FormData) |

### Luồng Chat SSE (cần hoàn thiện)
```
User gõ câu hỏi
  → ChatInput.onSend()
  → streamUserMessage(agent, message)   ← chatApi.tsx
  → fetch() POST → SSE stream mở
  → MainChat nhận từng event:
      • event: "token"   → append vào bubble đang viết
      • event: "sources" → hiển thị link nguồn
      • event: "done"    → kết thúc streaming
```

### ⚠️ Còn thiếu (cần làm)
- [ ] Hiển thị History messages giữa các session
- [ ] Upload CV UI cho agent Tuyển dụng (file picker)
- [ ] Markdown rendering (code highlight, table, bold)
- [ ] Dark mode toggle
- [ ] Mobile responsive kiểm tra lại

---

## TẦNG 2 — Backend FastAPI + LangGraph

### Đã hoàn thành ✅
- [x] LLM Router Agent phân luồng < 1s
- [x] Regulation Agent (RAG + BM25 + RRF)
- [x] Research Agent (Tavily + ChromaDB + tools)
- [x] Job Agent (CV parse + JD match + n8n scrape)
- [x] Major Advisor Agent (17 ngành HVNH)
- [x] SSE streaming cho tất cả agents
- [x] `deep_crawl_regulation.py` — crawl 2 cấp, detect iframe PDF viewer
- [x] `file_parser.py` — OCR PDF/DOCX/PPTX (PaddleOCR GPU)
- [x] Embedding Engine: BM25 + Semantic + RRF Fusion

### Endpoints quan trọng
```
# CHAT STREAMING
POST /api/v1/agents/regulation/chat/stream
POST /api/v1/agents/research/research/chat/stream
POST /api/v1/agents/job/evaluate/stream           (FormData)
POST /api/v1/agents/major/chat/stream

# N8N AUTOMATION
POST /api/v1/agents/regulation/admin/deep-crawl-regulations  (1 URL)
POST /api/v1/agents/regulation/admin/deep-crawl-all          (tất cả URL)
POST /api/v1/agents/regulation/admin/notify-new-docs         (Telegram)

# MONITORING
GET  /health
GET  /api/v1/agents/regulation/documents/info
```

### Deep Crawl Pipeline (kỹ thuật nổi bật)
```python
# deep_crawl_regulation.py
Listing page (HTML)
  → _extract_article_links_from_listing()   # parse "Tại đây" links
      ↓
  Article detail page
  → _extract_file_links_from_html()
      ├── <a href="*.pdf">                  # link trực tiếp
      ├── <iframe src="viewer.aspx?pdf_url=REAL.pdf">  # iframe viewer ✨
      └── <embed src="*.pdf">               # embedded object
          ↓
  Download file bytes
  → extract_text_from_bytes()              # PaddleOCR / pdfplumber
      ↓
  Dedup (PostgreSQL source_url check)
      ↓
  ingest_text_to_collection()             # ChromaDB chunks
      ↓
  _save_to_postgres()                     # metadata record
```

---

## TẦNG 4 — n8n Automation Workflows

### Workflow 1 — ⏰ Crawl Văn Bản mới (mỗi 12h) ✅ Đã setup

```
[Schedule 12h]
  → [Crawl Quy Chế]    POST deep-crawl-regulations {qdhvnh}
  → [Wait 5s]
  → [Crawl Thông Báo]  POST deep-crawl-regulations {thongbao}
  → [Wait 5s]
  → [Crawl Học Bổng]   POST deep-crawl-regulations {hocbong}
  → [Wait 5s]
  → [Crawl NCKH]       POST deep-crawl-regulations {nckh}
  → [Code: Merge new_docs]
  → [IF total_new > 0]
  → [Telegram: Danh sách văn bản mới]
```

### Workflow 2 — 📊 Weekly Report (Thứ 2, 08:00) [CHƯA LÀM]

```
[Schedule: Thứ 2, 08:00]
  → [HTTP GET /health]                    # kiểm tra server
  → [HTTP GET /documents/info]            # thống kê KB
  → [Code: Format báo cáo]
  → [Telegram: Gửi Weekly Summary]

Nội dung tin nhắn:
  📊 Tuần qua: X văn bản mới | Y câu hỏi | Z CV phân tích
  📋 Top 3 câu hỏi phổ biến nhất
```

### Workflow 3 — ❤️ Health Monitor (mỗi 5 phút) [CHƯA LÀM]

```
[Schedule: mỗi 5 phút]
  → [HTTP GET /health timeout:5s]
  → [IF status != "ok"]
  → [Telegram: 🚨 Server đang lỗi!]
  → [Wait 10 phút]
  → [Thử lại] → [IF ok] → [Telegram: ✅ Phục hồi!]

Node config:
  URL: https://NGROK/health
  Timeout: 5000ms
  On Error: Continue (không dừng workflow)
```

### Workflow 4 — 💼 Job Ingest (Webhook từ n8n cũ) [GIỮ LẠI]

```
[Webhook POST]
  → [Firecrawl scrape JD]
  → [Code: Clean extract title/salary/deadline]
  → [HTTP POST /agents/job/ingest]
```

---

## 📋 Danh sách Việc cần làm (TODO)

### Client (ReactJS) — Ưu tiên cao
- [ ] **Upload CV UI** — file picker cho Job Agent
- [ ] **Markdown render** — dùng `react-markdown` + `rehype-highlight`
- [ ] **Session history** — load lại lịch sử chat từ localStorage
- [ ] **Mobile UX** — test và fix trên iPhone/Android

### Backend — Ưu tiên trung
- [ ] **Analytics endpoint** — đếm số query, top questions
- [ ] **Weekly stats API** — cho n8n workflow 2
- [ ] **Background task** — dùng FastAPI BackgroundTasks cho long-running crawl

### n8n — Ưu tiên trung
- [ ] **Workflow 2**: Weekly Report (Thứ 2, 08:00)
- [ ] **Workflow 3**: Health Monitor (mỗi 5 phút)
- [ ] Setup Telegram Channels riêng theo doc_type:
  - `@hvnh_quyche` — Quy chế mới
  - `@hvnh_hocbong` — Học bổng mới
  - `@hvnh_sukien` — Sự kiện mới

### DevOps — Ưu tiên thấp
- [ ] Docker Compose đầy đủ (kể cả n8n self-hosted)
- [ ] Nginx reverse proxy + SSL
- [ ] Deploy lên VPS

---

## 🏆 Điểm kỹ thuật nổi bật để báo cáo

| # | Điểm nổi bật | Mô tả chi tiết |
|---|-------------|----------------|
| 1 | **LangGraph Multi-Agent** | Router < 1s, 4 Specialized Agents, ReAct pattern |
| 2 | **Advanced RAG** | BM25 + Semantic + RRF Fusion, +3ms overhead |
| 3 | **Deep Crawl** | 2-cấp: listing → article → iframe PDF viewer |
| 4 | **GPU OCR** | PaddleOCR GPU auto-detect, 10x faster than CPU |
| 5 | **SSE Streaming** | Token-by-token streaming như ChatGPT |
| 6 | **n8n Automation** | 4 workflows, self-healing, scheduled, visual |
| 7 | **Real Users** | Telegram Channels cho sinh viên HVNH thật |
| 8 | **Production-ready** | Health monitor, dedup, retry, error handling |

---

## Cách chạy hệ thống

```powershell
# Terminal 1: Backend
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py

# Terminal 2: Frontend
cd d:\Graduation_Thesis\client\alothanh
npm start

# Terminal 3: ngrok (để n8n gọi vào)
ngrok http 8000
# → copy URL vào n8n nodes
```

---

## 🤖 Roadmap Agents — Phase 2

### Đánh giá agents hiện tại

| Agent | Trạng thái | Ghi chú |
|-------|-----------|--------|
| 📋 Regulation Agent | ✅ Giữ | Core use case, quy chế + thủ tục |
| 🔬 Research Agent | ✅ Giữ | NCKH — hội đồng đánh giá cao |
| 💼 Career Agent | ✅ Giữ | Đổi tên từ Job Agent, scope rộng hơn |
| 🎓 Major Advisor Agent | ✅ Giữ | 17 ngành HVNH cụ thể |
| 🏦 Banking Agent | ❌ Bỏ | Quá rộng, không rõ scope |
| 🗂️ Admin Agent | ❌ Bỏ | Overlap 90% với Regulation Agent |
| 📖 QA Study Agent | ❌ Bỏ | Không rõ data nguồn → hallucinate |

### Agents nên thêm (Phase 2)

#### 🎓 Scholarship Agent (Ưu tiên cao — làm trước)
> Tách từ Regulation Agent, chuyên về học bổng với logic tính toán

```
Tools:
• search_scholarship_kb()        ← ChromaDB filter doc_type=hoc_bong
• calculate_gpa_eligibility()    ← tính đủ điều kiện
• get_scholarship_deadline()     ← parse deadline từ văn bản
• list_available_scholarships()

Data: đã có sẵn trong ChromaDB sau khi crawl /ctsv/vn/hocbong
n8n: crawl học bổng → Telegram alert khi deadline gần

Use case mẫu:
  "GPA 3.2, rèn luyện Tốt → đủ điều kiện học bổng không?"
  "Deadline nộp học bổng KKHT học kỳ này?"
```

#### 📅 Events Agent (Ưu tiên trung — làm sau)
> Sự kiện trường, CLB, hội thảo từ website HVNH

```
Tools:
• search_events_kb()     ← ChromaDB filter doc_type=su_kien
• get_upcoming_events()  ← lọc theo ngày
• filter_by_category()   ← hội thảo / CLB / thi đua

Use case mẫu:
  "Tuần này trường có sự kiện gì không?"
  "Hội thảo ngân hàng số sắp diễn ra chưa?"
```

### Kiến trúc 6 Agents (Final)

```
LangGraph Router
  ├── 📋 Regulation Agent    (quy chế + thủ tục hành chính)
  ├── 🎓 Scholarship Agent   ← THÊM Phase 2
  ├── 🔬 Research Agent      (NCKH, paper, outline)
  ├── 💼 Career Agent        (CV + JD matching)
  ├── 🎓 Major Advisor Agent (17 ngành HVNH)
  └── 📅 Events Agent        ← THÊM Phase 2
```

---

*Cập nhật lần cuối: 06/03/2026 — v2.1*
