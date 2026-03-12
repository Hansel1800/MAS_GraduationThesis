"""
Deep Crawl Service cho Regulation Documents (Quy định, Quy chế HVNH).

Luồng:
  1. Fetch listing page (vd: /pdt/vn/qdhvnh)
  2. Tìm tất cả link "Tại đây" trong cột XEM VĂN BẢN
  3. Mỗi link có thể là:
     a. File PDF/DOCX trực tiếp → download + extract
     b. Trang HTML trung gian  → vào trong → tìm link file đính kèm
  4. Dedup theo source_url trong PostgreSQL
  5. Index mới vào ChromaDB (COLLECTION_KNOWLEDGE)
  6. Trả về danh sách tài liệu mới (để n8n gửi Telegram)
"""
import re
import asyncio
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urljoin, urlparse, parse_qs, unquote

import httpx
from bs4 import BeautifulSoup

from server.services.file_parser import extract_text_from_bytes
from server.services.embedding_engine import ingest_text_to_collection, COLLECTION_KNOWLEDGE
from server.core.logging_config import setup_logger

logger = setup_logger("services.deep_crawl")

HVNH_BASE = "https://hvnh.edu.vn"
HEADERS = {"User-Agent": "Mozilla/5.0 (BAV-DeepCrawler/2.0)"}

# File extensions mà chúng ta có thể extract text
FILE_EXTS = re.compile(r"\.(pdf|docx|doc|pptx|ppt|txt)(\?.*)?$", re.IGNORECASE)
HTML_EXTS = re.compile(r"\.html?(\?.*)?$", re.IGNORECASE)


def _normalize_url(href: str, base_url: str) -> str:
    """Chuẩn hóa relative URL thành absolute URL."""
    if href.startswith("http"):
        return href
    return urljoin(base_url, href)


def _is_file_url(url: str) -> bool:
    """Kiểm tra URL có trỏ thẳng đến file tài liệu không."""
    path = urlparse(url).path
    return bool(FILE_EXTS.search(path))


def _is_html_url(url: str) -> bool:
    path = urlparse(url).path
    return bool(HTML_EXTS.search(path)) or path.endswith("/")


# ── HTML entity map thường gặp trong HVNH ───────────────────────────────────────
HTML_ENTITIES = {
    "&nbsp;": " ", "&amp;": "&", "&lt;": "<", "&gt;": ">",
    "&quot;": '"', "&#39;": "'", "&apos;": "'",
    "&#160;": " ", "&#8211;": "–", "&#8212;": "—", "&#8230;": "…",
}

# ── Boilerplate patterns HVNH (nav, footer, UI text) ──────────────────────
_BOILERPLATE_RE = re.compile(
    r"^("
    r"Trang chủ|Tiếng Việt|Đăng nhập|Đăng ký|Tìm kiếm|Menu|Navigation|"
    r"Cookie|Copyright|© \d{4}|All rights reserved|"
    r"Tải app|Download app|Follow us|Share|"
    r"Bản quyền thuộc|Phản hồi|Liên hệ với chúng tôi|"
    r"Lên đầu trang|Back to top|Về đầu trang|"
    r"Xem thêm|Read more|Click here|"
    r"Số lượt truy cập|Lượt xem|Lượt tải|"
    r"Hotline|Email:|Tel:|Fax:|Số điện thoại:|Fax:|Địa chỉ:|"
    r"Theo dõi chúng tôi|Kết nối với|Mạng xã hội"
    r").*$",
    re.IGNORECASE,
)

# ── Dòng chỉ gồm số / ký tự đặc biệt — không có từ thật ──────────────────
_NOISE_LINE_RE = re.compile(r"^[\d\s\W]+$")


