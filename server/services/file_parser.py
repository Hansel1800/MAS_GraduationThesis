"""
Multi-Format File Parser — Trích xuất text từ các định dạng:
  PDF    → pdfplumber (text-based) + PaddleOCR fallback (scan/garbled)
  DOCX   → python-docx
  DOC    → mammoth (legacy Word)
  PPTX   → python-pptx
  HTML   → BeautifulSoup4
  TXT/MD → đọc trực tiếp

Deps bổ sung cho OCR:
  pip install paddlepaddle-gpu paddleocr pymupdf
  (CPU fallback: pip install paddlepaddle paddleocr pymupdf)

Dùng bởi:
  - /agents/regulation/documents/ingest-file (n8n gọi)
  - /agents/regulation/admin/crawl-all (deep crawl tự động)
"""
import io
import re
from pathlib import Path
from server.core.logging_config import setup_logger

logger = setup_logger("service.file_parser")


def detect_format(filename: str, content_type: str = "") -> str:
    """
    Phát hiện định dạng dựa vào extension hoặc Content-Type header.
    Returns: 'pdf' | 'docx' | 'doc' | 'pptx' | 'html' | 'txt'
    """
    ext = Path(filename.lower()).suffix.lstrip(".")
    ct = content_type.lower()
    if ext in ("pdf",) or "pdf" in ct:
        return "pdf"
    if ext in ("docx",) or "docx" in ct or "openxmlformats-officedocument.wordprocessingml" in ct:
        return "docx"
    if ext in ("doc",) or "msword" in ct:
        return "doc"
    if ext in ("pptx",) or "presentationml" in ct:
        return "pptx"
    if ext in ("ppt",):
        return "ppt"
    if ext in ("html", "htm") or "html" in ct:
        return "html"
    return "txt"


def extract_text_from_bytes(file_bytes: bytes, filename: str, content_type: str = "") -> dict:
    """
    Trích xuất text từ bytes của file, tự động nhận diện định dạng.

    Returns:
        {
            "text": str,          — full extracted text
            "pages": int,         — số trang/slide
            "format": str,        — định dạng đã nhận diện
            "char_count": int,
            "ok": bool,
            "error": str | None
        }
    """
    fmt = detect_format(filename, content_type)
    logger.info(f"[file_parser] Parsing '{filename}' as {fmt} ({len(file_bytes)} bytes)")

    extractors = {
        "pdf":  _extract_pdf,
        "docx": _extract_docx,
        "doc":  _extract_doc,
        "pptx": _extract_pptx,
        "html": _extract_html,
        "htm":  _extract_html,
        "txt":  _extract_txt,
    }
    fn = extractors.get(fmt, _extract_txt)
    try:
        text, pages = fn(file_bytes)
        return {
            "text": text,
            "pages": pages,
            "format": fmt,
            "char_count": len(text),
            "ok": bool(text.strip()),
            "error": None,
        }
    except Exception as e:
        logger.error(f"[file_parser] Error parsing {filename}: {e}")
        return {"text": "", "pages": 0, "format": fmt, "char_count": 0, "ok": False, "error": str(e)}


# ──────────────────────────────────────────────────────
# Format-specific extractors
# ──────────────────────────────────────────────────────

def _is_garbled(text: str) -> bool:
    """
    Phát hiện text bị lỗi font/encoding:
    - Chứa quá nhiều ký tự replacement (?, □, �)
    - Tỷ lệ ký tự Latin/CJK/Vietnamese quá thấp so với tổng
    """
    if not text or len(text.strip()) < 30:
        return True
    # Đếm ký tự "lạ" — dấu hiệu encoding bị vỡ
    junk = sum(1 for c in text if c in ('?', '\uFFFD', '\u25A1', '\u25A0', '\u0000'))
    ratio = junk / max(len(text), 1)
    return ratio > 0.15  # > 15% ký tự lạ → coi là garbled


