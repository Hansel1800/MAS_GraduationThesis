# LỘ TRÌNH XÂY DỰNG HỆ THỐNG ĐA TÁC NHÂN (MULTI-AGENT ROADMAP)

Tài liệu này là kim chỉ nam để phát triển dự án từ các chatbot thông thường thành một **Hệ sinh thái Đa tác nhân (Multi-Agent Ecosystem)** thực thụ, có khả năng thực thi hành động (Actionable) và kết hợp với các công nghệ lõi: **n8n, Redis, ChromaDB, MinIO**.

Mục tiêu cốt lõi: **Trợ lý không chỉ chat, trợ lý phải hành động.**

---

## TỔNG QUAN HẠ TẦNG CÔNG NGHỆ (TECH STACK)
*   **FastAPI / LangGraph**: Bộ não trung tâm điều phối các Agent.
*   **ChromaDB**: Vector search & Hybrid Search (Keyword + Semantic).
*   **MinIO**: Lưu trữ Object Storage (File PDF, Hình ảnh banner học bổng/sự kiện, CV).
*   **n8n**: Workflow Automation (Crawl dữ liệu tự động, gửi email nhắc nhở, trigger pipeline xử lý dữ liệu).
*   **Redis**: Caching, Session Management, Message Broker cho các tác vụ bất đồng bộ (ví dụ: Agent lên lịch nhắc nhở).

---

## 1. AGENT QUY ĐỊNH & QUY CHẾ (REGULATION AGENT)
**Kiến trúc**: Hybrid Advanced RAG (Đã bắt đầu xây dựng).

### Nhiệm vụ tiếp theo (Sub-agents & Actions):
- **Data Ingestion Sub-agent**: Kết hợp **n8n** để theo dõi portal trường. Khi có văn bản quy định mới -> n8n tải file về -> đẩy vào **MinIO** -> gọi API FastAPI để chunking và index vào **ChromaDB**.
- **Query Router Sub-agent**: Phân loại câu hỏi. Nếu là câu hỏi pháp lý phức tạp, kích hoạt luồng Hybrid Search (BM25 + Semantic Search).
- **Hành động (Action)**: Trả về link tải file PDF gốc từ MinIO cho sinh viên tham khảo, kèm theo trích dẫn chính xác Điều/Khoản.

---

## 2. AGENT HỌC BỔNG SINH VIÊN (SCHOLARSHIP AGENT)
**Kiến trúc**: Form-driven & External Search Agent.

### Nhiệm vụ tiếp theo (Sub-agents & Actions):
- **Internal Scholarship Sub-agent**: Truy xuất học bổng trong trường từ ChromaDB. **MinIO** lưu banner học bổng, hình ảnh quỹ sinh viên, chân dung người sáng lập. Giao diện (UI) sẽ render hình ảnh này vào khung chat.
- **External Searcher Sub-agent**: Kích hoạt công cụ `Tavily` hoặc `DuckDuckGo Search` để tìm kiếm học bổng ngoài trường (ví dụ: Học bổng chính phủ, Erasmus).
- **Application Form Assistant (Action)**: 
  - Thay vì chỉ chat, Agent sinh ra một **Interactive Form** ngay trong khung chat để sinh viên điền (Tên, GPA, Ngành học).
  - Thu thập thông tin -> Gửi webhook qua **n8n** để lưu vào Google Sheets của phòng ban hoặc gửi email xác nhận.
  - Hỗ trợ review CV/Đơn xin học bổng.

---

## 3. AGENT NGHIÊN CỨU KHOA HỌC (RESEARCH AGENT)
**Kiến trúc**: Multi-agent Orchestration (Đội nhóm nghiên cứu thu nhỏ).

### Nhiệm vụ tiếp theo (Sub-agents & Actions):
Đây là tổ hợp nhiều Specialist Sub-agents làm việc với nhau:
- **Topic Ideation Sub-agent**: Gợi ý tên đề tài dựa trên xu hướng hoặc ngành học của sinh viên.
- **Literature Review Sub-agent (Tìm nguồn)**: 
  - Kích hoạt tool tìm kiếm trên PubMed, arXiv, Google Scholar.
  - Tải paper về (lưu vào **MinIO**), bóc tách nội dung, và tóm tắt.
- **Outline Builder Sub-agent**: Xây dựng cấu trúc bài báo / đồ án (Mở đầu, Cơ sở lý thuyết, Phương pháp...).
- **Hành động (Action)**: Kết xuất (Export) đề cương ra file `.docx` hoặc `.md` và trả về link tải cho sinh viên.

---

## 4. AGENT SỰ KIỆN & HỘI THẢO (EVENT AGENT)
**Kiến trúc**: Proactive & Reminding Agent (Agent chủ động).

