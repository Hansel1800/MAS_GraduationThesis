"""
Admin Data Management Router — ChromaDB ingest triggers & stats
Endpoints: /admin/data/...
"""
from fastapi import APIRouter

router = APIRouter(tags=["Admin — Data"])


@router.post("/data/ingest-events", summary="[Admin] Nạp dữ liệu sự kiện mẫu vào ChromaDB")
def trigger_ingest_events():
    """
    Admin trigger nạp toàn bộ sự kiện mẫu vào ChromaDB collection 'hvnh_events'.
    Dùng để khởi tạo dữ liệu ban đầu hoặc reset dữ liệu demo.
    """
    from server.services.event_ingest import ingest_all_sample_events
    result = ingest_all_sample_events()
    return {
        "message": "Đã nạp dữ liệu sự kiện vào ChromaDB",
        "success": result["success"],
        "failed": result["failed"],
    }


@router.post("/data/ingest-scholarships", summary="[Admin] Nạp dữ liệu học bổng mẫu vào ChromaDB")
def trigger_ingest_scholarships():
    """
    Admin trigger nạp toàn bộ học bổng mẫu vào ChromaDB collection 'hvnh_scholarships'.
    """
    from server.services.scholarship_ingest import ingest_all_sample_scholarships
    result = ingest_all_sample_scholarships()
    return {
        "message": "Đã nạp dữ liệu học bổng vào ChromaDB",
        "success": result["success"],
        "failed": result["failed"],
    }


@router.get("/data/chromadb-stats", summary="[Admin] Xem thống kê ChromaDB collections")
def get_chromadb_stats():
    """
    Trả về số lượng documents trong mỗi ChromaDB collection.
    """
    from server.services.embedding_engine import get_chroma_client

    collections_to_check = [
        ("hvnh_knowledge_base", "Quy chế & Văn bản"),
        ("hvnh_events", "Sự kiện & Hội thảo"),
        ("hvnh_scholarships", "Học bổng"),
        ("job_jd_cache", "Tuyển dụng / JD"),
        ("it_knowledge_base", "Tài liệu học tập CNTT"),
        ("academic_sources", "Nguồn đối soát đạo văn"),
    ]

    stats = []
    try:
        client = get_chroma_client()
        for cname, label in collections_to_check:
            try:
                col = client.get_collection(cname)
                count = col.count()
                stats.append({"collection": cname, "label": label, "documents": count, "status": "ok"})
            except Exception:
                stats.append({"collection": cname, "label": label, "documents": 0, "status": "empty"})
    except Exception as e:
        return {"error": f"ChromaDB connection failed: {e}", "stats": []}

    return {"stats": stats, "total_documents": sum(s["documents"] for s in stats)}