def _ocr_pdf_paddleocr(data: bytes) -> tuple[str, int]:
    """
    Fallback OCR cho PDF scan ảnh hoặc font bị vỡ.
    Dùng PyMuPDF để render từng trang → PaddleOCR tiếng Việt.
    GPU tự động detect: dùng CUDA nếu có
    fallback CPU nếu không có (VPS / CI-CD).
    """
    import fitz          # PyMuPDF
    import numpy as np

    logger.info("[file_parser] PDF garbled/scan detected → PaddleOCR fallback (lang=vi)")

    try:
        from paddleocr import PaddleOCR
        import paddle
        has_gpu = paddle.is_compiled_with_cuda()
        if has_gpu:
            logger.info("[file_parser] PaddleOCR: GPU mode (CUDA available ✓)")
        else:
            logger.info("[file_parser] PaddleOCR: CPU mode (no CUDA)")
    except ImportError:
        logger.warning("[file_parser] PaddleOCR chưa cài → bỏ qua OCR. Chạy: pip install paddleocr pymupdf")
        return "", 0

    ocr_engine = PaddleOCR(
        use_angle_cls=True,          # Xoay ảnh nếu bị nghiêng
        lang='vi',                    # Tiếng Việt — hỗ trợ đầy đủ dấu
        use_gpu=has_gpu,             # ⚡ GPU nếu có, CPU nếu không
        show_log=False,
        det_db_score_mode='slow',    # Chính xác hơn với text nhỏ trong quy chế
    )

    doc = fitz.open(stream=data, filetype="pdf")
    pages_text = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        # 200 DPI — đủ chất lượng cho Vietnamese OCR
        mat = fitz.Matrix(200 / 72, 200 / 72)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
        img_arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, 3
        )

        result = ocr_engine.ocr(img_arr, cls=True)
        if result and result[0]:
            lines = [r[1][0] for r in result[0] if r and r[1] and r[1][0].strip()]
            if lines:
                pages_text.append(f"[Trang {page_num + 1}]\n" + "\n".join(lines))

    doc.close()
    return "\n\n".join(pages_text), len(doc)



def _extract_pdf(data: bytes) -> tuple[str, int]:
    """
    PDF extraction với 2 lớp:
    Layer 1: pdfplumber — nhanh, text-based PDF
    Layer 2: PaddleOCR (lang='vi') — khi text rỗng hoặc bị lỗi font
    """
    import pdfplumber
    pages_text = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for i, page in enumerate(pdf.pages):
            t = page.extract_text()
            if t and t.strip():
                pages_text.append(f"[Trang {i+1}]\n{t.strip()}")
    text = "\n\n".join(pages_text)

    # ── Check cần OCR không ────────────────────────────────────
    if _is_garbled(text):
        logger.info(f"[file_parser] pdfplumber text garbled or empty ({len(text)} chars) → OCR")
        text, page_count = _ocr_pdf_paddleocr(data)
        return text, page_count

    return text, len(pages_text)


def _extract_docx(data: bytes) -> tuple[str, int]:
    """DOCX (Word 2007+) → python-docx."""
    from docx import Document
    doc = Document(io.BytesIO(data))
    paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    # Lấy thêm text từ tables
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
            if row_text:
                paragraphs.append(row_text)
    text = "\n\n".join(paragraphs)
    # Đếm sections/headings như "pages"
    sections = sum(1 for p in doc.paragraphs if p.style.name.startswith("Heading"))
    return text, max(sections, 1)


def _extract_doc(data: bytes) -> tuple[str, int]:
    """DOC (Word 97-2003) → mammoth."""
    import mammoth
    result = mammoth.extract_raw_text(io.BytesIO(data))
    text = result.value or ""
    return text, 1


def _extract_pptx(data: bytes) -> tuple[str, int]:
    """PPTX (PowerPoint) → python-pptx, lấy text từng slide."""
    from pptx import Presentation
    prs = Presentation(io.BytesIO(data))
    slides_text = []
    for i, slide in enumerate(prs.slides):
        parts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = " ".join(r.text for r in para.runs if r.text.strip())
                    if line.strip():
                        parts.append(line.strip())
        if parts:
            slides_text.append(f"[Slide {i+1}]\n" + "\n".join(parts))
    return "\n\n".join(slides_text), len(prs.slides)


def _extract_html(data: bytes) -> tuple[str, int]:
    """HTML → BeautifulSoup4, loại bỏ scripts/styles."""
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(data, "html.parser")
        # Loại bỏ script, style, nav, footer
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        text = soup.get_text(separator="\n", strip=True)
    except ImportError:
        # Fallback: strip HTML bằng regex
        text = re.sub(r"<[^>]+>", " ", data.decode("utf-8", errors="ignore"))
    # Normalize
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip(), 1


def _extract_txt(data: bytes) -> tuple[str, int]:
    """TXT / Markdown — đọc trực tiếp."""
    text = data.decode("utf-8", errors="ignore")
    return text.strip(), 1
