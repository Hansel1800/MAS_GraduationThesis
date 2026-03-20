import json
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_plagiarism_agent import run_plagiarism_check_agent
from server.services.file_parser import extract_text_from_bytes
from server.core.logging_config import setup_logger

logger = setup_logger("api.plagiarism")

router = APIRouter(prefix="/agents/plagiarism", tags=["Agent: Plagiarism Checker ⚖️"])

@router.post("/chat/stream")
async def check_plagiarism_endpoint(
    query: Optional[str] = Form(None), # Use 'query' for compatibility with frontend generic sender
    file: Optional[UploadFile] = File(None)
):
    """
    Endpoint kiểm tra đạo văn (SSE Streaming).
    Hỗ trợ cả nhập text trực tiếp và upload file (PDF/Docx/Ảnh).
    """
    logger.info("[API] POST /agents/plagiarism/check (Stream)")
    
    async def event_generator():
        try:
            extracted_text = ""
            if file:
                yield f"data: {json.dumps({'type': 'token', 'content': ' đang đọc file... '}, ensure_ascii=False)}\n\n"
                file_bytes = await file.read()
                result = extract_text_from_bytes(file_bytes, file.filename)
                extracted_text = result.get("text", "")
            
            final_text = (extracted_text + "\n" + (query or "")).strip()
            
            if not final_text:
                yield f"data: {json.dumps({'type': 'error', 'message': 'Vui lòng cung cấp nội dung text hoặc file để kiểm tra.'}, ensure_ascii=False)}\n\n"
                return

            yield f"data: {json.dumps({'type': 'token', 'content': ' đang phân tích đạo văn... '}, ensure_ascii=False)}\n\n"
            
            # Chạy Agent (Agent này đang trả về 1 chuỗi Markdown báo cáo)
            report = await run_plagiarism_check_agent(final_text)
            
            # Gửi từng phần nhỏ báo cáo hoặc gởi cả cục (Frontend sẽ tự render)
            yield f"data: {json.dumps({'type': 'token', 'content': report}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done'}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"Plagiarism agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
