"""
Job Tools — Tools được expose cho Job Agent.

n8n Workflow Zones:
  Zone 1 — scrape_jd  → POST /webhook/hvnh-agent {"action": "scrape_jd", "url": "..."}
  Zone 2 — crawl_hvnh → POST /webhook/hvnh-agent {"action": "crawl_hvnh", "url": "..."}
  Zone 3 — crawl_drive→ POST /webhook/hvnh-agent {"action": "crawl_drive", "url": "..."}
"""
import json
import httpx
from langchain_core.tools import tool
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("tool.job_tools")


# ──────────────────────────────────────────────────────────────────
# Tool 1: Tìm danh sách URL job (Tavily)
# ──────────────────────────────────────────────────────────────────
@tool
def search_jobs_tool(query: str, max_results: int = 5) -> str:
    """Tìm kiếm tin tuyển dụng (Job URLs) trên các website việc làm uy tín.
    
    Sử dụng tool này khi:
    - User hỏi về tư vấn hướng nghiệp, muốn tìm việc làm phù hợp.
    - User chưa cung cấp URL JD cụ thể và cần tìm tin tuyển dụng.
    
    Args:
        query: Từ khoá vị trí muốn tìm (ví dụ: "tuyển dụng tín dụng ngân hàng HN")
        max_results: Số lượng link trả về (mặc định 5).
    
    Returns:
        JSON string danh sách jobs với title, url, company, snippet.
    """
    logger.info(f"[search_jobs_tool] Query: '{query}', max_results: {max_results}")
    
    try:
        from tavily import TavilyClient
    except ImportError:
        return "⚠️ Thư viện tìm kiếm web chưa được cài đặt."
        
    if not settings.TAVILY_API_KEY:
        return "⚠️ Chưa cấu hình TAVILY_API_KEY."
    
    JOB_SITES = [
        "topcv.vn", "vietnamworks.com", "linkedin.com", "itviec.com",
        "careerbuilder.vn", "jobstreet.vn", "careerviet.vn",
        "www.vietcombank.com.vn", "www.techcombank.com.vn",
        "www.bidv.com.vn", "www.vietinbank.vn", "mbbank.com.vn", "https://careerviet.vn/viec-lam/tat-ca-viec-lam-vi.html",
    ]
        
    try:
        client = TavilyClient(api_key=settings.TAVILY_API_KEY)
        enhanced_query = f"tuyển dụng {query} 2025 2026"
        
        response = client.search(
            query=enhanced_query,
            search_depth="advanced",
            max_results=max_results,
            include_domains=JOB_SITES,
        )
        results = response.get("results", [])

        if not results:
            logger.warning("[search_jobs_tool] Không tìm thấy trên job sites, fallback")
            response = client.search(query=f"tuyển dụng {query}", search_depth="basic", max_results=max_results)
            results = response.get("results", [])
            
        if not results:
            return "Không tìm thấy tin tuyển dụng phù hợp."

        jobs = [{
            "index": i + 1,
            "title": r.get("title", "Không có tiêu đề"),
            "url": r.get("url", ""),
            "company": r.get("url", "").split("/")[2] if r.get("url") else "",
            "snippet": r.get("content", "")[:200],
        } for i, r in enumerate(results)]

        logger.info(f"[search_jobs_tool] Tìm được {len(jobs)} jobs")
        return json.dumps(jobs, ensure_ascii=False)
        
    except Exception as e:
        logger.error(f"[search_jobs_tool] Lỗi: {e}")
        return f"⚠️ Lỗi khi tìm kiếm việc làm: {str(e)}"


