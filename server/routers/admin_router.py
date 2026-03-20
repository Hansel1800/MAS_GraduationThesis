"""
Admin Router — Full CRUD API for Admin Portal
Endpoints: /api/v1/admin/...

Sections:
  - Users       : GET/POST/PATCH/DELETE /admin/users
  - Overview    : GET /admin/overview, /admin/overview/service-health
  - Events      : GET/POST/PATCH/DELETE /admin/events
  - Scholarships: GET/POST/PATCH/DELETE /admin/scholarships
  - Agents      : GET /admin/agents/stats, /admin/agents/logs
  - Settings    : GET/PUT /admin/settings
"""

import uuid
import time
import hashlib
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Any
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Date, desc, or_
from passlib.context import CryptContext

from server.core.database import get_db
from server.models.users import User
from server.models.events import Event, EventRegistration
from server.models.scholarship import Scholarship
from server.models.agents import Agent
from server.models.conversations import Conversation, Message
from server.models.analytics import UsageEvent

router = APIRouter(prefix="/admin", tags=["Admin"])

# ── Password hashing ──────────────────────────────────────────────────────────
pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class UserCreateSchema(BaseModel):
    email: str
    full_name: str
    password: str
    role: str = "student"
    student_id: Optional[str] = None
    phone: Optional[str] = None
    major_code: Optional[str] = None
    year: Optional[int] = None
    faculty: Optional[str] = None

class UserUpdateSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    student_id: Optional[str] = None
    role: Optional[str] = None
    major_code: Optional[str] = None
    year: Optional[int] = None
    faculty: Optional[str] = None
    is_active: Optional[bool] = None

class EventCreateSchema(BaseModel):
    title: str
    date: Optional[datetime] = None
    location: Optional[str] = None
    capacity: int = 100
    category: Optional[str] = None
    credit_points: int = 0
    description: Optional[str] = None
    banner_url: Optional[str] = None

class EventUpdateSchema(BaseModel):
    title: Optional[str] = None
    date: Optional[datetime] = None
    location: Optional[str] = None
    capacity: Optional[int] = None
    category: Optional[str] = None
    credit_points: Optional[int] = None
    description: Optional[str] = None
    banner_url: Optional[str] = None
    status: Optional[str] = None
    is_active: Optional[bool] = None

class ScholarshipCreateSchema(BaseModel):
    title: str
    provider: str
    amount: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    gpa_required: float = 0.0
    category: str = "internal"
    requirements: Optional[str] = None
    banner_url: Optional[str] = None

class ScholarshipUpdateSchema(BaseModel):
    title: Optional[str] = None
    provider: Optional[str] = None
    amount: Optional[str] = None
    description: Optional[str] = None
    deadline: Optional[datetime] = None
    gpa_required: Optional[float] = None
    category: Optional[str] = None
    status: Optional[str] = None
    requirements: Optional[str] = None
    is_active: Optional[bool] = None


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER
# ═══════════════════════════════════════════════════════════════════════════════

def serialize_user(u: User) -> dict:
    return {
        "id": str(u.id),
        "student_id": u.student_id,
        "email": u.email,
        "full_name": u.full_name,
        "phone": u.phone,
        "role": u.role,
        "major_code": u.major_code,
        "year": u.year,
        "faculty": u.faculty,
        "avatar_url": u.avatar_url,
        "is_active": u.is_active,
        "email_verified": u.email_verified,
        "created_at": u.created_at.isoformat() if u.created_at else None,
        "updated_at": u.updated_at.isoformat() if u.updated_at else None,
        "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
    }

def serialize_event(e: Event) -> dict:
    return {
        "id": str(e.id),
        "event_id": e.event_id,
        "title": e.name,
        "date": e.start_date.isoformat() if e.start_date else None,
        "location": e.location,
        "capacity": 200,           # placeholder — add column if needed
        "registered": 0,
        "status": "upcoming" if (e.start_date and e.start_date > datetime.now()) else "ended",
        "category": "Sự kiện",
        "credit_points": e.point_reward or 0,
        "description": e.description,
        "banner_url": e.image_url,
        "is_active": e.is_active,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }

