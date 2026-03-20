# [Goal Description]
Implement a complete event registration management system. This includes persisting registration data to a PostgreSQL database, providing an admin dashboard to view registrations, and ensuring the Event Agent consistently uses the high-fidelity registration widget.

## Proposed Changes

### [Backend]
Summary: Implement data persistence and administrative endpoints for event registrations.

#### [NEW] [events.py](file:///d:/Graduation_Thesis/server/models/events.py)
- Create [EventRegistration](file:///d:/Graduation_Thesis/server/models/events.py#23-35) SQLAlchemy model with fields: [id](file:///d:/Graduation_Thesis/client/alothanh/src/components/Sidebar.tsx#27-156), `event_id`, `event_name`, `ho_va_ten`, `ma_sinh_vien`, `so_dien_thoai`, `email`, `lop_khoa_hoc`, `created_at`.

#### [MODIFY] [__init__.py](file:///d:/Graduation_Thesis/server/models/__init__.py)
- Export [EventRegistration](file:///d:/Graduation_Thesis/server/models/events.py#23-35) from the models package.

#### [MODIFY] [bav_event_router.py](file:///d:/Graduation_Thesis/server/routers/bav_event_router.py)
- Update [register_event](file:///d:/Graduation_Thesis/server/routers/bav_event_router.py#95-129) to save data to the `event_registrations` table.
- [NEW] Add `GET /admin/registrations` endpoint to fetch all registrations for the dashboard.

---

### [Agent]
Summary: Improve the Event Agent's responsiveness and tool usage.

#### [MODIFY] [bav_event_agent.py](file:///d:/Graduation_Thesis/server/agents/bav_event_agent.py)
- Refine the agent's system prompt or tool descriptions to ensure it proactively offers the [register_for_event](file:///d:/Graduation_Thesis/server/agents/bav_event_agent.py#105-158) tool when interest is shown, instead of just returning a text table.
- Fix image rendering in [search_events](file:///d:/Graduation_Thesis/server/agents/bav_event_agent.py#23-72) to ensure MinIO images are displayed correctly.

# Lộ trình Phát triển Graduation Thesis v6.0 (Multi-Agent System)

## Mục tiêu
Hoàn thiện hệ sinh thái Multi-Agent với sự phân tách rõ ràng:
1. **React Admin (Business/CRUD)**: Quản lý sinh viên, Sự kiện, Học bổng, Đơn đăng ký.
2. **Streamlit (Technical Analytics)**: Giám sát Token, Chi phí, Hiệu năng Agent, Chất lượng RAG.
3. **Multi-Agents**: Hoàn thiện các agent còn lại và fix lỗi các agent hiện tại.

---

## Giai đoạn 2: React Admin CRUD & Quản trị Nghiệp vụ (Hiện tại)

### 1. Quản lý Người dùng (User Management)
- **Danh sách**: Hiển thị bảng toàn bộ User (`GET /admin/users`).
- **Cập nhật**: Sửa thông tin Họ tên, Role (`PATCH /admin/users/{id}`).
- **Xóa**: Xóa User khỏi hệ thống (`DELETE /admin/users/{id}`).

### 2. Quản lý Sự kiện (Event Management)
- **Tạo mới**: Admin có thể tạo sự kiện trực tiếp thông qua form trên React (`POST /admin/events`). Thông tin này sẽ được lưu SQL và có thể đồng bộ sang ChromaDB.
- **Cập nhật**: Sửa thông tin thời gian, địa điểm, ảnh MinIO.
- **Xóa**: Gỡ bỏ sự kiện khỏi hệ thống.

---

## Giai đoạn 3: Streamlit Advanced Analytics & Feedback

### 1. Phân tích Kỹ thuật (Technical Metrics)
- **Token Usage**: Chia ra Output Tokens và Input Tokens để tính phí chính xác hơn.
- **Latency Monitoring**: Biểu đồ độ trễ trung bình của từng Agent qua các phiên bản.
- **RAG Debugger**: Hiển thị các câu hỏi người dùng mà AI "không tìm thấy thông tin" để admin bổ sung tri thức.

### 2. Feedback Loop
- Tích hợp nút Like/Dislike trên UI chat.
- Thống kê tỷ lệ hài lòng theo từng Agent trên Streamlit.

---

## Giai đoạn 4: Hoàn thiện & Fix lỗi Agent

### 1. Scholarship Agent
- Xây dựng form đăng ký học bổng tương tự Event Agent.
- Lưu trữ hồ sơ ứng viên vào DB để admin xét duyệt.

### 2. IT Study Agent
- Cải thiện logic Context Retrieval: Phân tách rõ bài giảng (slides) và bài tập.
- Fix lỗi định dạng mã nguồn (Code Highlighting) trong phản hồi.

### 3. Job Agent
- Nâng cấp bộ lọc (Auditor) để loại bỏ các JD có thông tin mập mờ hoặc link lừa đảo.

---

## Kế hoạch kiểm thử (Verification)
1. **CRUD Check**: Thử tạo/sửa/xóa User và Event trên React Admin -> Kiểm tra PostgreSQL.
2. **Analytics Check**: Chat với Agent -> Kiểm tra Streamlit có cập nhật Token/Cost thời gian thực.
3. **Cross-Agent Check**: Đảm bảo việc thêm sự kiện mới qua Admin sẽ giúp Event Agent có thể tìm thấy thông tin đó ngay lập tức (RAG Sync).
