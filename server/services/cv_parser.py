import io
from fastapi import UploadFile
from server.core.logging_config import setup_logger

logger = setup_logger("service.cv_parser")


async def parse_cv_from_file(file: UploadFile) -> str:
    """Đọc và trích xuất text thuần từ CV upload.
    
    - PDF: ưu tiên pdfplumber (chính xác hơn), fallback PyPDF2
    - DOCX: dùng python-docx
    """
    logger.info(f"[CV Parser] Processing file: {file.filename}")
    
    filename = file.filename.lower()
    file_bytes = await file.read()

    if filename.endswith(".pdf"):
        return _parse_pdf(filename, file_bytes)
    elif filename.endswith(".docx"):
        return _parse_docx(filename, file_bytes)
    else:
        logger.warning(f"[CV Parser] Unsupported file type: {filename}")
        return ""


def _parse_pdf(filename: str, file_bytes: bytes) -> str:
    """Parse PDF - thử pdfplumber trước, fallback PyPDF2."""
    
    # Thử pdfplumber trước (tốt hơn với PDF phức tạp)
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            pages_text = []
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
        
        result = "\n".join(pages_text)
        if result.strip():
            logger.info(f"[CV Parser] pdfplumber extracted {len(result)} chars from {filename}")
            return result
        
        logger.warning("[CV Parser] pdfplumber returned empty, trying PyPDF2 fallback...")
    except ImportError:
        logger.warning("[CV Parser] pdfplumber not installed, falling back to PyPDF2")
    except Exception as e:
        logger.warning(f"[CV Parser] pdfplumber failed ({e}), falling back to PyPDF2")

    # Fallback: PyPDF2
    try:
        import PyPDF2
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
        pages_text = []
        for page in pdf_reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        
        result = "\n".join(pages_text)
        logger.info(f"[CV Parser] PyPDF2 extracted {len(result)} chars from {filename}")
        return result
    except Exception as e:
        logger.error(f"[CV Parser] Both PDF parsers failed for {filename}: {e}")
        return ""


def _parse_docx(filename: str, file_bytes: bytes) -> str:
    """Parse DOCX bằng python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        result = "\n".join(paragraphs)
        logger.info(f"[CV Parser] python-docx extracted {len(result)} chars from {filename}")
        return result
    except ImportError:
        logger.error("[CV Parser] python-docx not installed, cannot parse .docx")
        return ""
    except Exception as e:
        logger.error(f"[CV Parser] python-docx failed for {filename}: {e}")
        return ""