def serialize_scholarship(s: Scholarship) -> dict:
    return {
        "id": str(s.id),
        "title": s.title,
        "provider": s.provider,
        "amount": s.amount,
        "description": s.description,
        "deadline": s.deadline.isoformat() if s.deadline else None,
        "gpa_required": s.gpa_required,
        "category": s.category,
        "status": s.status,
        "applicants": s.applicant_count,
        "banner_url": s.banner_url,
        "is_active": s.is_active,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# 1. USER CRUD
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/users")
def list_users(
    search: Optional[str] = Query(None, description="Search by name, email, student_id"),
    role: Optional[str] = Query(None, description="student | admin | staff | all"),
    is_active: Optional[bool] = Query(None),
    major_code: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách người dùng với pagination và filters."""
    q = db.query(User)

    if search:
        pattern = f"%{search}%"
        q = q.filter(
            or_(
                User.full_name.ilike(pattern),
                User.email.ilike(pattern),
                User.student_id.ilike(pattern),
            )
        )
    if role and role != "all":
        q = q.filter(User.role == role)
    if is_active is not None:
        q = q.filter(User.is_active == is_active)
    if major_code:
        q = q.filter(User.major_code == major_code)

    total = q.count()
    users = (
        q.order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "items": [serialize_user(u) for u in users],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.post("/users", status_code=201)
def create_user(data: UserCreateSchema, db: Session = Depends(get_db)):
    """Tạo tài khoản người dùng mới."""
    # Check duplicate email
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=400, detail="Email đã tồn tại trong hệ thống")
    # Check duplicate student_id
    if data.student_id and db.query(User).filter(User.student_id == data.student_id).first():
        raise HTTPException(status_code=400, detail="Mã sinh viên đã tồn tại")

    new_user = User(
        email=data.email,
        full_name=data.full_name,
        password_hash=pwd_ctx.hash(data.password),
        role=data.role,
        student_id=data.student_id,
        phone=data.phone,
        major_code=data.major_code,
        year=data.year,
        faculty=data.faculty,
        is_active=True,
    )
    db.add(new_user)
    try:
        db.commit()
        db.refresh(new_user)
        return serialize_user(new_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/users/{user_id}")
def get_user(user_id: str, db: Session = Depends(get_db)):
    """Chi tiết một người dùng."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    return serialize_user(user)


@router.patch("/users/{user_id}")
def update_user(user_id: str, data: UserUpdateSchema, db: Session = Depends(get_db)):
    """Cập nhật thông tin người dùng."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(user, key, value)

    try:
        db.commit()
        db.refresh(user)
        return serialize_user(user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/users/{user_id}")
def delete_user(user_id: str, hard: bool = Query(False), db: Session = Depends(get_db)):
    """Xóa người dùng. hard=False → soft delete (is_active=False), hard=True → xóa vĩnh viễn."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")

    if hard:
        db.delete(user)
    else:
        user.is_active = False

    db.commit()
    return {"message": f"Đã {'xóa vĩnh viễn' if hard else 'khóa'} tài khoản {user.full_name}"}


@router.post("/users/{user_id}/toggle-status")
def toggle_user_status(user_id: str, db: Session = Depends(get_db)):
    """Bật/tắt trạng thái hoạt động của người dùng nhanh."""
    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    user = db.query(User).filter(User.id == uid).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    user.is_active = not user.is_active
    db.commit()
    return {"id": str(user.id), "is_active": user.is_active}


# ═══════════════════════════════════════════════════════════════════════════════
# 2. OVERVIEW STATS
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/overview")
def get_overview(db: Session = Depends(get_db)):
    """Dashboard KPIs: users, conversations, messages, agent distribution."""
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # User stats
    total_users   = db.query(User).count()
    active_users  = db.query(User).filter(User.is_active == True).count()
    students      = db.query(User).filter(User.role == "student").count()
    admins        = db.query(User).filter(User.role == "admin").count()

    # Conversation & message stats
    total_conversations = db.query(Conversation).count()
    total_messages      = db.query(Message).count()

    today_messages = (
        db.query(Message)
        .filter(Message.created_at >= today_start)
        .count()
    )

    # Agent distribution — count conversations per agent
    agent_dist_rows = (
        db.query(Agent.agent_code, Agent.name, func.count(Conversation.id).label("conv_count"))
        .outerjoin(Conversation, Conversation.agent_id == Agent.id)
        .group_by(Agent.agent_code, Agent.name)
        .all()
    )

    total_convs_for_pct = sum(r.conv_count for r in agent_dist_rows) or 1
    agent_distribution = [
        {
            "agent_code": r.agent_code,
            "name": r.name,
            "conversations": r.conv_count,
            "percentage": round(r.conv_count / total_convs_for_pct * 100, 1),
        }
        for r in agent_dist_rows
    ]

    # Recent 7 days daily message counts
    weekly_trend = []
    for i in range(6, -1, -1):
        day = today_start - timedelta(days=i)
        count = (
            db.query(Message)
            .filter(
                Message.created_at >= day,
                Message.created_at < day + timedelta(days=1),
            )
            .count()
        )
        weekly_trend.append({"date": day.strftime("%Y-%m-%d"), "messages": count})

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "students": students,
            "admins": admins,
        },
        "conversations": {
            "total": total_conversations,
            "messages_total": total_messages,
            "messages_today": today_messages,
        },
        "agent_distribution": agent_distribution,
        "weekly_trend": weekly_trend,
    }


