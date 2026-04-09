from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langserve import add_routes
from server.core.config import settings
from server.core.logging_config import system_logger
from server.routers.bav_research_router import router as agent_router
from server.routers.bav_job_router import router as bav_assistant_router
from server.routers.bav_regulation_router import router as regulation_router
from server.routers.it_study_router import router as it_study_router
from server.routers.bav_plagiarism_router import router as plagiarism_router
from server.routers.bav_scholarship_router import router as scholarship_router
from server.routers.bav_event_router import router as event_router
from server.routers.admin import router as admin_router
from server.routers.auth_router import router as auth_router
from server.routers.data_pipeline_router import router as pipeline_router
from server.agents.bav_research_agent import create_research_chain

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
)

# CORS Configuration
origins = [
    "http://localhost",
    "http://localhost:8501",  # Streamlit
    "http://localhost:3000",  # React
    "http://localhost:3001",  # React (alternate port)
    "http://localhost:5173",  # Vite
    "http://14.225.222.234:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# from server.routers.bav_major_advisor_router import router as major_advisor_router

from server.routers.chat_history_router import router as chat_router

# Include API routers
app.include_router(agent_router, prefix=settings.API_V1_STR)
app.include_router(bav_assistant_router, prefix=settings.API_V1_STR)
app.include_router(regulation_router, prefix=settings.API_V1_STR)
app.include_router(scholarship_router, prefix=settings.API_V1_STR)
app.include_router(event_router, prefix=settings.API_V1_STR)
app.include_router(admin_router, prefix=settings.API_V1_STR)
app.include_router(it_study_router, prefix=settings.API_V1_STR)
app.include_router(plagiarism_router, prefix=settings.API_V1_STR)
app.include_router(chat_router, prefix=settings.API_V1_STR)
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(pipeline_router, prefix=f"{settings.API_V1_STR}/pipeline", tags=["Data Pipeline"])

# =====================================================
# LANGSERVE PLAYGROUND (tạm thời, sẽ thay bằng ReactJS)
# Truy cập: http://localhost:8000/research/playground
# =====================================================
research_chain = create_research_chain()
add_routes(
    app,
    research_chain,
    path="/research",
    playground_type="default",
)


@app.get("/")
def root():
    return {
        "message": "Chào mừng đến với Hệ thống Multi-Agent HVNH",
        "api_docs": f"{settings.API_V1_STR}/docs",
        "playground": "/research/playground",
        "agents": [
            "nghien_cuu - Nghiên Cứu Khoa Học",
            "hoc_bong - Hỗ Trợ Học Bổng",
            "hanh_chinh - Thủ Tục Hành Chính",
            "nghe_nghiep - Tư Vấn Nghề Nghiệp",
            "mon_hoc - Tư Vấn Môn Học",
            "su_kien - Sự Kiện và Hoạt Động",
        ]
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "HVNH Multi-Agent API"}


@app.get(f"{settings.API_V1_STR}/suggestions/{{agent_type}}")
def get_suggestions(agent_type: str):
    from server.data.suggested_questions import get_suggestions_by_agent
    return {"suggestions": get_suggestions_by_agent(agent_type)}


@app.on_event("startup")
async def startup_event():
    from server.core.database import engine, Base
    import server.models.jobs           # noqa
    import server.models.conversations  # noqa
    import server.models.analytics      # noqa
    import server.models.scholarship    # noqa — Scholarship table
    Base.metadata.create_all(bind=engine)

    system_logger.info("=== HVNH Multi-Agent System khởi động ===")
    system_logger.info(f"API docs:          http://localhost:8000{settings.API_V1_STR}/docs")
    system_logger.info(f"Playground:        http://localhost:8000/research/playground")
    system_logger.info(f"ChromaDB Admin UI: http://localhost:3001")
    system_logger.info(f"MinIO Console:     http://localhost:9006")

    # Tự động dọn dẹp JD hết hạn mỗi lần khởi động
    try:
        from server.services.job_indexer import purge_expired_jobs
        result = purge_expired_jobs()
        system_logger.info(f"[Startup] Purged expired JDs: PG={result.get('deleted_pg',0)}, Chroma={result.get('deleted_chroma',0)}")
    except Exception as e:
        system_logger.warning(f"[Startup] Purge failed (non-critical): {e}")



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("server.main:app", host="0.0.0.0", port=8000, reload=True)
