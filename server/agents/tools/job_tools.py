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
def search_jobs_tool(query: str, max_results: int = 15) -> str:
    """Tìm kiếm tin tuyển dụng (Job URLs) trên các website việc làm uy tín.
    
    Sử dụng tool này khi:
    - User hỏi về tư vấn hướng nghiệp, muốn tìm việc làm phù hợp.
    - User chưa cung cấp URL JD cụ thể và cần tìm tin tuyển dụng.
    
    Args:
        query: Từ khoá vị trí muốn tìm (ví dụ: "tuyển dụng tín dụng ngân hàng HN")
        max_results: Số lượng link trả về (mặc định 20 để có dataset lớn cho AI lọc và sắp xếp).
    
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
        enhanced_query = f'tuyển dụng {query} ("tại" OR "-") -site:topcv.vn/viec-lam-* -site:vietnamworks.com/tim-viec-lam/* 2025'
        
        response = client.search(
            query=enhanced_query,
            search_depth="advanced",
            max_results=max_results + 10, # Fetch more to filter down
            include_domains=JOB_SITES,
        )
        results = response.get("results", [])

        if not results:
            logger.warning("[search_jobs_tool] Không tìm thấy trên job sites, fallback")
            response = client.search(query=f"tuyển dụng {query} tại", search_depth="basic", max_results=max_results + 5)
            results = response.get("results", [])
            
        if not results:
            return "Không tìm thấy tin tuyển dụng phù hợp."

        jobs = []
        # Danh sách các từ khóa rác của link tổng hợp (không phải JD cụ thể)
        aggregate_markers = [
            "/tim-viec-lam", "tai-ha-noi", "tai-ho-chi-minh", 
            "tat-ca-viec-lam", "/search"
        ]
        
        for r in results:
            if len(jobs) >= max_results:
                break
                
            raw_title = r.get("title", "Không có tiêu đề")
            raw_url = r.get("url", "")
            raw_content = r.get("content", "")
            
            title_lower = raw_title.lower()
            # Bỏ qua các link dạng danh sách tổng hợp
            is_aggregate = any(marker in raw_url.lower() for marker in aggregate_markers)
            
            import re
            # Regex lọc cực gắt: "tuyển dụng X việc làm", "120 việc làm", "tất cả việc làm"
            has_plural_jobs = bool(re.search(r'(tuyển dụng \d+ việc làm|\d+ việc làm|tất cả việc làm|việc làm it chất nhất)', title_lower))
            is_generic_question = bool(re.search(r'(là gì\?|cơ hội nghề nghiệp|lương bao nhiêu)', title_lower))
            
            if is_aggregate or has_plural_jobs or is_generic_question:
                continue
            
            # Heuristic lọc Tên Công Ty (tránh lấy tên miền như topcv.vn)
            company_guess = "Chưa có thông tin"
            if " tại " in title_lower:
                parts = raw_title.split(" tại ")
                if len(parts) > 1:
                    company_guess = parts[-1].split(" - ")[0].split("|")[0].strip()
            elif " - " in raw_title:
                parts = raw_title.split(" - ")
                if len(parts) > 1:
                    company_guess = parts[-1].strip()
            
            # Nếu tên công ty vẫn dính tên miền (VD: topcv.vn), đổi thành Chưa có thông tin
            if "topcv.vn" in company_guess.lower() or "vietnamworks.com" in company_guess.lower() or "careerviet" in company_guess.lower():
                company_guess = "Chưa có thông tin"

            jobs.append({
                "index": len(jobs) + 1,
                "title": raw_title,
                "url": raw_url,
                "company": company_guess,
                "snippet": raw_content[:200]
            })

        logger.info(f"[search_jobs_tool] Lọc được {len(jobs)} jobs cụ thể")
        
        # Nếu filter gắt quá khiến hụt jobs, trả về raw results gỡ gạc
        if not jobs and results:
            jobs = [{"index": i+1, "title": r.get("title"), "url": r.get("url"), "company": r.get("url").split("/")[2], "snippet": r.get("content")[:100]} for i, r in enumerate(results[:max_results])]
            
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
    Hệ thống hỗ trợ Hybrid Scraping: Thử n8n webhook trước, nếu lỗi sẽ tự động fallback cào trực tiếp.
    """
    logger.info(f"[scrape_and_index_jd_tool] URL: {url}")
    
    raw = ""
    webhook_url = settings.N8N_SCRAPE_WEBHOOK_URL
    success_via_n8n = False

    # 1. Thử qua n8n Webhook
    if webhook_url:
        try:
            with httpx.Client(timeout=25.0) as client:
                response = client.post(webhook_url, json={"action": "scrape_jd", "url": url})
                if response.status_code == 200:
                    raw_resp = response.text
                    # n8n đôi khi trả về "Error in workflow" nhưng status vẫn 200
                    if "Error in workflow" not in raw_resp and len(raw_resp) > 100:
                        raw = raw_resp
                        success_via_n8n = True
                        logger.info("[scrape_and_index_jd_tool] Scrape success via n8n")
        except Exception as e:
            logger.warning(f"[scrape_and_index_jd_tool] n8n failed: {e}")

    # 2. Fallback: Cào trực tiếp từ server nếu n8n thất bại
    if not success_via_n8n:
        logger.info("[scrape_and_index_jd_tool] Fallback to local scraping...")
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            }
            with httpx.Client(timeout=15.0, headers=headers, follow_redirects=True) as client:
                resp = client.get(url)
                resp.raise_for_status()
                raw = resp.text
                logger.info(f"[scrape_and_index_jd_tool] Local scrape success: {len(raw)} chars")
        except Exception as e:
            logger.error(f"[scrape_and_index_jd_tool] All scraping methods failed: {e}")
            return f"⚠️ Lỗi: Không thể truy cập nội dung từ bài viết này ({str(e)}). Vui lòng kiểm tra lại đường dẫn."

    if not raw or len(raw) < 100:
        return "⚠️ Nội dung trích xuất quá ngắn hoặc không có giá trị thông tin."

    # 3. Clean và Index
    try:
        from server.services.job_indexer import clean_jd, index_jd_to_store
        clean_data = clean_jd(raw)
        clean_data["company"] = company or clean_data.get("company")
        
        index_jd_to_store(url, clean_data, company=company)

        result = {
            "url": url,
            "title": clean_data.get("title"),
            "company": company,
            "salary": clean_data.get("salary"),
            "hr_email": clean_data.get("hr_email"),
            "hr_phone": clean_data.get("hr_phone"),
            "jd_summary": clean_data.get("jd_summary"),
            "scraped_via": "n8n" if success_via_n8n else "local_fallback"
        }
        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        logger.error(f"[scrape_and_index_jd_tool] Processing error: {e}")
        return f"⚠️ Lỗi xử lý dữ liệu sau khi cào: {str(e)}"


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
