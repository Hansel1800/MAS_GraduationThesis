"""
Embedding Engine — Reusable text chunking, embedding, and semantic search.

Design:
  - Stateless functions: chunk_text(), embed_and_upsert(), semantic_search()
  - Backed by ChromaDB HttpClient (one connection per call)
  - Supports metadata filtering: major_code, doc_type, source
  - Used by: job_indexer, regulation_agent, major_advisor, research_agent
"""
import hashlib
import re
from typing import Optional
import chromadb
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("service.embedding_engine")


# ──────────────────────────────────────────────────────
# 1. TEXT CLEANER (Strip noise + structured extraction)
# ──────────────────────────────────────────────────────

# Patterns xác định là noise (quảng cáo, nav, cookie)
_NOISE_LINE_PATTERNS = [
    r'(?i)^.*(cookie|accept all|privacy policy|chính sách bảo mật|terms of use).*$',
    r'(?i)^.*(đăng ký nhận|newsletter|subscribe|follow us|follow me).*$',
    r'(?i)^.*(tải app|download app|google play|app store|scan qr).*$',
    r'(?i)^.*(quảng cáo|advertisement|sponsored|promoted content).*$',
    r'(?i)^.*(xem thêm|read more|load more|show more|click here).*$',
    r'(?i)^.*(home|trang chủ|about us|liên hệ|contact us|sitemap)$',
    r'(?i)^.*(share|facebook|twitter|linkedin|zalo|tiktok)\s*$',
    r'(?i)^(copyright|©|\d{4}\s+all rights reserved).*$',
    r'(?i)^.*(đăng nhập|đăng ký|login|register|sign in|sign up).*$',
    r'^https?://\S+$',                         # bare URL lines
    r'^\s*[|]{1,}\s*$',                        # table dividers only
    r'^\s*[-=_*]{4,}\s*$',                     # horizontal rules
    r'^!\[.*?\]\(.*?\)$',                      # markdown images
]

# Compile all patterns once
_COMPILED_NOISE = [re.compile(p, re.MULTILINE) for p in _NOISE_LINE_PATTERNS]

# Patterns để extract thông tin cụ thể
_EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}')
_PHONE_RE = re.compile(r'(?:0|\+84)[3-9]\d{8}')
_SALARY_RE = re.compile(
    r'(?i)(lương|salary|thu nhập|mức thưởng)[:\s]*([^\n]{5,60})'
)
_DEADLINE_RE = re.compile(
    r'(?i)(hạn nộp|deadline|ngày hết hạn)[:\s]*([^\n]{5,40})'
)

# Section heading patterns (để tách đẹp)
_SECTION_HEADINGS = {
    "mo_ta": re.compile(r'(?i)(mô tả công việc|job description|nhiệm vụ|responsibilities)'),
    "yeu_cau": re.compile(r'(?i)(yêu cầu|requirement|qualifications|điều kiện ứng viên)'),
    "quyen_loi": re.compile(r'(?i)(quyền lợi|benefits|phúc lợi|chế độ đãi ngộ)'),
    "nop_ho_so": re.compile(r'(?i)(cách nộp hồ sơ|how to apply|nộp cv|ứng tuyển)'),
}


