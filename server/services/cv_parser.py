import io
from fastapi import UploadFile
from server.core.logging_config import setup_logger
from server.services.file_parser import extract_text_from_bytes

logger = setup_logger("service.cv_parser")

async def parse_cv_from_file(file: UploadFile) -> str:
    """
    Đọc và trích xuất text thuần từ CV upload.
    Sử dụng unified file_parser hỗ trợ:
    - PDF (pdfplumber + PaddleOCR fallback cho Canva/Ảnh)
    - DOCX (python-docx + Markdown Table)
    """
    logger.info(f"[CV Parser] Processing file via universal parser: {file.filename}")
    
    try:
        file_bytes = await file.read()
        
        # Sử dụng universal parser để có đầy đủ OCR + Table Support
        result = extract_text_from_bytes(file_bytes, file.filename)
        text = result.get("text", "")
        
        if not text.strip():
            return "[⚠️ HỆ THỐNG CẢNH BÁO: AI không thể trích xuất được nội dung từ file CV này. Vui lòng kiểm tra lại định dạng file.]"
            
        logger.info(f"[CV Parser] Extracted {len(text)} chars from {file.filename}")
        return text

    except Exception as e:
        logger.error(f"[CV Parser] Universal parsing failed for {file.filename}: {e}")
        return f"[⚠️ HỆ THỐNG CẢNH BÁO: Lỗi xử lý file CV ({str(e)}). Vui lòng thử lại.]"
