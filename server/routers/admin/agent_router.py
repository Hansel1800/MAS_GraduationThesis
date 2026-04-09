"""
Admin Agent Monitor Router
Endpoints: /admin/agents/stats, /admin/agents/logs
"""
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from server.core.database import get_db
from server.models.agents import Agent
from server.models.conversations import Conversation, Message
from server.models.analytics import UsageEvent

router = APIRouter(tags=["Admin — Agents"])


@router.get("/agents/stats")
def get_agent_stats(db: Session = Depends(get_db)):
    """Thống kê per-agent: calls, latency, tokens, cost."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    agents = db.query(Agent).all()
    result = []

    for ag in agents:
        conv_ids = (
            db.query(Conversation.id)
            .filter(Conversation.agent_id == ag.id)
            .subquery()
        )

        all_events = (
            db.query(UsageEvent)
            .filter(UsageEvent.conversation_id.in_(conv_ids))
            .all()
        )

        total_calls = len(all_events)
        avg_latency = int(sum(e.latency_ms or 0 for e in all_events) / total_calls) if total_calls else 0

        today_events = (
            db.query(UsageEvent)
            .filter(
                UsageEvent.conversation_id.in_(conv_ids),
                UsageEvent.created_at >= today_start,
            )
            .all()
        )

        tokens_today = sum(e.tokens_used or 0 for e in today_events)
        cost_today = float(sum(e.cost_usd or 0 for e in today_events))

        messages_today = (
            db.query(Message)
            .filter(
                Message.agent_id == ag.id,
                Message.created_at >= today_start,
            )
            .all()
        )

        result.append({
            "id": str(ag.id),
            "agent_code": ag.agent_code,
            "name": ag.name,
            "status": ag.status,
            "model": (ag.model_config or {}).get("model", "gpt-4o-mini"),
            "calls": total_calls,
            "success": total_calls,
            "errors": 0,
            "avg_latency": avg_latency,
            "tokens_today": tokens_today,
            "cost_today": round(cost_today, 6),
            "messages_today": len(messages_today),
        })

    return {"agents": result, "generated_at": now.isoformat()}


@router.get("/agents/logs")
def get_agent_logs(
    agent_code: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Lấy messages gần nhất từ DB làm log entries."""
    q = (
        db.query(Message, Agent.agent_code, Agent.name)
        .outerjoin(Agent, Message.agent_id == Agent.id)
        .filter(Message.role == "assistant")
    )

    if agent_code:
        q = q.filter(Agent.agent_code == agent_code)

    rows = q.order_by(desc(Message.created_at)).limit(limit).all()

    logs = []
    for msg, a_code, a_name in rows:
        level = "warn" if (msg.latency_ms or 0) > 5000 else "info"
        logs.append({
            "time": msg.created_at.strftime("%H:%M:%S") if msg.created_at else "—",
            "level": level,
            "agent": a_name or "Unknown",
            "agent_code": a_code or "unknown",
            "message": (msg.content or "")[:200],
            "latency_ms": msg.latency_ms,
            "tokens": msg.tokens_used,
        })

    return {"logs": logs, "count": len(logs)}