def clean_jd(raw_markdown: str) -> dict:
    """
    Full structured extraction pipeline cho Job Description.
    
    Returns dict:
        title        — Tiêu đề vị trí (dòng đầu tiên có chữ hoa)
        company      — Tên công ty (nếu detect được)
        salary       — Mức lương (nếu có)
        hr_email     — Email HR (nếu có)
        hr_phone     — Điện thoại HR (nếu có)
        deadline     — Hạn nộp hồ sơ (nếu có)
        jd_summary   — Bản clean đầy đủ, có cấu trúc đẹp
        sections     — {'mo_ta': str, 'yeu_cau': str, 'quyen_loi': str, 'nop_ho_so': str}
        raw_length   — Số ký tự gốc
        clean_length — Số ký tự sau clean
        noise_removed_pct — % ký tự noise đã loại bỏ
    """
    raw = raw_markdown or ""
    raw_len = len(raw)

    # ── Stage 1: Strip HTML tags remnants ─────────────────────
    text = re.sub(r'<[^>]{1,200}>', ' ', raw)

    # ── Stage 2: Remove noise LINES (line-by-line) ────────────
    lines = text.split('\n')
    clean_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            clean_lines.append('')
            continue
        is_noise = any(p.match(stripped) for p in _COMPILED_NOISE)
        if not is_noise:
            clean_lines.append(line.rstrip())
    text = '\n'.join(clean_lines)

    # ── Stage 3: Normalize whitespace ─────────────────────────
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    text = text.strip()

    # ── Stage 4: Extract structured fields ────────────────────
    emails = list(set(_EMAIL_RE.findall(text)))
    phones = list(set(_PHONE_RE.findall(text)))

    hr_email = emails[0] if emails else ""
    hr_phone = phones[0] if phones else ""

    salary_match = _SALARY_RE.search(text)
    salary = salary_match.group(2).strip() if salary_match else ""

    deadline_match = _DEADLINE_RE.search(text)
    deadline = deadline_match.group(2).strip() if deadline_match else ""

    # ── Stage 5: Extract title (first non-empty bold/heading line) ──
    title = ""
    for line in text.split('\n'):
        stripped = line.strip().lstrip('#').strip()
        if stripped and len(stripped) > 5 and len(stripped) < 150:
            # Ưu tiên dòng có # heading
            if line.strip().startswith('#') or stripped.isupper() or stripped.istitle():
                title = stripped
                break
    if not title:
        for line in text.split('\n'):
            stripped = line.strip()
            if 5 < len(stripped) < 150:
                title = stripped
                break

    # ── Stage 6: Split into sections ─────────────────────────
    sections = {"mo_ta": "", "yeu_cau": "", "quyen_loi": "", "nop_ho_so": ""}
    current_section = None
    section_buffer = []
    section_order = []

    for line in text.split('\n'):
        matched_section = None
        for sec_key, sec_re in _SECTION_HEADINGS.items():
            if sec_re.search(line):
                matched_section = sec_key
                break

        if matched_section:
            if current_section and section_buffer:
                sections[current_section] = '\n'.join(section_buffer).strip()
            current_section = matched_section
            section_buffer = [line]
            if matched_section not in section_order:
                section_order.append(matched_section)
        elif current_section:
            section_buffer.append(line)

    if current_section and section_buffer:
        sections[current_section] = '\n'.join(section_buffer).strip()

    clean_len = len(text)
    noise_pct = round((1 - clean_len / raw_len) * 100, 1) if raw_len > 0 else 0.0

    return {
        "title": title,
        "company": "",          # Được điền bởi caller nếu biết
        "salary": salary,
        "hr_email": hr_email,
        "hr_phone": hr_phone,
        "deadline": deadline,
        "jd_summary": text,     # Toàn bộ clean text để embed
        "sections": sections,   # Các phần riêng (để xem trên n8n)
        "raw_length": raw_len,
        "clean_length": clean_len,
        "noise_removed_pct": noise_pct,
    }


def clean_text(raw: str) -> str:
    """
    Simplified clean wrapper — chỉ trả về clean string.
    Dùng khi không cần structured output (vd: regulation docs).
    """
    lines = raw.split('\n')
    clean_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            clean_lines.append('')
            continue
        # Strip HTML
        stripped_html = re.sub(r'<[^>]{1,200}>', ' ', stripped)
        is_noise = any(p.match(stripped_html.strip()) for p in _COMPILED_NOISE)
        if not is_noise:
            clean_lines.append(line.rstrip())

    text = '\n'.join(clean_lines)
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text.strip()


# ──────────────────────────────────────────────────────
# 2. CHUNKER — Tái sử dụng ở mọi agent
# ──────────────────────────────────────────────────────
def chunk_text(
    text: str,
    chunk_size: int = 700,
    chunk_overlap: int = 80,
    separators: list[str] = None
) -> list[str]:
    """
    Chia text thành các đoạn nhỏ (chunks) để embed.
    - chunk_size: Số ký tự mỗi chunk (default 700 → ~180 tokens)
    - chunk_overlap: Số ký tự overlap giữa 2 chunks liên tiếp
    - separators: Ưu tiên ngắt tại đây (mặc định: paragraph > newline > sentence)
    
    Returns: list[str] — danh sách chunks đã được cắt
    """
    if not separators:
        separators = ['\n\n', '\n', '.\n', '. ', ' ']
    
    if len(text) <= chunk_size:
        return [text.strip()] if text.strip() else []
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunk = text[start:].strip()
            if chunk:
                chunks.append(chunk)
            break
        
        # Tìm điểm ngắt tốt nhất từ đầu xuống
        best_break = end
        for sep in separators:
            idx = text.rfind(sep, start + chunk_overlap, end)
            if idx != -1:
                best_break = idx + len(sep)
                break
        
        chunk = text[start:best_break].strip()
        if chunk:
            chunks.append(chunk)
        start = best_break - chunk_overlap
    
    logger.debug(f"[chunk_text] {len(text)} chars → {len(chunks)} chunks (size={chunk_size})")
    return chunks


