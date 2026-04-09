"""
Admin Pydantic Schemas — Shared across all admin sub-routers.
"""
from typing import Optional
from datetime import datetime
from pydantic import BaseModel


# ── User Schemas ──────────────────────────────────────────────────────────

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


# ── Event Schemas ─────────────────────────────────────────────────────────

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


# ── Scholarship Schemas ───────────────────────────────────────────────────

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
