# CHIẾN LƯỢC TỐI ƯU CHI PHÍ VÀ HIỆU NĂNG EMBEDDING (RAG OPTIMIZATION)
**Hệ thống: BAV Student Assistant**

---

## 1. Phân tích Chi phí (Cost Analysis)

Khi số lượng giáo trình tăng lên (hàng chục quyển cho một môn học), chi phí sẽ phát sinh ở 2 thực thể:
1.  **API Tokens**: Chi phí gọi Model để tạo Vector Embedding (nếu dùng OpenAI).
2.  **Storage & Compute**: Dung lượng lưu trữ Vector Database và thời gian tìm kiếm (latency) khi Database quá lớn.

Tuy nhiên, với công nghệ hiện tại, chúng ta có nhiều cách để tối ưu hóa về 0 hoặc mức rất thấp.

---

## 2. Các chiến lược tối ưu hóa (Optimization Strategies)

### 2.1. Sử dụng Local Embedding Models (Free & Privacy)
Thay vì dùng OpenAI API ($), chúng ta có thể chuyển sang dùng các Model mã nguồn mở chạy trực tiếp trên Server (CPU/GPU):
*   **BGE-M3**: Đây là model mạnh nhất hiện nay cho tiếng Việt và đa ngôn ngữ, hỗ trợ cả Dense Retrieval và Sparse Retrieval.
*   **Ưu điểm**: Chi phí API bằng 0, tốc độ xử lý nhanh, dữ liệu không rời khỏi server.

### 2.2. Chiến lược Tiền xử lý dữ liệu (Preprocessing)
Nhét "tất cả" vào database là sai lầm phổ biến nhất gây loãng thông tin (noise). Chúng ta cần:
1.  **Deduplication**: Loại bỏ các đoạn văn giống nhau giữa các giáo trình (ví dụ: các định nghĩa cơ bản thường lặp lại ở mọi quyển sách).
2.  **Structural Extraction**: Chỉ embed nội dung cốt lõi. Loại bỏ: Mục lục, Danh mục tham khảo, Lời cảm ơn, Index.
3.  **Semantic Chunking**: Thay vì cắt đoạn cố định theo số ký tự (vd: 500 ký tự), chúng ta cắt theo ý nghĩa (hết một đoạn văn hoặc một mục con). Việc này giúp giảm số lượng chunk nhưng tăng độ chất lượng của mỗi chunk.

### 2.3. Kiến trúc Parent Document Retrieval (PDR)
Đây là kỹ thuật cao cấp giúp tiết kiệm dung lượng mà vẫn đảm bảo độ chính xác:
*   Embed các **đoạn tóm tắt nhỏ** (Small chunks/Summaries) để tìm kiếm nhanh.
*   Khi đã tìm thấy đoạn tóm tắt phù hợp, hệ thống sẽ truy xuất **toàn bộ đoạn văn lớn** (Parent doc) để đưa vào LLM.
*   *Lợi ích*: Giảm kích thước không gian vector cần search nhưng vẫn cung cấp đủ ngữ cảnh cho AI.

### 2.4. Lưu trữ theo Namespace (Multi-tenancy)
Trong ChromaDB, chúng ta phân tách dữ liệu theo `Subject_ID` hoặc `Folder_ID`. 
*   Khi sinh viên hỏi về môn "Hệ quản trị CSDL", AI chỉ tìm kiếm trong phạm vi giáo trình của môn đó. 
*   Việc này giúp tốc độ tìm kiếm nhanh gấp nhiều lần so với việc tìm trong toàn bộ kho dữ liệu hàng triệu trang của trường.

---

## 3. Đánh giá tính kinh tế (Economic Impact)

| Phương pháp | Chi phí tài chính | Hiệu năng tìm kiếm | Độ chính xác (Accuracy) |
|---|---|---|---|
| **OpenAI (Standard)** | Trung bình | Tốt | Tốt |
| **Local BGE-M3 (Recommended)** | **0 VNĐ** | Rất tốt | Rất tốt |
| **Hybrid Search (Elastic + Vector)** | Thấp | Xuất sắc | Xuất sắc (Ít noise nhất) |

---

## 4. Kết luận cho Đồ án

Trong đồ án này, chúng tôi đề xuất hướng **"Hybrid Optimization"**:
1.  Sử dụng **Local Embeddings** để triệt tiêu chi phí API.
2.  Áp dụng **Namespace Filtering** để đảm bảo tốc độ phản hồi < 2s ngay cả khi kho dữ liệu lên tới hàng chục nghìn trang.
3.  Lọc bỏ **Dữ liệu rác (Boilerplate)** trước khi index để giảm 30-40% số lượng vector cần lưu trữ.

Tư duy này không chỉ giải quyết vấn đề chi phí mà còn chứng minh khả năng thiết kế hệ thống có tính chịu tải (Scalability) của sinh viên.