# ──────────────────────────────────────────────────────
# 3. CHROMADB CLIENT FACTORY
# ──────────────────────────────────────────────────────
def get_chroma_client() -> chromadb.HttpClient:
    return chromadb.HttpClient(
        host=settings.CHROMA_DB_HOST,
        port=settings.CHROMA_DB_PORT,
        settings=chromadb.config.Settings(
            chroma_client_auth_provider=None,
        ),
    )

def get_or_create_collection(client: chromadb.HttpClient, collection_name: str):
    """
    Sử dụng try-except thông minh để get/create collection.
    Tránh KeyError: '_type' và xử lý gracefully khi collection đã tồn tại.
    """
    try:
        # Thử lấy collection trước
        return client.get_collection(collection_name)
    except Exception as e:
        error_msg = str(e).lower()
        # Nếu lỗi là do không tồn tại, hoặc do KeyError: '_type' (thì ta coi như chưa lấy được)
        # Ta thử tạo mới.
        try:
            return client.create_collection(collection_name)
        except Exception as e2:
            # Nếu tạo mới báo lỗi "already exists", thì quay lại get một lần nữa
            if "already exists" in str(e2).lower():
                return client.get_collection(collection_name)
            raise e2


# ──────────────────────────────────────────────────────
# 4. EMBED & UPSERT — Tái sử dụng ở mọi agent
# ──────────────────────────────────────────────────────
def embed_and_upsert(
    collection_name: str,
    documents: list[str],
    metadatas: list[dict],
    ids: list[str] = None,
) -> int:
    """
    Embed danh sách documents và upsert vào ChromaDB collection.
    
    ChromaDB sẽ tự tạo embeddings (dùng default embedding function của collection).
    Để dùng OpenAI embedding: cần cài chromadb[openai] và truyền embedding_function.
    
    Returns: Số document đã upsert
    """
    if not documents:
        return 0
    
    if not ids:
        ids = [
            hashlib.sha256(f"{metadatas[i].get('source','')}_chunk_{i}_{doc[:40]}".encode()).hexdigest()[:32]
            for i, doc in enumerate(documents)
        ]
    
    client = get_chroma_client()
    col = get_or_create_collection(client, collection_name)
    
    # Batch upsert (ChromaDB giới hạn 41666 items/call)
    BATCH_SIZE = 500
    total = 0
    for i in range(0, len(documents), BATCH_SIZE):
        batch_docs = documents[i:i + BATCH_SIZE]
        batch_meta = metadatas[i:i + BATCH_SIZE]
        batch_ids = ids[i:i + BATCH_SIZE]
        
        col.upsert(
            ids=batch_ids,
            documents=batch_docs,
            metadatas=batch_meta,
        )
        total += len(batch_docs)
    
    logger.info(f"[embed_and_upsert] {collection_name}: upserted {total} chunks")
    return total


# ──────────────────────────────────────────────────────
# 5. SEMANTIC SEARCH — Tái sử dụng ở mọi agent
# ──────────────────────────────────────────────────────
def semantic_search(
    collection_name: str,
    query: str,
    n_results: int = 3,
    where: dict = None,     # ChromaDB metadata filter, e.g. {"major_code": "FIN02"}
    max_chars: int = 4000,  # Tổng context tối đa trả về (để kiểm soát token LLM)
) -> list[dict]:
    """
    Semantic search trong một ChromaDB collection.
    Trả về list[dict] với keys: document, metadata, distance.
    
    Tổng độ dài tất cả documents được giới hạn bằng `max_chars`.
    
    Args:
        collection_name: Tên collection ChromaDB
        query: Câu hỏi tìm kiếm
        n_results: Số kết quả tối đa
        where: Filter metadata (ChromaDB where clause)
        max_chars: Tổng ký tự tối đa của context trả về
    """
    try:
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        count = col.count()
        if count == 0:
            logger.warning(f"[semantic_search] {collection_name} empty")
            return []
        
        params = {
            "query_texts": [query],
            "n_results": min(n_results, count),
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            params["where"] = where
        
        results = col.query(**params)
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]
        
        output = []
        char_count = 0
        for doc, meta, dist in zip(docs, metas, dists):
            if char_count + len(doc) > max_chars:
                break
            output.append({"document": doc, "metadata": meta, "distance": dist})
            char_count += len(doc)
        
        logger.info(f"[semantic_search] {collection_name} query='{query[:40]}' → {len(output)} results ({char_count} chars)")
        return output
    
    except Exception as e:
        logger.error(f"[semantic_search] Error in {collection_name}: {e}")
        return []