def _clean_text(raw: str) -> str:
    """
    Pipeline 6 bước làm sạch text trước khi embed vào ChromaDB.

    Giữ lại : nội dung quy chế, điều khoản, thông báo, văn bản pháp lý.
    Loại bỏ : HTML noise, boilerplate nav/footer, dòng nhiễu, duplicate.
    """
    if not raw or not raw.strip():
        return ""

    text = raw

    # Bước 1 — Decode HTML entities
    for entity, replacement in HTML_ENTITIES.items():
        text = text.replace(entity, replacement)
    text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), text)

    # Bước 2 — Xóa block <script> và <style> hoàn toàn
    text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL | re.IGNORECASE)

    # Bước 3 — Chuyển block-level tags thành newline, strip phần còn lại
    text = re.sub(r"<(?:br|p|div|li|tr|h[1-6])[^>]*>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)

    # Bước 4 — Chuẩn hóa whitespace
    text = re.sub(r"[ \t\r\f\v]+", " ", text)   # nhiều space/tab → 1 space
    text = re.sub(r"\n{3,}", "\n\n", text)        # nhiều newline → 2 newlines

    # Bước 5 — Lọc từng dòng
    seen_lines: set[str] = set()
    kept_lines: list[str] = []

    for line in text.splitlines():
        line = line.strip()

        # bỏ dòng rỗng / quá ngắn (< 5 ký tự)
        if len(line) < 5:
            continue

        # bỏ boilerplate
        if _BOILERPLATE_RE.match(line):
            continue

        # bỏ dòng chỉ chứa URL
        if re.match(r"^https?://\S+$", line):
            continue

        # bỏ dòng chỉ số/ký tự đặc biệt (không có từ tiếng Việt/Anh)
        if _NOISE_LINE_RE.match(line):
            continue

        # bỏ dòng trùng (thường TOC lặp lại heading trong body)
        line_key = re.sub(r"\s+", " ", line.lower())
        if line_key in seen_lines:
            continue
        seen_lines.add(line_key)

        # bỏ dòng toàn chữ HOA dài (thường là header trang web thương mại)
        if len(line) > 20 and line.isupper():
            continue

        kept_lines.append(line)

    # Bước 6 — Gộp lại
    result = "\n".join(kept_lines).strip()
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result


def _extract_pdf_from_viewer_iframe(html: str, base_url: str) -> list[str]:
    """
    Detect pattern ``<iframe src=".../viewer.aspx?pdf_url=REAL_PDF_URL">``
    và trả về list các URL PDF thật sự.
    
    Ví dụ HVNH:
      src="https://hvnh.edu.vn/medias/pdf/viewer/viewer.aspx
            ?pdf_url=https://hvnh.edu.vn/medias/.../ban_hanh_QC.pdf"
    """
    results = []
    soup = BeautifulSoup(html, "html.parser")
    
    # Tìm trong <iframe>
    for iframe in soup.find_all("iframe", src=True):
        src = iframe["src"]
        parsed = urlparse(src)
        qs = parse_qs(parsed.query)
        
        # Pattern 1: ?pdf_url=...
        if "pdf_url" in qs:
            pdf_url = unquote(qs["pdf_url"][0])
            if pdf_url.startswith("http"):
                results.append(pdf_url)
            else:
                results.append(_normalize_url(pdf_url, base_url))
            continue
        
        # Pattern 2: iframe src trực tiếp là file PDF
        if _is_file_url(src):
            results.append(_normalize_url(src, base_url))
    
    # Tìm trong <embed src="..."> và <object data="...">
    for tag in soup.find_all(["embed", "object"]):
        src = tag.get("src") or tag.get("data", "")
        if src and _is_file_url(src):
            results.append(_normalize_url(src, base_url))
    
    # Tìm trong onclick / data-url attribute chứa .pdf (thường gặp trong ASP.NET của HVNH)
    PDF_IN_ATTR = re.compile(r'https?://[^"\' ]+\.pdf[?a-zA-Z0-9%=._-]*', re.IGNORECASE)
    for match in PDF_IN_ATTR.finditer(html):
        results.append(match.group(0))
    
    # Thêm pattern đặc biệt cho HVNH: /medias/pdf/...
    PDF_RELATIVE = re.compile(r'/medias/pdf/[^"\' ]+\.pdf[?a-zA-Z0-9%=._-]*', re.IGNORECASE)
    for match in PDF_RELATIVE.finditer(html):
        results.append(_normalize_url(match.group(0), base_url))
    
    return list(dict.fromkeys(results))  # dedup, preserve order


def _extract_file_links_from_html(html: str, base_url: str) -> list[str]:
    """
    Tìm tất cả link file (PDF/DOCX/...) trong một trang HTML.
    Xử lý cả 3 pattern:
    1. <a href="file.pdf">                       → link trực tiếp
    2. <iframe src="viewer.aspx?pdf_url=file.pdf"> → iframe PDF viewer
    3. <embed src="file.pdf">, <object data="..."> → embedded object
    """
    soup = BeautifulSoup(html, "html.parser")
    links = []
    
    # Pattern 1: <a href> direct file links
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        url = _normalize_url(href, base_url)
        if _is_file_url(url):
            links.append(url)
    
    # Pattern 2 & 3: iframe viewer + embed
    viewer_links = _extract_pdf_from_viewer_iframe(html, base_url)
    links.extend(viewer_links)
    
    return list(dict.fromkeys(links))  # unique


def _extract_article_links_from_listing(html: str, base_url: str) -> list[dict]:
    """
    Phân tích trang listing quy định / thông báo.
    Tìm link "Tại đây" hoặc bất kỳ link nào trong cột xem văn bản.
    Trả về: [{url, title, date}]
    """
    soup = BeautifulSoup(html, "html.parser")
    results = []

    # Tìm tất cả thẻ <a> có text "Tai đây / tại đây / Xem" hoặc nằm trong td
    tai_day_keywords = {"tại đây", "tai day", "xem", "download", "tải về", "view"}

    for a in soup.find_all("a", href=True):
        text = a.get_text(strip=True).lower()
        href = a["href"].strip()
        if not href or href == "#":
            continue
        url = _normalize_url(href, base_url)

        # Lấy title từ row cha hoặc attribute
        title = a.get("title", "").strip()
        if not title:
            # Tìm trong cùng row <tr>
            row = a.find_parent("tr")
            if row:
                cells = row.find_all("td")
                if cells:
                    title = cells[0].get_text(" ", strip=True)[:200]
            if not title:
                title = a.get_text(strip=True) or url.split("/")[-1]

        # Lấy ngày (nếu có trong row)
        date_str = ""
        row = a.find_parent("tr")
        if row:
            for td in row.find_all("td"):
                td_text = td.get_text(strip=True)
                # Detect ngày dạng dd/mm/yyyy hoặc dd-mm-yyyy
                date_match = re.search(r"(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})", td_text)
                if date_match:
                    date_str = date_match.group(1)
                    break

        if any(kw in text for kw in tai_day_keywords) or _is_file_url(url) or ".pdf" in url.lower():
            results.append({"url": url, "title": title, "date": date_str})

    # Cũng lấy link từ trang dạng article list (có <h3>/<h2> + link bài đăng)
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text = a.get_text(strip=True)
        if not href or href == "#" or not text or len(text) < 5:
            continue
        
        # Bỏ qua các link boilerplate
        if text in ["Giới thiệu", "Xem thêm", "Trang chủ", "Menu"]:
            continue

        url = _normalize_url(href, base_url)
        # Lấy link bài viết/article detail (chứa /pdt/vn/ hoặc /vi/)
        if ("/pdt/vn/" in url or "/ctsv/vn/" in url) and url not in [r["url"] for r in results]:
            title = text[:200]
            results.append({"url": url, "title": title, "date": ""})

    # Dedup theo url
    seen = set()
    unique = []
    for r in results:
        if r["url"] not in seen:
            seen.add(r["url"])
            unique.append(r)
    return unique


def _is_already_indexed(source_url: str) -> bool:
    """Kiểm tra source_url đã được index vào PostgreSQL chưa."""
    try:
        from server.core.database import SessionLocal
        from server.models.documents import Document
        db = SessionLocal()
        try:
            exists = db.query(Document).filter(Document.source_url == source_url).first()
            return exists is not None
        finally:
            db.close()
    except Exception:
        return False  # Nếu DB lỗi, vẫn index lại


def _save_to_postgres(title: str, source_url: str, doc_type: str, chunk_count: int, text: str, raw_path: str = None, proc_path: str = None):
    """Lưu metadata tài liệu mới vào PostgreSQL kèm đường dẫn file."""
    try:
        from server.core.database import SessionLocal
        from server.models.documents import Document
        db = SessionLocal()
        try:
            doc = Document(
                title=title,
                content=text[:50000],
                doc_type=doc_type,
                source_url=source_url,
                language="vi",
                processing_status="done",
                chunk_count=chunk_count,
                chroma_collection=COLLECTION_KNOWLEDGE,
                raw_file_path=raw_path,
                processed_file_path=proc_path
            )
            db.add(doc)
            db.commit()
            logger.info(f"[DeepCrawl] PostgreSQL saved: {title[:60]} with paths")
        except Exception as db_err:
            db.rollback()
            logger.warning(f"[DeepCrawl] PostgreSQL save failed: {db_err}")
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"[DeepCrawl] PostgreSQL unavailable: {e}")


