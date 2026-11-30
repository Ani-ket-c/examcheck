"""FastAPI application for ExamCheck."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, exams, grading, research, students, revaluations, admin
from app.config import get_settings
from app.db.base import create_tables, get_session_factory
from app.db.seed import seed_database

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: ensure tables exist and seed data is present
    create_tables()
    db = get_session_factory()()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Long-answer exam grading platform for Indian university exams",
    lifespan=lifespan,
)

# CORS configuration for SvelteKit frontend (Vite dev server)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router, prefix="/api")
app.include_router(exams.router, prefix="/api")
app.include_router(grading.router, prefix="/api")
app.include_router(research.router, prefix="/api")
app.include_router(students.router, prefix="/api")
app.include_router(revaluations.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.app_name,
        "pipeline_mode": settings.pipeline_mode,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model if settings.llm_provider == "ollama" else settings.groq_model if settings.llm_provider == "groq" else None,
        "ocr_provider": settings.ocr_provider,
    }