# ──────────────────────────────────────────────────────
# 6. FULL PIPELINE — Clean + Chunk + Embed  (1 call)
# ──────────────────────────────────────────────────────
def ingest_text_to_collection(
    collection_name: str,
    text: str,
    source: str,
    extra_metadata: dict = None,
    chunk_size: int = 700,
    chunk_overlap: int = 80,
) -> int:
    """
    Full pipeline: Clean → Chunk → Embed → Upsert.
    Trả về số chunks đã index.
    
    Dùng thống nhất ở tất cả agents: regulation, major_advisor, research, job.
    """
    # Dùng unified cleaner (Regex-based) thay vì local simplified clean_text
    from server.services.data_cleaner import clean_text_to_markdown_regex
    cleaned = clean_text_to_markdown_regex(text, doc_type=extra_metadata.get("doc_type", "general") if extra_metadata else "general")
    
    if len(cleaned) < 50:
        logger.warning(f"[ingest_text] Source '{source}' quá ngắn sau clean ({len(cleaned)} chars), bỏ qua")
        return 0
    
    chunks = chunk_text(cleaned, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    if not chunks:
        return 0
    
    base_metadata = {"source": source}
    if extra_metadata:
        base_metadata.update({
            k: str(v) if v is not None else ""
            for k, v in extra_metadata.items()
        })
    
    metadatas = [{**base_metadata, "chunk_index": str(i)} for i in range(len(chunks))]
    ids = [
        hashlib.sha256(f"{source}_c{i}_{chunks[i][:30]}".encode()).hexdigest()[:32]
        for i in range(len(chunks))
    ]
    
    return embed_and_upsert(collection_name, chunks, metadatas, ids=ids)



# ──────────────────────────────────────────────────────
# 7. ADVANCED RAG — Hybrid BM25 + Semantic + RRF Fusion
# ──────────────────────────────────────────────────────
def advanced_rag_search(
    collection_name: str,
    query: str,
    n_results: int = 5,
    candidate_pool: int = 20,   # Fetch nhiều hơn để BM25 có dữ liệu re-rank
    where: dict = None,
    max_chars: int = 4000,
    rrf_k: int = 60,            # RRF hằng số (chuẩn = 60)
) -> list[dict]:
    """
    Advanced RAG: Hybrid BM25 + Semantic Search với Reciprocal Rank Fusion.

    Pipeline:
      1. Semantic search ChromaDB → top-{candidate_pool} candidates
      2. BM25 score trên {candidate_pool} docs đó (in-memory, ~2ms)
      3. RRF fusion: kết hợp semantic rank + BM25 rank → score cuối
      4. Trả về top-{n_results} docs (trim bằng max_chars)

    Overhead so với semantic_search() thuần:
      - Chỉ +2~3ms (BM25 chạy in-memory trên pool nhỏ đã fetch)
      - KHÔNG quét toàn bộ ChromaDB corpus

    Args:
        collection_name: Tên ChromaDB collection
        query: Câu hỏi / từ khoá tìm kiếm
        n_results: Số kết quả cuối cùng trả về (sau RRF)
        candidate_pool: Số candidates lấy từ semantic search để BM25 re-rank
        where: Metadata filter (ChromaDB where clause)
        max_chars: Giới hạn tổng ký tự context trả về (để kiểm soát token LLM)
        rrf_k: Hằng số RRF (60 là tiêu chuẩn)

    Returns:
        list[dict] với keys: document, metadata, distance, rrf_score
    """
    # ── Step 1: Semantic search → candidate pool ───────────────────
    try:
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        count = col.count()
        if count == 0:
            logger.warning(f"[adv_rag] {collection_name} empty")
            return []

        actual_pool = min(candidate_pool, count)
        params = {
            "query_texts": [query],
            "n_results": actual_pool,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            params["where"] = where

        results = col.query(**params)
        docs  = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        if not docs:
            return []

    except Exception as e:
        logger.error(f"[adv_rag] ChromaDB error: {e}")
        return []

    # ── Step 2: BM25 score (in-memory, pre-tokenize) ───────────────
    try:
        from rank_bm25 import BM25Okapi

        tokenized_corpus = [doc.lower().split() for doc in docs]
        bm25 = BM25Okapi(tokenized_corpus)
        bm25_scores = bm25.get_scores(query.lower().split())

    except ImportError:
        # Graceful fallback: nếu rank_bm25 chưa cài, dùng semantic thường
        logger.warning("[adv_rag] rank_bm25 not installed, falling back to semantic only")
        output = []
        char_count = 0
        for doc, meta, dist in zip(docs[:n_results], metas[:n_results], dists[:n_results]):
            if char_count + len(doc) > max_chars:
                break
            output.append({"document": doc, "metadata": meta, "distance": dist, "rrf_score": 0.0})
            char_count += len(doc)
        return output

    # ── Step 3: Reciprocal Rank Fusion ────────────────────────────
    # Semantic rank (ChromaDB trả về theo distance tăng dần → thứ tự = rank)
    semantic_ranks = {i: rank + 1 for rank, i in enumerate(range(len(docs)))}

    # BM25 rank (sort score giảm dần)
    bm25_order = sorted(range(len(docs)), key=lambda i: bm25_scores[i], reverse=True)
    bm25_ranks = {idx: rank + 1 for rank, idx in enumerate(bm25_order)}

    # RRF score: 1/(k + rank_semantic) + 1/(k + rank_bm25)
    rrf_scores = {}
    for i in range(len(docs)):
        rrf_scores[i] = (
            1.0 / (rrf_k + semantic_ranks[i]) +
            1.0 / (rrf_k + bm25_ranks[i])
        )

    # Sắp xếp theo RRF score giảm dần
    ranked_indices = sorted(rrf_scores.keys(), key=lambda i: rrf_scores[i], reverse=True)

    # ── Step 4: Trim đến n_results + max_chars ─────────────────────
    output = []
    char_count = 0
    for i in ranked_indices:
        if len(output) >= n_results:
            break
        doc = docs[i]
        if char_count + len(doc) > max_chars:
            break
        output.append({
            "document": doc,
            "metadata": metas[i],
            "distance": dists[i],
            "rrf_score": round(rrf_scores[i], 6),
        })
        char_count += len(doc)

    logger.info(
        f"[adv_rag] {collection_name} | query='{query[:40]}' | "
        f"pool={actual_pool} → final={len(output)} ({char_count} chars) | "
        f"top_rrf={round(output[0]['rrf_score'], 5) if output else 0}"
    )
    return output


def format_rag_context(results: list[dict], max_chars: int = 3500) -> str:
    """
    Format kết quả advanced_rag_search thành context string gọn cho LLM.
    Mỗi chunk được đánh số để LLM dễ cite nguồn.
    """
    if not results:
        return "Không tìm thấy thông tin liên quan."

    parts = []
    total_chars = 0
    for i, r in enumerate(results):
        source = r.get("metadata", {}).get("source", "")
        doc = r.get("document", "")
        chunk = f"[{i+1}] {doc}"
        if source:
            chunk += f"\n_(Nguồn: {source})_"
        if total_chars + len(chunk) > max_chars:
            break
        parts.append(chunk)
        total_chars += len(chunk)

    return "\n\n".join(parts)


# ──────────────────────────────────────────────────────
# COLLECTION CONSTANTS (sử dụng chung)
# ──────────────────────────────────────────────────────
COLLECTION_KNOWLEDGE = "hvnh_knowledge_base"   # Quy chế, văn bản hành chính
COLLECTION_MAJORS = "hvnh_majors"               # Thông tin ngành học
COLLECTION_JOBS = "job_jd_cache"                # JD tuyển dụng đã scrape
COLLECTION_CV_CACHE = "user_cv_cache"           # CV người dùng đã upload
COLLECTION_IT_KNOWLEDGE = "it_knowledge_base"   # Tài liệu học tập CNTT
COLLECTION_ACADEMIC_SOURCES = "academic_sources" # Database nguồn đối soát đạo văn
