# Kịch bản Demo Bảo vệ Đồ án: Hệ thống Multi-Agent hỗ trợ sinh viên Học viện Ngân hàng (BAV)

Kịch bản này được thiết kế để trình diễn mượt mà, nêu bật được sức mạnh của kiến trúc Multi-Agent (Routing, RAG, Web Search, Tool Calling, tự kiểm định) và các điểm nhấn về UI (streaming, form động).

Thời gian dự kiến: **7 - 10 phút**.

---

## 🕒 Phút 1: Giới thiệu Tổng quan & Tính năng Routing (Phân luồng)
**Mục tiêu:** Cho hội đồng thấy hệ thống không phải là 1 chatbot đơn giản, mà là tổ hợp nhiều Agent chuyên biệt được điều phối thông minh.

1. **Thuyết trình:** "Chào thầy cô, đây là giao diện chính của Hệ thống hỗ trợ sinh viên BAV. Điểm cốt lõi của hệ thống là `Router Agent` - một mô hình AI nhẹ và siêu tốc, giúp phân tích ý định người dùng và chuyển hướng đến Agent phù hợp nhất trong thời gian dưới 1 giây."
2. **Thao tác:** Nhập câu hỏi chung chung để xem hệ thống phân luồng.
   - *Prompt:* `"Chào hệ thống, mình là sinh viên năm cuối khoa CNTT, mình muốn tìm hiểu về quy chế tốt nghiệp và cơ hội việc làm."*
3. **Giải thích khi hệ thống phản hồi:**
   - Hệ thống sẽ nhận diện đây là câu hỏi kết hợp, có thể `Router Agent` sẽ điều hướng đến `Regulation Agent` (để trả lời quy chế) hoặc `Job Agent` (việc làm).
   - "Thầy cô có thể thấy tốc độ phản hồi rất nhanh, hệ thống đã stream kết quả ngay lập tức nhờ SSE."

---

## 🕒 Phút 2-3: Demo Agent Học tập (IT Study) - Sức mạnh của RAG
**Mục tiêu:** Thể hiện khả năng RAG (truy xuất dữ liệu nội bộ) và kiểm định chất lượng (Critic Node).

1. **Thuyết trình:** "Bây giờ em sẽ demo `IT Study Agent`. Agent này không trả lời bằng kiến thức chung của LLM mà tìm kiếm từ kho giáo trình, tài liệu đã được nạp (ingest) của nhà trường."
2. **Thao tác:** 
   - *Prompt:* `"Giải thích cho mình khái niệm về tính Đóng gói (Encapsulation) trong OOP và cho ví dụ code Python."*
3. **Giải thích khi hệ thống phản hồi:**
   - Chỉ vào các indicator (icon đang load): "Hệ thống đang gọi tool `search_it_materials` để tìm kiếm trong vector database ChromaDB."
   - Khi code hiện ra: "Đặc biệt, hệ thống có `Guide Node` ẩn bên trong. Trước khi kết quả hiển thị cho sinh viên, Guide Node đã kiểm tra xem đoạn code này có chạy được không và giải thích có dễ hiểu không. Lỗi lặp response mà nhiều hệ thống gặp phải cũng đã được xử lý triệt để để UX mượt mà nhất."

---

## 🕒 Phút 4-6: Demo Agent Việc làm (Job Agent) - Web Scraping & Đánh giá CV
**Mục tiêu:** Thể hiện luồng Agent phức tạp nhất: Web Search -> Scrape JD -> So khớp CV -> Soạn Email.

