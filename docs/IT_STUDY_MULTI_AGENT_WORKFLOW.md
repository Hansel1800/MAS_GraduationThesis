# QUY TRÌNH ĐA TÁC NHÂN (MULTI-AGENT WORKFLOW): HỖ TRỢ HỌC TẬP IT
**Hệ thống: IT Study Mentor Agent v5.0**

---

## 1. Triết lý thiết kế (Pedagogical Philosophy)
Thay vì trả lời trực diện theo kiểu "Copy-Paste" kiến thức, IT Study Agent được thiết kế theo phương pháp **Socratic (Vấn đáp)** và **Scaffolding (Dàn giáo tri thức)**. Mục tiêu là giúp sinh viên hiểu bản chất vấn đề, thay vì chỉ hoàn thiện bài tập.

Để đạt được điều này, hệ thống sử dụng kiến trúc **Graph-based Multi-Agent** (dựa trên LangGraph).

---

## 2. Các mắt xích trong chu trình (Node Interactions)

Chu trình xử lý một câu hỏi về CNTT (VD: "Giải thích cách hoạt động của con trỏ trong C++") diễn ra qua 4 giai đoạn chính:

### Giai đoạn 1: Lập kế hoạch (The Teacher Node)
*   **Hành động**: Phân tích trình độ của sinh viên (qua lịch sử chat) và độ khó của câu hỏi.
*   **Deep Logic**: Định nghĩa "Search Strategy". Ví dụ: Cần tìm kiếm về "C++ memory management" và "pointer syntax" trong kho tri thức.
*   **Output**: Một kế hoạch giảng dạy (Lesson Plan) nội bộ để các Agent sau thực hiện.

### Giai đoạn 2: Thực thi tri thức (The Learner Node)
*   **Hành động**: Đóng vai trò là "Người thực hiện". Agent này sử dụng công cụ tìm kiếm và logic suy luận để tổng hợp câu trả lời.
*   **Tools**:
    *   `search_it_materials`: Truy cập `it_knowledge_base` (ChromaDB) để lấy giáo trình chính thống.
    *   `code_preview`: Tạo ra các đoạn code ví dụ minh họa trực quan.
*   **Output**: Bản thảo câu trả lời (Raw Answer).

### Giai đoạn 3: Kiểm soát chất lượng & Sư phạm (The Guide Node)
*   **Hành động**: Đóng vai trò là "Người phản biện". Agent này không tạo ra nội dung mới mà kiểm tra nội dung hiện có.
*   **Tiêu chí kiểm tra**:
    *   *Tính sư phạm*: Giải thích có quá hàn lâm không? Có ví dụ thực tế không?
    *   *Tính chính xác*: Code có chạy được không? Có lỗi logic nào không?
    *   *Tính gợi mở*: Có câu hỏi gợi ý để sinh viên tự tư duy tiếp không?
*   **Hành động**: Gửi phản hồi lại cho Learner để sửa đổi (Loop) hoặc phê duyệt để gửi cho sinh viên.

---

## 3. Quản lý trạng thái (State Management)

Hệ thống duy trì một **Global State** xuyên suốt quá trình xử lý:
```json
{
  "query": "Con trỏ C++ là gì?",
  "student_context": "Năm 1, mới học môn CSDL & Giải thuật",
  "knowledge_fragments": ["...", "..."],
  "is_expert_approved": false,
  "iter_count": 1
}
```
Việc quản lý state giúp Agent không bị lạc đề và có thể tự sửa lỗi (Self-correction) nếu Guide node phát hiện ra sai sót.

---

## 4. Ứng dụng trong Đồ án Học viện Ngân hàng

Kiến trúc Multi-Agent này mang lại 3 giá trị vượt trội cho đồ án:
1.  **Chuyên môn hóa**: Tách biệt giữa việc "tìm thông tin" và "kiểm tra thông tin", giúp giảm thiểu ảo tưởng (hallucination) của AI.
2.  **Mô phỏng lớp học**: Sinh viên cảm thấy như đang nói chuyện với một Hội đồng chuyên gia thay vì một cái máy.
3.  **Dữ liệu chính thống**: Nhờ công cụ tìm kiếm tích hợp, Agent luôn ưu tiên giáo trình của HVNH làm nguồn tham khảo cao nhất.

---

## 5. Kết luận
Kiến trúc Multi-Agent cho IT Study Agent là minh chứng cho việc ứng dụng các mô hình AI tiên tiến nhất (LLM Agents) để giải quyết các vấn đề giáo dục cụ thể, tạo ra một công cụ hỗ trợ học tập đắc lực và có chiều sâu cho sinh viên CNTT.