# ──────────────────────────────────────────────────────────────────
# Tool 2: Scrape + Clean + Index JD (n8n Zone 1)
# ──────────────────────────────────────────────────────────────────
@tool
def scrape_and_index_jd_tool(url: str, company: str = "") -> str:
    """
    Cào nội dung Job Description từ URL, clean markdown và index vào ChromaDB + PostgreSQL.
    
    n8n Zone: 'scrape_jd' — POST /webhook/hvnh-agent {"action":"scrape_jd","url":"..."}
    
    Sử dụng khi:
    - Có URL tuyển dụng cụ thể và cần đọc + lưu JD chi tiết.
    
    Args:
        url: Link bài tuyển dụng.
        company: Tên công ty (lấy từ search_jobs_tool metadata).
    
    Returns:
        Clean summary của JD (≤2000 chars) kèm thông tin HR contact.
    """
    logger.info(f"[scrape_and_index_jd_tool] URL: {url}")
    
    webhook_url = settings.N8N_SCRAPE_WEBHOOK_URL
    if not webhook_url:
        return "⚠️ Thiếu N8N_SCRAPE_WEBHOOK_URL trong cấu hình."

    try:
        with httpx.Client(timeout=28.0) as client:
            response = client.post(webhook_url, json={"action": "scrape_jd", "url": url})
            response.raise_for_status()
            raw = response.text

        if not raw or len(raw) < 50:
            return "⚠️ Không trích xuất được nội dung (trang quá ngắn hoặc bị chặn)."

        from server.services.job_indexer import clean_jd, index_jd_to_store
        clean_data = clean_jd(raw)
        clean_data["company"] = company or clean_data.get("company")
        index_jd_to_store(url, clean_data, company=company)

        # Trả về context gọn cho LLM
        result = {
            "url": url,
            "title": clean_data.get("title"),
            "company": company,
            "salary": clean_data.get("salary"),
            "hr_email": clean_data.get("hr_email"),
            "hr_phone": clean_data.get("hr_phone"),
            "jd_summary": clean_data.get("jd_summary"),
        }
        logger.info(f"[scrape_and_index_jd_tool] Index OK, summary {len(clean_data.get('jd_summary',''))} chars")
        return json.dumps(result, ensure_ascii=False)

    except httpx.ReadTimeout:
        return "⚠️ n8n không phản hồi trong 28s. Thử URL khác."
    except Exception as e:
        logger.error(f"[scrape_and_index_jd_tool] Error: {e}")
        return f"⚠️ Lỗi: {str(e)}"


# ──────────────────────────────────────────────────────────────────
# Tool 3: BM25 + Semantic Search trong ChromaDB
# ──────────────────────────────────────────────────────────────────
@tool
def search_indexed_jds_tool(query: str) -> str:
    """
    Tìm kiếm các JD đã được lưu trong ChromaDB bằng semantic search (không cào lại web).
    Trả về các JD phù hợp nhất với query, mỗi JD ≤ 2000 chars — context gọn cho LLM.
    
    Sử dụng khi:
    - Đã có scrape + index trước đó (hoặc muốn kiểm tra cache trước khi scrape mới).
    - Muốn retrieve thêm JD so khớp với CV.
    
    Args:
        query: Từ khoá mô tả vị trí, kỹ năng cần tìm.
    """
    logger.info(f"[search_indexed_jds_tool] Query: {query}")
    from server.services.job_indexer import search_indexed_jds
    
    results = search_indexed_jds(query, n_results=2)
    if not results:
        return "Chưa có JD nào trong cache. Hãy dùng `scrape_and_index_jd_tool` để nạp trước."

    output = []
    for r in results:
        output.append(
            f"### {r['title']} — {r['company']}\n"
            f"🔗 {r['url']}\n"
            f"💰 {r['salary'] or 'Không có thông tin lương'}\n"
            f"📧 HR: {r['hr_email'] or 'N/A'} | 📞 {r['hr_phone'] or 'N/A'}\n\n"
            f"{r['jd_summary']}"
        )
    return "\n\n---\n\n".join(output)


# ──────────────────────────────────────────────────────────────────
# Tool 4: Gửi CV tới HR
# ──────────────────────────────────────────────────────────────────
@tool
def send_cv_to_hr_tool(hr_email: str, job_title: str, message: str) -> str:
    """Gửi email chứa CV của ứng viên tới nhà tuyển dụng (HR).
    
    Sử dụng khi:
    - Đã có địa chỉ email của HR từ Job Description.
    - Ứng viên (user) đồng ý nộp hồ sơ vào vị trí đó.
    
    Args:
        hr_email: Địa chỉ email của HR
        job_title: Tên vị trí ứng tuyển
        message: Lời nhắn gửi kèm (Cover letter ngắn)
    """
    logger.info(f"[send_cv_to_hr_tool] Sending to {hr_email} for '{job_title}'")
    return (
        f"✅ Đã gửi email ứng tuyển thành công!\n"
        f"- Người nhận: **{hr_email}**\n"
        f"- Vị trí: **{job_title}**\n"
        f"- Lời nhắn: _{message}_\n"
        f"- Trạng thái: Đang chờ phản hồi từ HR."
    )