@router.get("/overview/service-health")
def get_service_health(db: Session = Depends(get_db)):
    """Kiểm tra health các dịch vụ: PostgreSQL, ChromaDB."""
    services = []

    # PostgreSQL ping
    t0 = time.monotonic()
    try:
        db.execute(db.bind.connect().execute if False else db.execute.__wrapped__ if hasattr(db.execute, '__wrapped__') else db.execute)
        db.execute(db.get_bind().connect().execution_options())
    except Exception:
        pass
    try:
        from sqlalchemy import text
        t0 = time.monotonic()
        db.execute(text("SELECT 1"))
        pg_latency = int((time.monotonic() - t0) * 1000)
        services.append({"name": "PostgreSQL", "status": "online", "latency_ms": pg_latency})
    except Exception as e:
        services.append({"name": "PostgreSQL", "status": "down", "latency_ms": None, "error": str(e)})

    # ChromaDB ping
    try:
        import httpx
        t0 = time.monotonic()
        resp = httpx.get("http://localhost:8005/api/v1/heartbeat", timeout=2)
        chroma_latency = int((time.monotonic() - t0) * 1000)
        services.append({
            "name": "ChromaDB",
            "status": "online" if resp.status_code == 200 else "warning",
            "latency_ms": chroma_latency,
        })
    except Exception:
        services.append({"name": "ChromaDB", "status": "warning", "latency_ms": None})

    # MinIO ping
    try:
        import httpx
        t0 = time.monotonic()
        resp = httpx.get("http://localhost:9005/minio/health/live", timeout=2)
        minio_latency = int((time.monotonic() - t0) * 1000)
        services.append({
            "name": "MinIO",
            "status": "online" if resp.status_code == 200 else "warning",
            "latency_ms": minio_latency,
        })
    except Exception:
        services.append({"name": "MinIO", "status": "warning", "latency_ms": None})

    return {"services": services, "checked_at": datetime.now(timezone.utc).isoformat()}


