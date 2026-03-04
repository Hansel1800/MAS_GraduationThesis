"""
API Router cho BAV Regulation Agent - Hỏi đáp quy chế HVNH.
Endpoints:
- POST /agents/regulation/chat             - hỏi đáp quy chế
- POST /agents/regulation/documents/ingest - nhập tài liệu (gọi từ n8n)
- GET  /agents/regulation/documents/info   - thống kê knowledge base
"""
import asyncio
import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional
from server.services.embedding_engine import (
    ingest_text_to_collection, COLLECTION_KNOWLEDGE
)


from server.agents.bav_regulation_agent import chat_with_regulation_agent, REGULATION_COLLECTION
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("api.bav_regulation")

router = APIRouter(prefix="/agents/regulation", tags=["Agent: Regulation 📋"])


# =====================================================
# SCHEMAS
# =====================================================
class ChatRequest(BaseModel):
    query: str
    chat_history: Optional[list[dict]] = None

    class Config:
        json_schema_extra = {
            "example": {
                "query": "Quy định điểm số để được xét học bổng khuyến khích học tập là gì?",
                "chat_history": []
            }
        }


class IngestRequest(BaseModel):
    """Nhận tài liệu từ n8n để nhúng vào ChromaDB."""
    content: str = Field(..., description="Nội dung văn bản quy chế (text/markdown)")
    source: str = Field(..., description="Tên file hoặc URL nguồn")
    title: str = Field(default="", description="Tiêu đề tài liệu")
    page: str = Field(default="", description="Số trang hoặc chương mục")
    doc_type: str = Field(default="quy_che", description="Loại tài liệu: quy_che, thong_bao, quy_dinh")


