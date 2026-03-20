"""
Suggested Questions Data — Bộ câu hỏi gợi ý dựa trên dữ liệu thật.
Được trích xuất từ các văn bản quy chế, ngành học và công cụ thực tế của hệ thống.
"""

SUGGESTED_QUESTIONS = {
    "quydinh": [
        "Chuẩn đầu ra ngoại ngữ và CNTT của Học viện Ngân hàng như thế nào?",
        "Điều kiện xét học bổng khuyến khích học tập hệ chất lượng cao?",
        "Quy chế đào tạo đại học chính quy 2026 có điểm gì mới?",
        "Thủ tục đăng ký xét tốt nghiệp đợt 1 năm học 2025-2026?"
    ],
    "tuvan": [
        "Ngành Ngân hàng số (BANK03) ra trường sẽ làm gì?",
        "So sánh ngành Tài chính (FIN02) và Công nghệ tài chính (FIN03)?",
        "Cơ hội việc làm của ngành Luật kinh tế (LAW01) tại ngân hàng?",
        "Tổ hợp xét tuyển ngành Khoa học dữ liệu (DS01) gồm những môn nào?"
    ],
    "nghiencuu": [
        "Quy định cộng điểm khuyến khích cho sinh viên có công trình NCKH?",
        "Hướng dẫn viết đề cương nghiên cứu khoa học cho sinh viên?",
        "So sánh 2 bài báo khoa học về lĩnh vực Fintech có gì khác biệt?",
        "Tóm tắt các văn bản quy định về quản lý đào tạo NCKH?"
    ],
    "tuyendung": [
        "Tìm các công việc thực tập ngân hàng cho sinh viên năm cuối.",
        "Đánh giá CV của tôi có phù hợp với vị trí Phân tích tài chính không?",
        "Lộ trình nghề nghiệp cho sinh viên ngành Công nghệ thông tin (IT01)?",
        "Kỹ năng cần thiết để làm việc tại các công ty Fintech?"
    ],
    "sukien": [
        "Có sự kiện hội thảo nào sắp diễn ra tại HVNH không?",
        "Cuộc thi nào đang mở đăng ký và có điểm rèn luyện cao?",
        "Tôi muốn đăng ký tham gia Career Fair 2026.",
        "Workshop Python và Power BI diễn ra ở đâu, khi nào?"
    ],
    "chatbot": [
        "Học viện Ngân hàng có bao nhiêu ngành đào tạo?",
        "Làm thế nào để tra cứu lịch trình các sự kiện sắp tới?",
        "Thông tin liên hệ các phòng ban chức năng của nhà trường?",
        "Quy trình xin cấp bảng điểm và giấy xác nhận sinh viên?"
    ]
}

def get_suggestions_by_agent(agent_type: str) -> list[str]:
    """Trả về danh sách câu hỏi gợi ý cho từng agent."""
    # Map frontend agent names to backend suggestion keys
    mapping = {
        "quydinh": "quydinh",
        "hocbong": "quydinh", # Dùng chung data quy chế
        "tuvan": "tuvan",
        "nghiencuu": "nghiencuu",
        "tuyendung": "tuyendung",
        "chatbot": "chatbot",
        "sukien": "sukien"
    }
    
    key = mapping.get(agent_type, "chatbot")
    return SUGGESTED_QUESTIONS.get(key, [])
