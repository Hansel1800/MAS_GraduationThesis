import json
from fastapi import APIRouter, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_scholarship_agent import stream_scholarship_agent
from server.core.logging_config import setup_logger

logger = setup_logger("api.scholarship")

router = APIRouter(prefix="/agents/scholarship", tags=["Agent: Scholarship Assistant 🎓"])

@router.post("/chat/stream")
async def scholarship_chat_stream(
    query: str = Form(..., description="Câu hỏi về học bổng nội bộ / du học"),
    chat_history: Optional[str] = Form(None),
):
    """
    SSE Streaming cho Scholarship Agent.
    """
    logger.info(f"[API] POST /agents/scholarship/chat/stream - Query: {query[:50]}")

    async def event_generator():
        try:
            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_scholarship_agent(query=query, chat_history=parsed_history):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] Scholarship agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