async def deep_crawl_regulation_listing(
    listing_url: str = "https://hvnh.edu.vn/pdt/vn/qdhvnh",
    doc_type: str = "quy_che",
    max_articles: int = 50,
    dry_run: bool = False,
) -> dict:
    """
    Pipeline chính:
    1. Fetch listing page → lấy tất cả link "Tại đây" + bài viết
    2. Mỗi link:
       - Nếu là file (pdf/docx) → download trực tiếp
       - Nếu là HTML → vào trong → tìm file đính kèm
    3. Extract text → dedup → index ChromaDB + PostgreSQL
    4. Trả về danh sách tài liệu MỚI (chưa từng index)
    """
    new_docs = []
    skipped = 0
    failed = []
    indexed = 0

    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, headers=HEADERS) as client:

        # ── Bước 1: Fetch listing page ──────────────────────────
        logger.info(f"[DeepCrawl] Fetching listing: {listing_url}")
        try:
            resp = await client.get(listing_url)
            resp.raise_for_status()
            listing_html = resp.text
        except Exception as e:
            logger.error(f"[DeepCrawl] Cannot fetch listing page: {e}")
            return {"status": "error", "message": f"Không lấy được trang listing: {e}"}

        # ── Bước 2: Parse tất cả link văn bản ───────────────────
        articles = _extract_article_links_from_listing(listing_html, listing_url)
        logger.info(f"[DeepCrawl] Found {len(articles)} article candidates")

        # Giới hạn số bài
        articles = articles[:max_articles]

        for article in articles:
            article_url = article["url"]
            article_title = article["title"]
            article_date = article.get("date", "")

            # ── Bước 3: Xác định link file thực sự ──────────────
            file_urls_to_download: list[dict] = []

            if _is_file_url(article_url):
                # Link trỏ thẳng đến file
                file_urls_to_download.append({"url": article_url, "title": article_title})

            elif _is_html_url(article_url) or "hvnh.edu.vn" in article_url:
                # Link HTML → vào trong tìm file đính kèm
                try:
                    detail_resp = await client.get(article_url)
                    detail_resp.raise_for_status()
                    detail_html = detail_resp.text
                    detail_soup = BeautifulSoup(detail_html, "html.parser")

                    # 🎯 CHỈ TARGET VÀO NỘI DUNG CHÍNH (.news-detail)
                    news_content = detail_soup.select_one(".news-detail") or detail_soup.select_one("[id*='HocvienViewNewsDetailWebPart']")
                    
                    if news_content:
                        # Cập nhật title từ h3 trong news_content
                        article_title = news_content.find("h3").get_text(strip=True)[:200] if news_content.find("h3") else article_title
                        
                        # Tìm link file đính kèm TRONG khung bài viết
                        file_links = []
                        for clean_a in news_content.find_all("a", href=True):
                            a_text = clean_a.get_text(strip=True).lower()
                            a_href = _normalize_url(clean_a["href"], article_url)
                            if any(kw in a_text for kw in ["tại đây", "tai day", "xem", "tải", "download"]) or _is_file_url(a_href) or "drive.google.com" in a_href:
                                file_links.append(a_href)
                        
                        file_links = list(dict.fromkeys(file_links))

                        if file_links:
                            for fl in file_links:
                                file_urls_to_download.append({"url": fl, "title": article_title})
                        
                        # 🎯 TRÍCH XUẤT TEXT CHẤT LƯỢNG CAO
                        body_text = news_content.get_text(separator="\n", strip=True)
                        
                        # Fallback nếu news_content quá ít chữ -> có thể link PDF nằm ngoài news-detail
                        if len(body_text) < 200 and not file_urls_to_download:
                             extra_links = _extract_file_links_from_html(detail_html, article_url)
                             for el in extra_links:
                                 file_urls_to_download.append({"url": el, "title": article_title})

                        # 💾 LƯU DỮ LIỆU ĐỂ HẬU KIỂM
                        from server.services.data_cleaner import clean_text_to_markdown_regex
                        from server.services.data_persistence import save_data
                        
                        cleaned_md = clean_text_to_markdown_regex(body_text, doc_type=doc_type)
                        
                        # Lưu dữ liệu bài viết HTML nếu có nội dung
                        if len(cleaned_md) > 100:
                            save_data(
                                agent="regulation",
                                raw_content=detail_html.encode("utf-8"),
                                processed_md=cleaned_md,
                                source_url=article_url,
                                title=article_title
                            )
                    else:
                        # Fallback khi không thấy .news-detail
                        body_text = detail_soup.get_text("\n", strip=True)
                        
                        # Vẫn cố gắng tìm file link trong toàn trang
                        extra_links = _extract_file_links_from_html(detail_html, article_url)
                        for el in extra_links:
                            file_urls_to_download.append({"url": el, "title": article_title})

                        if len(body_text) >= 150:
                            from server.services.data_cleaner import clean_text_to_markdown_regex
                            from server.services.data_persistence import save_data
                            
                            cleaned_md = clean_text_to_markdown_regex(body_text, doc_type=doc_type)
                            save_data(
                                agent="regulation",
                                raw_content=detail_html.encode("utf-8"),
                                processed_md=cleaned_md,
                                source_url=article_url,
                                title=article_title
                            )
                            
                            if not file_urls_to_download:
                                file_urls_to_download.append({
                                    "url": article_url,
                                    "title": article_title,
                                    "_html_content": cleaned_md,
                                })

                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.warning(f"[DeepCrawl] Cannot fetch detail page {article_url}: {e}")
                    failed.append({"url": article_url, "reason": str(e)[:100]})
                    continue
            else:
                skipped += 1
                continue

            # ── Bước 4: Download + Extract + Index ──────────────
            for file_entry in file_urls_to_download:
                file_url = file_entry["url"]
                file_title = file_entry.get("title", article_title)

                # Dedup: bỏ qua nếu đã index
                if _is_already_indexed(file_url):
                    logger.debug(f"[DeepCrawl] Already indexed, skip: {file_url[:60]}")
                    skipped += 1
                    continue

                if dry_run:
                    new_docs.append({
                        "title": file_title,
                        "url": file_url,
                        "date": article_date,
                        "dry_run": True,
                    })
                    continue

                # Trường hợp đặc biệt: đã có text từ HTML
                if "_html_content" in file_entry:
                    full_text = file_entry["_html_content"]
                    fmt = "html"
                else:
                    # Download file thực sự
                    try:
                        fname = file_url.split("?")[0].split("/")[-1] or "doc.pdf"
                        file_resp = await client.get(file_url)
                        file_resp.raise_for_status()
                        content_type = file_resp.headers.get("content-type", "")
                        parsed = extract_text_from_bytes(file_resp.content, fname, content_type)

                        if not parsed["ok"] or len(parsed.get("text", "").strip()) < 50:
                            logger.warning(f"[DeepCrawl] Extract failed or too short: {file_url[:60]}")
                            failed.append({"url": file_url, "reason": "extract failed or too short"})
                            continue

                        full_text = parsed["text"]
                        fmt = parsed.get("format", "unknown")

                    except Exception as e:
                        logger.warning(f"[DeepCrawl] Download failed {file_url[:60]}: {e}")
                        failed.append({"url": file_url, "reason": str(e)[:100]})
                        continue

                # ------ Clean text trước khi index ------
                from server.services.data_cleaner import clean_text_to_markdown_regex
                full_text = clean_text_to_markdown_regex(full_text, doc_type=doc_type)

                # Validate sau khi clean — bỏ nếu quá ngắn
                if len(full_text.strip()) < 100:
                    logger.warning(
                        f"[DeepCrawl] Text too short after clean ({len(full_text)} chars), skip: "
                        f"{file_url[:60]}"
                    )
                    failed.append({"url": file_url, "reason": "too short after cleaning"})
                    continue

                # 💾 LƯU DỮ LIỆU ĐỂ HẬU KIỂM (Full Flow Update)
                from server.services.data_persistence import save_data
                raw_path, proc_path = save_data(
                    agent="regulation",
                    raw_content=file_resp.content if "_html_content" not in file_entry else detail_html.encode("utf-8"),
                    processed_md=full_text,
                    source_url=file_url,
                    title=file_title
                )

                # Index vào ChromaDB
                chunk_count = ingest_text_to_collection(
                    collection_name=COLLECTION_KNOWLEDGE,
                    text=full_text[:60000],
                    source=file_url,
                    extra_metadata={
                        "doc_type": doc_type,
                        "title": file_title,
                        "published_date": article_date,
                        "parent_url": listing_url,
                    },
                    chunk_size=600,
                    chunk_overlap=80,
                )

                # Lưu PostgreSQL
                _save_to_postgres(
                    title=file_title,
                    source_url=file_url,
                    doc_type=doc_type,
                    chunk_count=chunk_count,
                    text=full_text,
                    raw_path=raw_path,
                    proc_path=proc_path
                )

                indexed += 1
                new_docs.append({
                    "title": file_title,
                    "url": file_url,
                    "date": article_date,
                    "chunks": chunk_count,
                })
                logger.info(f"[DeepCrawl] ✅ Indexed: {file_title[:60]} ({chunk_count} chunks)")
                await asyncio.sleep(0.3)

    logger.info(
        f"[DeepCrawl] Done | new={indexed} | skipped={skipped} | failed={len(failed)}"
    )
    return {
        "status": "done",
        "new_docs": new_docs,
        "total_new": indexed,
        "total_skipped": skipped,
        "total_failed": len(failed),
        "failed_details": failed,
    }
