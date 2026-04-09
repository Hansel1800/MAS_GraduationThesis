"""
Admin Router Package — Gom tất cả sub-routers vào một router duy nhất.

Cấu trúc:
  admin/
  ├── __init__.py         ← File này — export `router`
  ├── schemas.py          ← Shared Pydantic schemas
  ├── user_router.py      ← CRUD Users
  ├── event_router.py     ← CRUD Events + ChromaDB sync
  ├── scholarship_router.py ← CRUD Scholarships + ChromaDB sync
  ├── overview_router.py  ← Dashboard stats + Service health
  ├── agent_router.py     ← Agent monitoring
  ├── data_router.py      ← ChromaDB data management
  └── settings_router.py  ← System settings

main.py chỉ cần:
  from server.routers.admin import router as admin_router
"""
from fastapi import APIRouter

from .user_router import router as user_router
from .event_router import router as event_router
from .scholarship_router import router as scholarship_router
from .overview_router import router as overview_router
from .agent_router import router as agent_router
from .data_router import router as data_router
from .settings_router import router as settings_router

router = APIRouter(prefix="/admin", tags=["Admin"])

router.include_router(user_router)
router.include_router(event_router)
router.include_router(scholarship_router)
router.include_router(overview_router)
router.include_router(agent_router)
router.include_router(data_router)
router.include_router(settings_router)