# =====================================================
# ENDPOINTS
# =====================================================
@router.post("/chat")
async def chat(request: ChatRequest):
    """Hỏi đáp về quy chế, chính sách của Học viện Ngân hàng."""
    logger.info(f"[API] POST /agents/regulation/chat - Query: {request.query[:80]}")
    try:
        result = await chat_with_regulation_agent(
            query=request.query,
            chat_history=request.chat_history
        )
        return {
            "status": "success",
            "response": result["response"],
            "sources": result["sources"],
            "tool_calls": result["tool_calls"],
        }
    except Exception as e:
        logger.error(f"[API] chat lỗi: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """SSE streaming: Hỏi đáp quy chế — stream token-by-token để giảm perceived latency."""
    logger.info(f"[API] POST /agents/regulation/chat/stream - Query: {request.query[:80]}")

    async def event_generator():
        try:
            result = await chat_with_regulation_agent(
                query=request.query,
                chat_history=request.chat_history
            )
            response_text = result.get("response", "")
            sources = result.get("sources", [])
            tool_calls = result.get("tool_calls", [])

            # Stream word-by-word for natural feel
            words = response_text.split(" ")
            for i, word in enumerate(words):
                chunk = word + ("" if i == len(words) - 1 else " ")
                yield f"data: {json.dumps({'type': 'token', 'content': chunk}, ensure_ascii=False)}\n\n"
                await asyncio.sleep(0.015)   # ~65 words/sec

            if sources:
                yield f"data: {json.dumps({'type': 'sources', 'sources': sources}, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'type': 'done', 'tool_calls': tool_calls}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] stream regulation lỗi: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )



# ──────────────────────────────────────────────────────────────────
# MULTI-FORMAT FILE INGEST — PDF, DOCX, DOC, PPTX, HTML, TXT
# Nhận URL file từ n8n → detect format → extract text → index ChromaDB
# ──────────────────────────────────────────────────────────────────
class IngestFileRequest(BaseModel):
    file_url: str = Field(
        ...,
        description="URL trực tiếp đến file (pdf, docx, doc, pptx, html...)",
        alias="pdf_url",  # alias để tương thích với n8n đang dùng 'pdf_url'
    )
    source: str = Field(default="", description="URL trang chứa file (cho metadata)")
    doc_type: str = Field(default="quy_che", description="Loại: quy_che, thong_bao, hoc_bong...")
    title: str = Field(default="", description="Tiêu đề tài liệu")
    filename_hint: str = Field(default="", description="Tên file nếu URL không có extension")

    model_config = {"populate_by_name": True}


@router.post(
    "/documents/ingest-file",
    summary="[n8n → FastAPI] Download file (PDF/DOCX/PPTX/HTML/DOC) + Extract + Index ChromaDB",
    description="""
Endpoint tổng quát — tự động nhận diện định dạng và extract text:

| Format | Thư viện | Ghi chú |
|--------|----------|---------|
| `.pdf` | pdfplumber | Text-based PDF |
| `.docx` | python-docx | Word 2007+ |
| `.doc` | mammoth | Word 97-2003 (legacy) |
| `.pptx` | python-pptx | PowerPoint |
| `.html/.htm` | BeautifulSoup4 | Tự strip nav/footer |
| `.txt/.md` | built-in | Đọc trực tiếp |

**n8n body (`has_file == true` switch):**
```json
{
  "pdf_url":  "{{ $json.file_url }}",
  "source":   "{{ $json.source_url }}",
  "doc_type": "quy_che",
  "title":    "{{ $json.title }}"
}
```
    """,
)
@router.post("/documents/ingest-pdf", include_in_schema=False)  # backward-compat alias
async def ingest_file(request: IngestFileRequest):
    """
    Pipeline:
    1. Download file từ URL (httpx async, max 30s)
    2. Detect format → extract text (file_parser.py)
    3. Validate text không rỗng
    4. Chunk → embed → upsert ChromaDB (COLLECTION_KNOWLEDGE)
    """
    import httpx
    from server.services.file_parser import extract_text_from_bytes, detect_format

    file_url = request.file_url
    logger.info(f"[API] POST /documents/ingest-file - url: {file_url[:80]}")

    # ── Bước 1: Download ────────────────────────────────────────
    try:
        async with httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (BAV-RAG-Agent/1.0)"},
        ) as client:
            resp = await client.get(file_url)
            resp.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"Không tải được file: HTTP {e.response.status_code}")
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Timeout khi tải file (>30s)")

    if len(resp.content) < 100:
        raise HTTPException(status_code=422, detail="File quá nhỏ hoặc rỗng")

    # ── Bước 2: Extract text ────────────────────────────────────
    content_type = resp.headers.get("content-type", "")
    # Ưu tiên filename_hint, rồi path của URL, rồi Content-Type
    filename = request.filename_hint or file_url.split("?")[0].split("/")[-1] or "file.bin"
    parsed = extract_text_from_bytes(resp.content, filename, content_type)

    if not parsed["ok"]:
        raise HTTPException(
            status_code=422,
            detail=f"Không extract được text từ {parsed['format'].upper()}: {parsed.get('error', 'empty content')}. "
                   f"PDF scan ảnh cần OCR, DOC cũ cần convert."
        )

    full_text = parsed["text"]
    if len(full_text.strip()) < 50:
        raise HTTPException(status_code=422, detail="Nội dung extract quá ngắn (<50 ký tự)")

    # ── Bước 3: Index ChromaDB ──────────────────────────────────
    source = request.source or file_url
    chunk_count = ingest_text_to_collection(
        collection_name=COLLECTION_KNOWLEDGE,
        text=full_text,
        source=source,
        extra_metadata={
            "doc_type": request.doc_type,
            "title": request.title or filename,
            "file_url": file_url,
            "file_format": parsed["format"],
            "pages": str(parsed["pages"]),
        },
        chunk_size=600,
        chunk_overlap=80,
    )

    logger.info(
        f"[ingest-file] OK | format={parsed['format']} | pages={parsed['pages']} | "
        f"chars={parsed['char_count']} → {chunk_count} chunks | source={source[:60]}"
    )
    return {
        "status": "ok",
        "file_url": file_url,
        "format": parsed["format"],
        "pages_extracted": parsed["pages"],
        "char_count": parsed["char_count"],
        "chunks_indexed": chunk_count,
        "collection": COLLECTION_KNOWLEDGE,
    }



@router.post("/documents/ingest", summary="[n8n → FastAPI] Nhận văn bản text/markdown → index ChromaDB")
async def ingest_document(request: IngestRequest):
    """
    Nhận tài liệu quy chế từ n8n:
    1. Clean noise (regex)
    2. Chunk text
    3. Embed + Upsert vào ChromaDB (embedding_engine)
    4. Lưu metadata vào PostgreSQL
    """
    logger.info(f"[API] POST /agents/regulation/documents/ingest - source: {request.source}, {len(request.content)} chars")
    
    if len(request.content.strip()) < 50:
        raise HTTPException(status_code=400, detail="Nội dung tài liệu quá ngắn (< 50 ký tự)")
    
    try:
        # Dùng embedding engine thống nhất — clean → chunk → embed → upsert ChromaDB
        chunk_count = ingest_text_to_collection(
            collection_name=COLLECTION_KNOWLEDGE,
            text=request.content,
            source=request.source,
            extra_metadata={
                "title": request.title,
                "page": request.page,
                "doc_type": request.doc_type,
            },
        )
        if chunk_count == 0:
            raise HTTPException(status_code=400, detail="Không index được document (nội dung quá ngắn sau khi clean)")
        
        logger.info(f"[Ingest] Embedded {chunk_count} chunks từ '{request.source}'")

        # Lưu metadata vào PostgreSQL (tuỳ chọn — không block)
        try:
            from server.core.database import SessionLocal
            from server.models.documents import Document
            db = SessionLocal()
            existing = db.query(Document).filter(Document.source_url == request.source).first()
            if existing:
                existing.content = request.content[:50000]
                existing.processing_status = "done"
                existing.chunk_count = chunk_count
                existing.chroma_collection = COLLECTION_KNOWLEDGE
            else:
                db.add(Document(
                    title=request.title or request.source,
                    content=request.content[:50000],
                    doc_type=request.doc_type,
                    source_url=request.source,
                    language="vi",
                    processing_status="done",
                    chunk_count=chunk_count,
                    chroma_collection=COLLECTION_KNOWLEDGE,
                ))
            db.commit()
        except Exception as db_err:
            logger.warning(f"[Ingest] PostgreSQL lưu metadata thất bại (non-critical): {db_err}")
        finally:
            db.close()

        return {
            "status": "ok",
            "source": request.source,
            "chunks_indexed": chunk_count,
            "collection": COLLECTION_KNOWLEDGE,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[Ingest] Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    logger.info(f"[API] POST /agents/regulation/documents/ingest - source: {request.source}, {len(request.content)} chars")
    
    if len(request.content.strip()) < 50:
        raise HTTPException(status_code=400, detail="Nội dung tài liệu quá ngắn (< 50 ký tự)")
    
    try:
        from langchain_openai import OpenAIEmbeddings
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from server.core.database import SessionLocal
        from server.models.documents import Document, DocumentChunk
        import uuid

        # ── 1. Chia nhỏ văn bản ──────────────────────────────────
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", " "]
        )
        chunks = splitter.split_text(request.content)
        if not chunks:
            raise HTTPException(status_code=400, detail="Không thể chia nhỏ tài liệu")

        # ── 2. Embedding ─────────────────────────────────────────
        embeddings_model = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.OPENAI_API_KEY
        )
        vectors = embeddings_model.embed_documents(chunks)

        # ── 3. Upsert vào ChromaDB ───────────────────────────────
        client = chromadb.HttpClient(
            host=settings.CHROMA_DB_HOST,
            port=settings.CHROMA_DB_PORT
        )
        collection = client.get_or_create_collection(
            name=REGULATION_COLLECTION,
            metadata={"description": "Quy chế và chính sách Học viện Ngân hàng"}
        )
        chunk_ids = [str(uuid.uuid4()) for _ in chunks]
        metadatas = [{
            "source": request.source,
            "title": request.title,
            "page": request.page,
            "doc_type": request.doc_type,
            "chunk_index": str(i),
        } for i in range(len(chunks))]

        collection.upsert(
            ids=chunk_ids,
            documents=chunks,
            embeddings=vectors,
            metadatas=metadatas
        )
        logger.info(f"[Ingest] ChromaDB: upserted {len(chunks)} chunks")

        # ── 4. Lưu vào PostgreSQL (tai_lieu + phan_doan_tai_lieu) ─
        db = SessionLocal()
        try:
            # Tìm hoặc tạo document record (dedup theo source URL)
            existing = db.query(Document).filter(
                Document.source_url == request.source
            ).first()

            if existing:
                # Cập nhật nếu đã tồn tại
                existing.content = request.content[:50000]
                existing.processing_status = "done"
                existing.chunk_count = len(chunks)
                existing.chroma_collection = REGULATION_COLLECTION
                doc_id = existing.id
                # Xóa chunks cũ
                db.query(DocumentChunk).filter(
                    DocumentChunk.document_id == doc_id
                ).delete()
                logger.info(f"[Ingest] PostgreSQL: cập nhật document {doc_id}")
            else:
                # Tạo mới
                doc = Document(
                    title=request.title or request.source,
                    content=request.content[:50000],
                    doc_type=request.doc_type,
                    source_url=request.source,
                    language="vi",
                    processing_status="done",
                    chunk_count=len(chunks),
                    chroma_collection=REGULATION_COLLECTION,
                )
                db.add(doc)
                db.flush()  # get generated UUID
                doc_id = doc.id
                logger.info(f"[Ingest] PostgreSQL: tạo mới document {doc_id}")

            # Lưu chunks
            for i, (chunk_text, chroma_id) in enumerate(zip(chunks, chunk_ids)):
                db_chunk = DocumentChunk(
                    document_id=doc_id,
                    chunk_index=i,
                    content=chunk_text,
                    chunk_metadata={"source": request.source, "doc_type": request.doc_type},
                    chroma_id=chroma_id,
                )
                db.add(db_chunk)

            db.commit()
            logger.info(f"[Ingest] PostgreSQL: saved {len(chunks)} chunks")

        except Exception as db_err:
            db.rollback()
            logger.warning(f"[Ingest] PostgreSQL lỗi (vẫn OK với ChromaDB): {db_err}")
        finally:
            db.close()

        return {
            "status": "success",
            "message": f"Đã nhúng {len(chunks)} đoạn vào ChromaDB và lưu vào PostgreSQL",
            "source": request.source,
            "chunks_count": len(chunks),
            "collection": REGULATION_COLLECTION,
            "doc_id": str(doc_id) if 'doc_id' in locals() else None,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] ingest lỗi: {e}")
        raise HTTPException(status_code=500, detail=f"Lỗi embedding: {str(e)}")



@router.get("/documents/info")
async def get_info():
    """Thống kê knowledge base quy chế hiện tại."""
    try:
        client = chromadb.HttpClient(
            host=settings.CHROMA_DB_HOST,
            port=settings.CHROMA_DB_PORT
        )
        
        try:
            collection = client.get_collection(name=REGULATION_COLLECTION)
            count = collection.count()
            status = "ready" if count > 0 else "empty"
        except Exception:
            count = 0
            status = "not_created"
        
        return {
            "agent": "BAV Regulation Agent",
            "collection": REGULATION_COLLECTION,
            "status": status,
            "document_chunks": count,
            "tools": [
                {"name": "search_regulation", "description": "Tra cứu điều khoản quy chế HVNH"},
            ],
            "ingest_endpoint": "POST /agents/regulation/documents/ingest",
            "note": "Gọi endpoint /documents/ingest để nạp tài liệu quy chế từ n8n pipeline",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ══════════════════════════════════════════════════════════════
# ADMIN: Crawl tất cả HVNH URLs → index ChromaDB — 1 lần setup
# Sau đó n8n Schedule Trigger gọi endpoint này mỗi ngày/tuần
# ══════════════════════════════════════════════════════════════
@router.post(
    "/admin/crawl-all",
    summary="[Admin / n8n Schedule] Crawl toàn bộ HVNH URLs → index ChromaDB",
    description="""
**Dùng để:**
1. Seed lần đầu toàn bộ `hvnh_knowledge_base`
2. n8n Schedule Trigger gọi mỗi ngày để cập nhật tự động

**n8n Schedule node config:**
- Trigger: Every day at 02:00 AM
- HTTP Request: POST `{NGROK}/api/v1/agents/regulation/admin/crawl-all`
- Body: `{"max_priority": 2}`

**Kết quả trả về:** summary từng URL — indexed / skipped / failed
    """,
)
async def crawl_all_hvnh(
    max_priority: int = 2,    # chỉ crawl priority 1 & 2
    dry_run: bool = False,    # True = chỉ liệt kê URLs, không crawl thật
    crawl_files: bool = True, # True = cũng crawl PDF/DOCX/PPTX bên trong trang
):
    """
    Pipeline Deep Crawl:
    1. Đọc HVNH_CRAWL_URLS từ hvnh_urls.py (filter theo max_priority)
    2. Fetch từng URL via httpx → extract surface text
    3. Detect PDF/DOCX/PPTX links trong HTML
    4. Download từng file → extract text via file_parser
    5. Index tất cả vào ChromaDB (hvnh_knowledge_base)
    """
    import httpx, re
    from server.data.hvnh_urls import HVNH_CRAWL_URLS
    from server.services.file_parser import extract_text_from_bytes

    # Regex tìm tất cả file hỗ trợ trong HTML anchor tags
    FILE_LINK_RE = re.compile(
        r'href=["\']([^"\']*\.(?:pdf|docx|doc|pptx|ppt)(?:\?[^"\']*)?)["\']',
        re.IGNORECASE,
    )
    HVNH_BASE = "https://hvnh.edu.vn"

    urls_to_crawl = sorted(
        [u for u in HVNH_CRAWL_URLS if u["priority"] <= max_priority],
        key=lambda x: x["priority"],
    )

    if dry_run:
        return {
            "dry_run": True,
            "total_urls": len(urls_to_crawl),
            "crawl_files_enabled": crawl_files,
            "urls": [{"url": u["url"], "doc_type": u["doc_type"], "priority": u["priority"]}
                     for u in urls_to_crawl],
        }

    results = []
    pdf_results = []
    success = skip = fail = 0
    pdf_indexed = pdf_fail = 0

    async with httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True,
        headers={"User-Agent": "Mozilla/5.0 (BAV-RAG-DeepCrawl/1.0)"},
    ) as client:

        for entry in urls_to_crawl:
            url = entry["url"]
            result_entry = {"url": url, "doc_type": entry["doc_type"], "status": ""}

            try:
                # ── Bước 1: Fetch page HTML ──────────────────────
                resp = await client.get(url)
                resp.raise_for_status()
                content_type = resp.headers.get("content-type", "").lower()
                raw_html = resp.content

                # ── Bước 2: Extract surface text ─────────────────
                parsed = extract_text_from_bytes(
                    raw_html,
                    filename=url.split("?")[0].split("/")[-1] or "page.html",
                    content_type=content_type,
                )
                text = parsed.get("text", "")
                if text and len(text.strip()) >= 150:
                    ingest_text_to_collection(
                        collection_name=COLLECTION_KNOWLEDGE,
                        text=text[:60000],
                        source=url,
                        extra_metadata={"doc_type": entry["doc_type"], "title": entry["title"]},
                        chunk_size=600, chunk_overlap=80,
                    )
                    result_entry.update({"status": "indexed", "surface_chars": len(text)})
                    success += 1
                else:
                    result_entry.update({"status": "skipped", "reason": f"too short ({len(text)} chars)"})
                    skip += 1

                # ── Bước 3: Detect file links (PDF/DOCX/PPTX) ────
                if crawl_files:
                    html_str = raw_html.decode("utf-8", errors="ignore")
                    found_links = FILE_LINK_RE.findall(html_str)
                    # Normalize relative links → absolute
                    abs_links = []
                    for lnk in found_links:
                        if lnk.startswith("http"):
                            abs_links.append(lnk)
                        elif lnk.startswith("/"):
                            abs_links.append(HVNH_BASE + lnk)
                    abs_links = list(dict.fromkeys(abs_links))  # de-dup

                    result_entry["files_found"] = len(abs_links)

                    # ── Bước 4: Download & index từng file ─────────
                    for file_url in abs_links[:10]:  # tối đa 10 files/trang
                        fname = file_url.split("?")[0].split("/")[-1] or "doc.pdf"
                        try:
                            fw = await client.get(file_url)
                            fw.raise_for_status()
                            fct = fw.headers.get("content-type", "")
                            fparsed = extract_text_from_bytes(fw.content, fname, fct)
                            ftext = fparsed.get("text", "")

                            if ftext and len(ftext.strip()) >= 100:
                                fc = ingest_text_to_collection(
                                    collection_name=COLLECTION_KNOWLEDGE,
                                    text=ftext[:60000],
                                    source=file_url,
                                    extra_metadata={
                                        "doc_type": entry["doc_type"],
                                        "title": fname,
                                        "file_format": fparsed.get("format", ""),
                                        "parent_url": url,
                                    },
                                    chunk_size=600, chunk_overlap=80,
                                )
                                pdf_results.append({"file": fname, "format": fparsed.get("format"), "chunks": fc, "status": "indexed"})
                                pdf_indexed += 1
                            else:
                                pdf_results.append({"file": fname, "status": "skipped", "reason": "empty or scan"})

                        except Exception as fe:
                            pdf_results.append({"file": fname, "status": "failed", "reason": str(fe)[:80]})
                            pdf_fail += 1

                        await asyncio.sleep(0.3)

            except httpx.HTTPStatusError as e:
                result_entry.update({"status": "failed", "reason": f"HTTP {e.response.status_code}"})
                fail += 1
            except Exception as e:
                result_entry.update({"status": "failed", "reason": str(e)[:100]})
                fail += 1

            results.append(result_entry)
            await asyncio.sleep(0.5)

    # Total ChromaDB count
    try:
        from server.services.embedding_engine import get_chroma_client
        cc = get_chroma_client().get_collection(COLLECTION_KNOWLEDGE).count()
    except Exception:
        cc = -1

    logger.info(
        f"[crawl-all] Done | pages: {success} indexed, {skip} skipped, {fail} failed"
        f" | files: {pdf_indexed} indexed, {pdf_fail} failed | total_chunks={cc}"
    )

    return {
        "status": "done",
        "summary": {
            "pages_indexed": success,
            "pages_skipped": skip,
            "pages_failed": fail,
            "files_indexed": pdf_indexed,
            "files_failed": pdf_fail,
        },
        "knowledge_base_total_chunks": cc,
        "page_results": results,
        "file_results": pdf_results,
    }


