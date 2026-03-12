# 🎯 Câu hỏi Demo — Hệ thống HVNH Multi-Agent AI

> Danh sách câu hỏi mẫu để demo với giảng viên, phân loại theo từng Agent.  
> Mỗi câu hỏi đi kèm **điểm kỹ thuật nổi bật** để giải thích với hội đồng.

---

## 🤖 Agent 1: Quy chế & Quy định (Regulation Agent)

### Câu hỏi cơ bản
1. "Điều kiện để được xét học bổng khuyến khích học tập là gì?"
2. "Sinh viên cần đạt GPA tối thiểu bao nhiêu để lên lớp?"
3. "Quy định về nghỉ học tối đa trong 1 học kỳ là gì?"
4. "Sinh viên có thể đăng ký tối đa bao nhiêu tín chỉ mỗi học kỳ?"
5. "Thủ tục xin bảo lưu kết quả học tập như thế nào?"

### Câu hỏi nâng cao (test RAG)
6. "So sánh học bổng khuyến khích học tập loại A và loại B khác nhau thế nào?"
7. "Điều kiện để được công nhận tốt nghiệp loại Giỏi?"
8. "Quy chế thi cử: Sinh viên vắng thi không phép sẽ bị xử lý thế nào?"

> **Kỹ thuật cần nhấn mạnh:** Dữ liệu lấy từ văn bản PDF/DOCX của HVNH thật, được crawl tự động qua n8n và làm sạch bằng 6-stage pipeline trước khi index vào ChromaDB.

---

## 💼 Agent 2: Tuyển dụng & Việc làm (Job Agent)

### Câu hỏi tìm việc
1. "Tìm cho tôi việc làm tín dụng ngân hàng tại Hà Nội lương từ 10 triệu"
2. "Vị trí nào phù hợp với sinh viên mới tốt nghiệp ngành Tài chính?"
3. "Ngân hàng Techcombank đang tuyển dụng vị trí gì?"
4. "Kỹ năng gì cần có để ứng tuyển vị trí Data Analyst ngân hàng?"

### Câu hỏi nâng cao (test CV matching)
5. *(upload CV + hỏi)* "Với CV này, tôi phù hợp vị trí nào nhất?"
6. "Tôi có kinh nghiệm Python và SQL, nên ứng tuyển vai trò gì trong ngân hàng?"

> **Kỹ thuật cần nhấn mạnh:** Tavily search → Firecrawl scrape JD → extract title/salary/deadline/hr_email bằng regex → index vào ChromaDB để semantic search. CV được parse bằng PaddleOCR.

---

## 🎓 Agent 3: Tư vấn ngành học (Major Advisor Agent)

### Câu hỏi về ngành
1. "Ngành Tài chính Ngân hàng HVNH có chỉ tiêu bao nhiêu sinh viên?"
2. "Điểm chuẩn 2024 của ngành Kế toán là bao nhiêu?"
3. "Ngành Công nghệ thông tin HVNH học những môn gì?"
4. "So sánh ngành Tài chính và ngành Marketing tại HVNH?"
5. "Tốt nghiệp ngành Luật kinh tế có thể làm gì trong lĩnh vực ngân hàng?"

### Câu hỏi hướng nghiệp
6. "17 ngành của HVNH ngành nào có cơ hội việc làm tốt nhất hiện nay?"
7. "Ngành nào phù hợp với người thích phân tích dữ liệu và lập trình?"

> **Kỹ thuật cần nhấn mạnh:** 17 ngành HVNH được seed vào ChromaDB collection riêng (`hvnh_majors`), kèm thông tin điểm chuẩn, chỉ tiêu, nghề nghiệp.

---

## 🔬 Agent 4: Nghiên cứu khoa học (Research Agent)

### Câu hỏi nghiên cứu
1. "Tóm tắt các phương pháp Machine Learning áp dụng trong phát hiện gian lận thẻ tín dụng"
2. "Các hướng nghiên cứu về FinTech đang hot nhất 2025?"
3. "Giải thích LSTM và ứng dụng trong dự báo tỷ giá hối đoái"
4. "Gợi ý outline cho đề tài NCKH về AI trong ngân hàng số"

> **Kỹ thuật cần nhấn mạnh:** Tavily web search real-time, tổng hợp đa nguồn, không chỉ dựa vào RAG cục bộ.

---

## 🌟 Câu hỏi Demo "WOW" cho hội đồng

### Cross-agent (để thấy routing thông minh)
1. "Tôi là sinh viên năm 3 Tài chính, muốn tìm việc part-time ngân hàng, GPA 3.2 có được học bổng không?"
   - → Agent tự phân luồng: Regulation (học bổng) + Job (việc làm)

2. "Ngành nào của HVNH có nhiều cơ hội nghiên cứu khoa học nhất?"
   - → Major Advisor + Research

### Test tốc độ (< 5s yêu cầu)
- Đặt câu hỏi đơn giản bất kỳ → đếm thời gian streaming bắt đầu
- Kết quả kỳ vọng: **< 1s** TTFT (Time To First Token)

### Test data thật
- "Học bổng HVNH học kỳ 1 năm 2024-2025 thế nào?"
- → Kiểm tra xem có trả lời từ văn bản thật không (sources phải có URL hvnh.edu.vn)

---

## ⚠️ Lưu ý trước khi demo

| Kiểm tra | Cách xác nhận |
|----------|--------------|
| Server đang chạy | `curl http://localhost:8000/health` |
| ChromaDB có dữ liệu | `GET /api/v1/agents/major/chromadb/stats` |
| ngrok đang forward | Xem terminal ngrok |
| Client chạy | `http://localhost:5173` |

```bash
# Kiểm tra nhanh dữ liệu
curl "http://localhost:8000/api/v1/agents/major/chromadb/stats"
# Kỳ vọng: hvnh_knowledge_base > 100 chunks, hvnh_majors > 50 chunks
```

---

*Tạo: 11/03/2026 | Phiên bản demo báo cáo tốt nghiệp*
