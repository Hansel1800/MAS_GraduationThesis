import json
from fastapi import APIRouter, HTTPException, Form
from fastapi.responses import StreamingResponse
from typing import Optional
from server.agents.bav_it_study_agent import stream_it_study_agent
from server.core.logging_config import setup_logger

logger = setup_logger("api.it_study")

router = APIRouter(prefix="/agents/it-study", tags=["Agent: IT Study Assistant 🎓"])

@router.post("/chat/stream")
async def it_study_chat_stream(
    query: str = Form(..., description="Câu hỏi về kiến thức CNTT / bài tập"),
    chat_history: Optional[str] = Form(None),
):
    """
    SSE Streaming cho IT Study Agent.
    """
    logger.info(f"[API] POST /agents/it-study/chat/stream - Query: {query[:50]}")

    async def event_generator():
        try:
            parsed_history = []
            if chat_history:
                try:
                    parsed_history = json.loads(chat_history)
                except Exception:
                    pass

            async for event in stream_it_study_agent(query=query, chat_history=parsed_history):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"[API] IT Study agent error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"},
    )