### Nhiệm vụ tiếp theo (Sub-agents & Actions):
- **Event Discovery Sub-agent**: RAG trên dữ liệu sự kiện (lấy ảnh banner sự kiện từ **MinIO**).
- **Registration Sub-agent (Action)**: 
  - Cho phép sinh viên bấm nút "Đăng ký tham gia" trực tiếp trong chat.
  - Gọi API Backend -> ghi nhận điểm rèn luyện dự kiến.
- **Reminder Sub-agent (Proactive)**:
  - Sinh viên yêu cầu: "Nhắc tôi dự hội thảo này 2 ngày trước sự kiện".
  - Backend lưu job vào **Redis** / Background Tasks hoặc đẩy lịch qua **n8n** cron job. Luồng n8n sẽ gửi email hoặc nội dung chat chủ động thông báo khi đến hạn.

---

## 5. AGENT HỖ TRỢ HỌC TẬP IT & KIỂM TRA ĐẠO VĂN
- **IT Study Agent**: Giữ nguyên kiến trúc Socratic (Teacher - Learner - Guide) như bạn đã quyết định.
- **Plagiarism Checker**: Đã được module hóa thành API (`/chat/stream` và thuật toán đối soát semantic + sequence matching). Dữ liệu phục vụ demo.

---

## HƯỚNG DẪN THỰC THI (STEP-BY-STEP EXECUTION)

Để không bị ngợp, hãy tuân thủ nguyên tắc xây dựng cuốn chiếu: **Hoàn thiện 1 Agent -> Build UI hoàn chỉnh -> Sang Agent tiếp theo.**

### Giai đoạn 1: Chuẩn hóa Học Bổng (Scholarship Agent) - *[ĐÃ HOÀN THÀNH]*
1.  **Dữ liệu**: Tạo bucket `scholarships` trên **MinIO**. Đã có pipeline nạp file text + URL hình ảnh metadata trực tiếp vào **ChromaDB** phục vụ Semantic Search & Render UI. (Ví dụ: Đã test nạp học bổng đa quốc gia thành công).
2.  **Backend Agent**: Xây dựng LangGraph Agent đa công cụ (SearchInternal, SearchExternal bằng Tavily). Tự động render Markdown Image nếu CSDL RAG trả về metadata URL ảnh.
3.  **Action (Mới nhất)**: Tích hợp công cụ Render UI Widget bằng định dạng `=====WIDGET_DATA=====`. 
    - **Tính thực tiễn (Ứng dụng thực tế)**: Giao diện chat biến thành giao diện Application Form (Dynamic UI) cho phép thu thập "Pre-screening Data" (Hồ sơ sơ bộ của sinh viên). Thay vì bắt người dùng điền chay ra text, Agent gọi thẻ Widget Form bắt mắt.
    - Với học bổng nội bộ, form này là form ứng tuyển thật. Với học bổng quốc tế (external), hệ thống sẽ giải thích cho sinh viên đây là form thu thập thông tin tư vấn trước khi nộp trực tiếp sang website nước ngoài. Gửi Form thành công -> Kích hoạt state /n8n webhook.

### Giai đoạn 2: Trợ lý Sự kiện & Nhắc nhở (Event Agent)
1.  **Dữ liệu**: Ingest sự kiện. Lưu banner vào **MinIO**.
2.  **Backend**: Xây dựng logic "Cộng điểm rèn luyện" (tạo bảng DB PostgreSQL giả định lưu trạng thái đăng ký).
3.  **Nhắc nhở**: Setup **Redis Queue** (Celery/ARQ) hoặc dùng **n8n** webhook để lên lịch thông báo sự kiện (Push Notification / Email).

### Giai đoạn 3: Nghiên cứu Khoa học (Complex Multi-Agent)
1. Xây dựng LangGraph với routing phức tạp: `User -> Router -> Topic / SourceFinder / Outliner`.
2. Tích hợp các tool API tìm kiếm học thuật ngoài (Tavily/SerpAPI).

### Giai đoạn 4: Hoàn thiện Pháp lý (Regulation Hybrid RAG)
1. Tinh chỉnh lại ChromaDB Retriever để kết hợp BM25 (Exact Match).
2. Viết prompt để Agent trả về chính xác Link PDF gốc từ MinIO thay vì chỉ trích dẫn chay.

> **Hành động của bạn**: Hãy đọc kỹ lộ trình này. Nếu bạn đồng ý, chúng ta sẽ bắt tay vào **Giai đoạn 1: Scholarship Agent** với việc kết nối MinIO và xây dựng tool hiển thị hình ảnh / form đăng ký nhé!