# ═══════════════════════════════════════════════════════════════════════════════
# 3. EVENTS CRUD
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/events")
def list_events(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),     # upcoming | ongoing | ended
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách sự kiện với pagination."""
    q = db.query(Event)

    if search:
        q = q.filter(
            or_(Event.name.ilike(f"%{search}%"), Event.location.ilike(f"%{search}%"))
        )
    if status == "upcoming":
        q = q.filter(Event.start_date > datetime.now())
    elif status == "ended":
        q = q.filter(Event.start_date <= datetime.now())

    total  = q.count()
    events = q.order_by(Event.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [serialize_event(e) for e in events],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/events", status_code=201)
def create_event(data: EventCreateSchema, db: Session = Depends(get_db)):
    """Tạo sự kiện mới."""
    # Generate event_id auto
    slug = data.title.lower().replace(" ", "_")[:30]
    event_id = f"evt_{slug}_{int(datetime.now().timestamp())}"

    new_event = Event(
        event_id=event_id,
        name=data.title,
        start_date=data.date,
        location=data.location,
        description=data.description,
        point_reward=data.credit_points,
        image_url=data.banner_url,
        is_active=True,
    )
    db.add(new_event)
    try:
        db.commit()
        db.refresh(new_event)
        return serialize_event(new_event)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/events/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")
    return serialize_event(event)


@router.patch("/events/{event_id}")
def update_event(event_id: str, data: EventUpdateSchema, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")

    mapping = {
        "title": "name", "date": "start_date", "credit_points": "point_reward",
        "banner_url": "image_url",
    }
    for key, value in data.dict(exclude_unset=True).items():
        db_key = mapping.get(key, key)
        setattr(event, db_key, value)

    try:
        db.commit()
        db.refresh(event)
        return serialize_event(event)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/events/{event_id}")
def delete_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.event_id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Không tìm thấy sự kiện")
    db.delete(event)
    db.commit()
    return {"message": f"Đã xóa sự kiện: {event.name}"}


# ═══════════════════════════════════════════════════════════════════════════════
# 4. SCHOLARSHIPS CRUD
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/scholarships")
def list_scholarships(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),       # open | closed
    category: Optional[str] = Query(None),     # internal | external
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Danh sách học bổng."""
    q = db.query(Scholarship).filter(Scholarship.is_active == True)

    if search:
        q = q.filter(
            or_(
                Scholarship.title.ilike(f"%{search}%"),
                Scholarship.provider.ilike(f"%{search}%"),
            )
        )
    if status:
        q = q.filter(Scholarship.status == status)
    if category:
        q = q.filter(Scholarship.category == category)

    total = q.count()
    items = q.order_by(Scholarship.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return {
        "items": [serialize_scholarship(s) for s in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/scholarships", status_code=201)
def create_scholarship(data: ScholarshipCreateSchema, db: Session = Depends(get_db)):
    """Tạo học bổng mới."""
    sc = Scholarship(**data.dict())
    db.add(sc)
    try:
        db.commit()
        db.refresh(sc)
        return serialize_scholarship(sc)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/scholarships/{scholarship_id}")
def update_scholarship(scholarship_id: str, data: ScholarshipUpdateSchema, db: Session = Depends(get_db)):
    try:
        sid = uuid.UUID(scholarship_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    sc = db.query(Scholarship).filter(Scholarship.id == sid).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Không tìm thấy học bổng")

    for key, value in data.dict(exclude_unset=True).items():
        setattr(sc, key, value)
    try:
        db.commit()
        db.refresh(sc)
        return serialize_scholarship(sc)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/scholarships/{scholarship_id}")
def delete_scholarship(scholarship_id: str, db: Session = Depends(get_db)):
    try:
        sid = uuid.UUID(scholarship_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ID")
    sc = db.query(Scholarship).filter(Scholarship.id == sid).first()
    if not sc:
        raise HTTPException(status_code=404, detail="Không tìm thấy học bổng")

    sc.is_active = False  # soft delete
    db.commit()
    return {"message": f"Đã xóa học bổng: {sc.title}"}


# ═══════════════════════════════════════════════════════════════════════════════
# 5. AGENT MONITOR
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/agents/stats")
def get_agent_stats(db: Session = Depends(get_db)):
    """
    Thống kê per-agent từ usage_events và messages tables.
    Trả về: calls, success, errors, avg_latency, tokens_today, cost_today.
    """
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    agents = db.query(Agent).all()
    result = []

    for ag in agents:
        # All-time stats from usage_events linked to agent's conversations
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

        total_calls  = len(all_events)
        avg_latency  = int(sum(e.latency_ms or 0 for e in all_events) / total_calls) if total_calls else 0

        # Today tokens + cost
        today_events = (
            db.query(UsageEvent)
            .filter(
                UsageEvent.conversation_id.in_(conv_ids),
                UsageEvent.created_at >= today_start,
            )
            .all()
        )

        tokens_today = sum(e.tokens_used or 0 for e in today_events)
        cost_today   = float(sum(e.cost_usd or 0 for e in today_events))

        # Messages for this agent today as proxy for success/error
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
            "success": total_calls,   # usage_events = successful calls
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
    """
    Lấy messages gần nhất từ DB làm log entries.
    Filter theo agent_code nếu cần.
    """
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


# ═══════════════════════════════════════════════════════════════════════════════
# 6. SETTINGS
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/settings")
def get_settings():
    """Trả về cấu hình hệ thống (non-sensitive fields only)."""
    from server.core.config import settings as cfg
    return {
        "project_name": cfg.PROJECT_NAME,
        "api_version": cfg.API_V1_STR,
        "environment": getattr(cfg, "ENVIRONMENT", "development"),
        "chroma_host": getattr(cfg, "CHROMA_HOST", "localhost"),
        "chroma_port": getattr(cfg, "CHROMA_PORT", 8005),
        "minio_endpoint": getattr(cfg, "MINIO_ENDPOINT", "localhost:9005"),
    }


@router.put("/settings")
def update_settings(data: dict):
    """
    Update system settings.
    NOTE: Hiện tại chỉ trả về echo — production cần persist vào DB/env.
    """
    # TODO: persist to SystemConfig table
    return {"message": "Đã nhận cấu hình (chưa persist)", "received": data}
