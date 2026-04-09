"""
Suggested Questions Data — Bộ câu hỏi gợi ý dựa trên dữ liệu thật.
Được trích xuất từ các văn bản quy chế, ngành học và công cụ thực tế của hệ thống.
"""

SUGGESTED_QUESTIONS = {
    "quydinh": [
        "Chuẩn đầu ra ngoại ngữ và CNTT của Học viện Ngân hàng như thế nào?",
        "Danh sách các khoa và phòng ban chức năng của trường?",
        "Quy chế đào tạo đại học chính quy thiết kế như thế nào?",
        "Thủ tục đăng ký xét tốt nghiệp đợt sắp tới?"
    ],
    "hocbong": [
        "Điều kiện xét học bổng khuyến khích học tập hệ chuẩn?",
        "Học bổng tài năng cần những tiêu chí gì?",
        "Thủ tục nộp hồ sơ xin học bổng Thống đốc NHNN?",
        "Có những loại học bổng nào dành riêng cho sinh viên hoàn cảnh khó khăn?"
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
        "Tôi muốn đăng ký tham gia rèn luyện kỹ năng mềm.",
        "Tìm các sự kiện dành riêng cho CLB sinh viên."
    ],
    "it_study": [
        "Giải thích cho tôi thuật toán Deep First Search là gì?",
        "Sửa lỗi 'React hooks must be called exactly in the same order' giúp tôi.",
        "Sự khác nhau giữa ArrayList và LinkedList trong Java?",
        "Giải thích đoạn code đệ quy sau đây."
    ],
    "plagiarism": [
        "Kiểm tra đoạn văn này xem trùng lặp bao nhiêu phần trăm.",
        "Phân tích đạo văn đoạn mã code này so với đồ án tham khảo.",
        "Tôi muốn xem nguồn sao chép của đoạn văn bản này.",
        "Cho tôi biết lời khuyên để trích dẫn nguồn đúng chuẩn APA."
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
    mapping = {
        "quydinh": "quydinh",
        "hocbong": "hocbong", 
        "tuvan": "tuvan",
        "nghiencuu": "nghiencuu",
        "tuyendung": "tuyendung",
        "sukien": "sukien",
        "it_study": "it_study",
        "plagiarism": "plagiarism",
        "chatbot": "chatbot"
    }
    
    key = mapping.get(agent_type, "chatbot")
    return SUGGESTED_QUESTIONS.get(key, [])
