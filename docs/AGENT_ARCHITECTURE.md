# TÀI LIỆU KIẾN TRÚC HỆ THỐNG ĐA TÁC NHÂN (MULTI-AGENT ARCHITECTURE)
**Dự án: Hệ thống hỗ trợ người học BAV (BAV Student Assistant System)**
**Phiên bản: 5.0 (Advanced Multi-Agent & Hybrid RAG)**

---

## 1. Tổng quan hệ thống (System Overview)

Hệ thống được thiết kế theo mô hình **Asynchronous Multi-Agent Orchestration**, kết hợp giữa sức mạnh lập luận của LLM (Large Language Models) và khả năng lưu trữ tri thức chuyên sâu qua Vector Database (ChromaDB). 

Thay vì sử dụng một Agent duy nhất cho mọi nhiệm vụ, chúng tôi phân rã bài toán thành các Specialist Agents (Agent chuyên gia), mỗi agent sở hữu bộ công cụ (tools) và quy trình xử lý (workflows) riêng biệt.

### Sơ đồ luồng xử lý tổng quát:
```mermaid
graph TD
    User((Sinh viên)) --> UI[Frontend React]
    UI --> Router[FastAPI Routers]
    Router --> Orchestrator{Agent Selector}
    
    Orchestrator --> IT[IT Study Agent]
    Orchestrator --> PL[Plagiarism Agent]
    Orchestrator --> RE[Regulation Agent]
    Orchestrator --> JO[Job Agent]
    
    subgraph "Knowledge Layer"
        IT --- DB1[(IT Knowledge Base)]
        PL --- DB2[(Academic Sources)]
        RE --- DB3[(HVNH Regulations)]
        JO --- DB4[(Career Data)]
    end
```

---

## 2. Chi tiết kiến trúc các Agent thế hệ mới (v5.0)

### 2.1. IT Study Agent (Kiến trúc Socratic Multi-Agent)
Đào sâu vào hỗ trợ học thuật, Agent này không trả lời máy móc mà đóng vai trò một người hướng dẫn (Mentor).

**Các thực thể trong luồng (Nodes):**
1.  **Teacher (Planner)**: 
    *   *Nhiệm vụ*: Phân tích câu hỏi của sinh viên. Nếu câu hỏi quá phức tạp, nó sẽ chia nhỏ thành các khái niệm cần giải thích.
    *   *Hành động*: Xây dựng lộ trình giải đáp (Study Plan).
2.  **Learner (Executor)**:
    *   *Nhiệm vụ*: Truy xuất thông tin từ `it_knowledge_base`. Giải mã các đoạn code hoặc thuật toán.
    *   *Công cụ*: `search_it_materials`, `code_interpreter`.
3.  **Guide (Reviewer/Critic)**:
    *   *Nhiệm vụ*: Kiểm tra câu trả lời của Learner. Đảm bảo tính sư phạm (giải thích từ dễ đến khó), độ chính xác của code và tính nhân văn (không làm hộ bài tập mà hướng dẫn tư duy).
    *   *Hành động*: Phê duyệt (Approve) hoặc yêu cầu làm lại (Redo).

---

### 2.2. Plagiarism Checker Agent (Kiến trúc Auditor Hybrid)
Đây là agent có tính thực tiễn cao cho đồ án, sử dụng phương pháp đối soát đa tầng để bảo vệ liêm chính học thuật. 
**Lưu ý:** Hiện tại đây là một tính năng **Demo**. Dữ liệu đối soát sử dụng một số văn bản mẫu hoặc dữ liệu tổng hợp từ Internet để minh họa luồng chức năng thực tế của kiến trúc Multi-Agent dưới backend.

**Cơ chế hoạt động (Demo Workflow):**
1.  **Tầng Semantic (Vector Search)**: 
    *   Sử dụng Embedding Model để tìm ra top 5-10 tài liệu có "ý tưởng" hoặc "chủ đề" tương đồng trong base dữ liệu demo `academic_sources`.
2.  **Tầng Exact Alignment (Sequence Matching)**:
    *   Sử dụng thuật toán `SequenceMatcher` (Ratcliff/Obershelp) để so khớp từng chuỗi ký tự giữa bài nộp và tài liệu nguồn.
    *   Xác định chính xác các đoạn "Copy-Paste" thô hoặc "Paraphrase" mức độ thấp.
3.  **Tầng Metric Calculation**:
    *   **Plagiarism Score**: (Số từ trùng lặp / Tổng số từ) * 100%.
    *   **Source Contribution**: Phân tích nguồn nào đóng góp bao nhiêu % vào sự trùng lặp.

---

### 2.3. Regulation Agent (Advanced RAG Strategy)
Đối với các quy định khô khan của Học viện Ngân hàng, Agent này sử dụng kỹ thuật **Re-ranking** và **Context Filtering**.

**Quy trình Multi-step:**
1.  **Query Expansion**: Chuyển đổi ngôn ngữ tự nhiên của sinh viên (VD: "nghỉ học nhiều có sao không?") thành các từ khóa pháp lý (VD: "quy định đình chỉ học tập", "số tiết nghỉ tối đa").
2.  **Multi-vector Retrieval**: Tìm kiếm đồng thời trên nhiều thuộc tính (Tiêu đề văn bản, Nội dung điều khoản, Metadata chương/mục).
3.  **Final Synthesis**: Trích dẫn chính xác số hiệu văn bản, điều, khoản để đảm bảo tính pháp lý.

---

## 3. Tư duy thiết kế cho Đồ án (Thesis Design Philosophy)

1.  **Tính Tin cậy (Groundedness)**: Mọi câu trả lời của Agent phải được "neo" (grounded) vào dữ liệu thực tế từ BAV. Nếu không có dữ liệu, Agent phải trả lời "Tôi không biết" thay vì ảo tưởng (hallucination).
2.  **Tính Cá nhân hóa (Personalization)**: IT Study Agent ghi nhớ lịch sử hội thoại để biết sinh viên đang yếu phần nào (VD: Đang học Java hay Python) để đưa ra ví dụ phù hợp.
3.  **Khả năng Mở rộng (Scalability)**: Kiến trúc Multi-agent cho phép thêm mới các chuyên gia (VD: Agent tư vấn tâm lý, Agent hỗ trợ vay vốn) mà không làm ảnh hưởng đến lõi hệ thống.

---

## 4. Kết luận (Conclusion)

Việc chuyển đổi từ Chatbot đơn giản sang **Hệ thống Đa tác nhân (Multi-Agent System)** giúp dự án không chỉ dừng lại ở mức "hỏi-đáp" mà tiến tới cấp độ "hỗ trợ thông minh". Đây là điểm nhấn công nghệ quan trọng, thể hiện tư duy hệ thống và khả năng ứng dụng các kỹ thuật AI tiên tiến nhất hiện nay (LangGraph, Hybrid RAG) vào môi trường giáo dục của Học viện Ngân hàng.
