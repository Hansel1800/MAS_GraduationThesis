# PHÂN TÍCH CHUYÊN SÂU: METRICS KIỂM TRA ĐẠO VĂN (PLAGIARISM METRICS)
**Hệ thống: Plagiarism Auditor Agent v5.0**

---

## 1. Bài toán và Thách thức
Trong môi trường học thuật, việc phát hiện đạo văn không chỉ đơn thuần là tìm các đoạn văn giống hệt nhau (Copy-Paste) mà còn phải phát hiện các hành vi "đạo ý tưởng" hoặc "chỉnh sửa câu chữ" (Paraphrase). Hệ thống của chúng tôi giải quyết bài toán này thông qua 2 tầng đối soát chính.

---

## 2. Công thức và Thuật toán (Mathematical Basis)

### 2.1. Chỉ số Tương đồng Ngữ nghĩa (Semantic Similarity Score)
Sử dụng mô hình Embedding chuyên dụng cho tiếng Việt để chuyển đổi văn bản thành các Vector không gian đa chiều (thường là 768 hoặc 1536 chiều).

**Công thức Cosine Similarity:**
$$Similarity(\mathbf{A}, \mathbf{B}) = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|} = \frac{\sum_{i=1}^{n} A_i B_i}{\sqrt{\sum_{i=1}^{n} A_i^2} \sqrt{\sum_{i=1}^{n} B_i^2}}$$

*   **Ý nghĩa**: Điểm số này giúp phát hiện các tài liệu có cùng nội dung dù đã thay đổi hoàn toàn cách diễn đạt.
*   **Ngưỡng (Threshold)**: Nếu $Similarity > 0.85$, tài liệu đó sẽ được đưa vào danh sách nghi vấn để đối soát chi tiết.

### 2.2. Thuật toán So khớp Chuỗi (Sequence Matching)
Sử dụng thuật toán **Ratcliff/Obershelp Pattern Recognition**. Thuật toán này tìm kiếm chuỗi con chung dài nhất (LCS - Longest Common Subsequence) một cách đệ quy.

**Thuật toán hoạt động như sau:**
1.  Tìm chuỗi con chung dài nhất ($M$) giữa hai văn bản.
2.  Sau đó, tìm đệ quy các chuỗi con chung trong các phần còn lại bên trái và bên phải của $M$.
3.  **Điểm số (Ratio)**:
    $$Ratio = \frac{2 \times |matches|}{len(text1) + len(text2)}$$
    *   Trong đó $|matches|$ là tổng số ký tự trùng khớp được tìm thấy.

---

## 3. Hệ thống Metrics báo cáo (3-Table Framework)

Hệ thống tự động tổng hợp dữ liệu thành 3 bảng báo cáo chuyên nghiệp để sinh viên và giảng viên dễ dàng đánh giá:

### Bảng 1: Chỉ số tổng quan (Executive Summary)
| Metric | Diễn giải | Mục tiêu |
|---|---|---|
| **Total Plagiarism (%)** | Tỷ lệ % trùng lặp trên toàn bộ bài viết. | Đánh giá mức độ vi phạm tổng thể. |
| **Unique Sources** | Số lượng nguồn tài liệu khác nhau bị trùng lặp. | Phân biệt đạo văn từ 1 nguồn hay tổng hợp nhiều nguồn. |
| **Integrity Level** | Phân loại: Xanh (An toàn), Vàng (Nghi vấn), Đỏ (Vi phạm). | Đưa ra cảnh báo nhanh. |

### Bảng 2: Danh sách nguồn đối soát (Source Attribution)
Bảng này liệt kê các nguồn có tỷ lệ trùng lặp cao nhất, giúp tra cứu ngược lại tài liệu gốc.
*   **Source ID**: Mã định danh tài liệu trong Database.
*   **Similarity Content**: Tỷ lệ % đóng góp của nguồn này vào tổng số lỗi đạo văn.

### Bảng 3: Chi tiết đoạn văn trùng lặp (Segment Alignment)
Bảng quan trọng nhất để đối chứng "mắt thấy tai nghe".
*   **Đoạn văn nghi vấn**: Trích dẫn đoạn văn từ bài nộp của sinh viên.
*   **Đoạn văn gốc**: Trích dẫn từ nguồn đối soát.
*   **Trạng thái**: "Exact Match" (Giống 100%) hoặc "Partial Match" (Sửa đổi nhẹ).

---

## 4. Quy trình xử lý Multi-Agent Auditor

Hành động của Agent không chỉ là gọi code, mà là một quy trình kiểm định:
1.  **Preprocessing Agent**: Làm sạch dữ liệu, loại bỏ stop-words, chuẩn hóa Unicode tiếng Việt.
2.  **Retrieval Agent**: Thực hiện Vector Search để lấy ra các "ứng viên" (candidates) có khả năng bị đạo.
3.  **Comparison Agent**: Thực hiện thuật toán Sequence Matching trên từng cặp [Bài nộp - Ứng viên].
4.  **Reporting Agent**: Tổng hợp kết quả, sử dụng LLM để viết nhận xét và đề xuất cách sửa đổi (VD: "Đoạn văn này cần được trích dẫn nguồn rõ ràng hơn").

---

## 5. Kết luận
Với sự kết hợp giữa **Toán học (Cosine Similarity)** và **Cấu trúc dữ liệu (LCS)**, hệ thống cung cấp một giải pháp kiểm soát đạo văn có độ tin cậy cực cao, tương đương với các công cụ chuyên thương mại như Turnitin, nhưng được tùy biến riêng cho kho tri thức của Học viện Ngân hàng.