1. **Thuyết trình:** "Tiếp theo là luồng nghiệp vụ phức tạp nhất: Tư vấn nghề nghiệp. Agent này có khả năng tự động tìm việc trên internet, đọc hiểu Job Description (JD) và so khớp với CV của sinh viên."
2. **Thao tác:** 
   - *Upload CV:* (Bạn giả vờ hoặc thao tác upload 1 file CV mẫu của sinh viên lên).
   - *Prompt:* `"Mình muốn tìm việc làm thực tập sinh Data Analyst tại Hà Nội."*
3. **Quá trình Agent xử lý (Chỉ vào UI):**
   - "Đang gọi `search_jobs_tool` để tìm các tin tuyển dụng mới nhất trên internet." (Hiển thị danh sách bảng).
   - "Sau đó, Agent tự động chọn tin phù hợp nhất, gọi `scrape_and_index_jd_tool` để cào nội dung chi tiết của trang web tuyển dụng đó và đưa vào CSDL."
   - "Tiếp theo, hệ thống tự động so khớp kỹ năng trong CV của em với JD vừa cào được để đưa ra `Match Score` (Điểm phù hợp)."
4. **Điểm nhấn UI:** Chỉ cho hội đồng xem thẻ/widget Job Profile hiện ra (nhờ dữ liệu `<job_metadata>` JSON agent trả về) và gợi ý gửi Email.
   - *Prompt tiếp:* `"Viết cho mình email ứng tuyển gửi cho HR của công ty này."*
   - Agent sẽ soạn email chuyên nghiệp dựa trên JD và CV.

---

## 🕒 Phút 7-8: Demo Agent Sự kiện/Học bổng - UI Widget Động
**Mục tiêu:** Thể hiện sự tương tác hai chiều giữa AI và Frontend (Tool kích hoạt UI).

1. **Thuyết trình:** "AI không chỉ trả về text. Khi cần, AI có thể ra lệnh cho Frontend hiển thị các Form tương tác."
2. **Thao tác:**
   - *Prompt:* `"Có sự kiện hoặc hội thảo nào sắp diễn ra không? Mình muốn đăng ký tham gia."*
3. **Giải thích:**
   - Agent gọi `search_events`.
   - Vì prompt có chữ "muốn đăng ký", Agent tự động gọi `register_for_event`.
   - *Giao diện:* Thay vì in ra text, một Form Đăng ký thực sự (nhập Tên, Mã SV, Email) sẽ hiện ra ngay trong khung chat.
   - "Thầy cô có thể thấy, Agent hiểu ngữ cảnh và trả về cấu trúc JSON đặc biệt để frontend render form, thu thập dữ liệu sinh viên một cách trực quan."

---

## 🕒 Phút 9-10: Demo Admin Dashboard & Nạp dữ liệu (Ingestion Pipeline)
**Mục tiêu:** Chứng minh hệ thống sẵn sàng cho thực tế, có công cụ cho quản trị viên.

1. **Thuyết trình:** "Để các Agent hoạt động chính xác, dữ liệu cần được quản lý tốt. Đây là Admin Dashboard."
2. **Thao tác:**
   - Chuyển sang màn hình Dashboard.
   - Thể hiện tính năng Upload tài liệu (Data Pipeline).
   - "Hệ thống sử dụng MinIO để lưu trữ file gốc và tự động băm nhỏ (chunking), tạo embedding và lưu vào ChromaDB. Tất cả quá trình này đều diễn ra tự động thông qua N8N webhook và FastAPI pipeline."
3. **Kết luận:** "Hệ thống đáp ứng đầy đủ yêu cầu của một hệ thống RAG thực tế: Tự động hóa, bảo mật, đa tác vụ và có khả năng mở rộng (thêm Agent mới rất dễ dàng). Em xin kết thúc phần demo ạ."

---

## 🛠 Lời khuyên khi Demo thực tế
- **Dự phòng (Plan B):** Nếu mạng chậm hoặc OpenAI API bị rate limit, hãy có sẵn 1 video quay lại toàn bộ quá trình demo lưu trên máy (File MP4).
- **Mở sẵn các màn hình:** Docker Desktop, MinIO (port 9001), Chroma/Admin UI để chuyển qua lại nhanh chóng.
- **Nói trong lúc chờ:** Lúc agent đang stream hoặc load, tuyệt đối không để im lặng. Hãy dùng thời gian đó để giải thích hệ thống đang làm gì ở back-end (như đã ghi trong kịch bản).
