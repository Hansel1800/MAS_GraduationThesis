"""
Major Advisor API Router
"""
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional

from server.agents.bav_major_advisor_agent import stream_major_advisor
from server.core.logging_config import setup_logger

logger = setup_logger("api.bav_major_advisor")

router = APIRouter(prefix="/agents/major", tags=["Agent: Major Advisor 🎓"])


class MajorAdvisorRequest(BaseModel):
    query: str
    major_code: Optional[str] = None
    chat_history: Optional[list[dict]] = None


@router.post("/chat/stream", summary="Tư vấn ngành học HVNH — SSE Streaming")
async def major_advisor_stream(request: MajorAdvisorRequest):
    """
    Stream câu trả lời từ Major Advisor Agent.
    Agent có context về tất cả 17 ngành hệ chuẩn HVNH.
    """
    logger.info(f"[API] POST /agents/major/chat/stream - query: {request.query[:60]}")

    async def event_generator():
        try:
            async for event in stream_major_advisor(
                query=request.query,
                major_code=request.major_code,
                chat_history=request.chat_history,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error(f"[API] major advisor stream error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )


@router.get("/majors", summary="Danh sách tất cả ngành học HVNH")
def list_majors(search: Optional[str] = None):
    """Trả về danh sách 17 ngành hệ chuẩn HVNH kèm thông tin điểm chuẩn."""
    from server.data.hvnh_majors import HVNH_MAJORS, search_major_by_name
    
    if search:
        results = search_major_by_name(search)
        return {"total": len(results), "majors": results}
    
    return {
        "total": len(HVNH_MAJORS),
        "majors": [
            {
                "code": code,
                "name": info["name"],
                "quota": info["quota"],
                "admission_score_2024": info.get("admission_score_2024"),
                "subject_groups": info["subject_groups"],
            }
            for code, info in HVNH_MAJORS.items()
        ]
    }


@router.post("/majors/seed", summary="[Admin] Seed ngành học vào ChromaDB")
def seed_majors_endpoint():
    """Trigger seed dữ liệu 17 ngành vào ChromaDB collection hvnh_majors."""
    from server.scripts.seed_hvnh_majors import seed_majors
    try:
        seed_majors()
        from server.services.embedding_engine import get_chroma_client, COLLECTION_MAJORS
        client = get_chroma_client()
        count = client.get_collection(COLLECTION_MAJORS).count()
        return {"status": "ok", "message": f"Đã seed xong. Tổng: {count} chunks trong ChromaDB"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@router.get("/chromadb/stats", summary="[Debug] Tổng số documents trong ChromaDB")
def chromadb_stats():
    """
    Xem số lượng records thực tế trong tất cả ChromaDB collections.
    Dùng để verify sau khi seed hoặc ingest.
    """
    from server.services.embedding_engine import (
        get_chroma_client, COLLECTION_MAJORS, COLLECTION_KNOWLEDGE, COLLECTION_JOBS
    )
    client = get_chroma_client()
    result = {}
    for name in [COLLECTION_MAJORS, COLLECTION_KNOWLEDGE, COLLECTION_JOBS]:
        try:
            col = client.get_collection(name)
            result[name] = {"count": col.count()}
        except Exception:
            result[name] = {"count": 0, "status": "collection not found"}
    return {"collections": result}


@router.get("/chromadb/peek", summary="[Debug] Xem nội dung thực tế trong ChromaDB hvnh_majors")
def chromadb_peek(
    collection: str = "hvnh_majors",
    doc_type: Optional[str] = None,  # filter: tuyen_sinh | nghe_nghiep | ky_nang | so_sanh
    limit: int = 10,
    offset: int = 0,
):
    """
    Xem documents thực sự được lưu trong ChromaDB.
    - `collection`: tên collection (mặc định: hvnh_majors)
    - `doc_type`: filter theo loại (tuyen_sinh, nghe_nghiep, ky_nang, so_sanh, majors_overview)
    - `limit`: số records xem (tối đa 50)
    - `offset`: bắt đầu từ record thứ bao nhiêu
    """
    from server.services.embedding_engine import get_chroma_client
    client = get_chroma_client()
    try:
        col = client.get_collection(collection)
        total = col.count()
        if total == 0:
            return {"total": 0, "documents": [], "message": "Collection trống — cần chạy seed trước."}

        # Lấy tất cả với get() — ChromaDB không hỗ trợ offset natively
        all_data = col.get(
            include=["documents", "metadatas"],
            where={"doc_type": doc_type} if doc_type else None,
            limit=min(limit, 50),
            offset=offset,
        )
        docs = all_data.get("documents", [])
        metas = all_data.get("metadatas", [])
        ids = all_data.get("ids", [])

        return {
            "collection": collection,
            "total_in_collection": total,
            "returned": len(docs),
            "offset": offset,
            "filter_doc_type": doc_type,
            "documents": [
                {
                    "id": ids[i],
                    "doc_type": metas[i].get("doc_type"),
                    "major_code": metas[i].get("major_code"),
                    "major_name": metas[i].get("major_name"),
                    "source": metas[i].get("source"),
                    "preview": docs[i][:300] + "..." if len(docs[i]) > 300 else docs[i],
                }
                for i in range(len(docs))
            ],
        }
    except Exception as e:
        return {"error": str(e), "collection": collection}
