import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.api import (
    admin,
    admin_data,
    auth,
    classroom,
    combine,
    courses,
    devices,
    doubts,
    generation,
    lesson_review,
    lessons,
    library,
    logbook,
    monitoring,
    public,
    student,
    student_learning,
    syllabus,
    teacher,
    teacher_dashboard,
    videos,
)
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging_config import setup_logging
from app.core.middleware import REQUEST_ID_HEADER, register_request_middleware
from app.core.security_headers import register_security_headers
from app.db.base import Base
from app.db.session import engine, get_db
from app.frontend import mount_frontend
from app.services import logbook as logbook_service
from app.services.lesson_generation import fail_interrupted_jobs
from app.services.llm_client import call_llm
from app.services.translation_queue import queue_missing_translations

settings = get_settings()
setup_logging(settings.log_level, settings.log_file)
logger = logging.getLogger("app")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.check_online()
    # Development: create missing tables on startup.
    # Keep the models aligned with the team's database DDL.
    Base.metadata.create_all(bind=engine)
    interrupted = fail_interrupted_jobs()
    if interrupted:
        logger.warning("Marked %s interrupted lesson generation job(s) as failed", interrupted)
    missing = queue_missing_translations(call_llm)
    if missing:
        logger.info("Preparing %s missing lesson translation(s) in the background", missing)
    logger.info("Application started (env=%s)", settings.app_env)
    copying = logbook_service.start()
    yield
    logbook_service.stop(copying)
    logger.info("Application stopped")


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug and settings.is_development,
    lifespan=lifespan,
    # The API description is a tool for developers, not for visitors.
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    openapi_url="/openapi.json" if settings.is_development else None,
)

# Order matters: the request middleware is added first so that CORS wraps it
# and CORS headers are also present on error responses.
register_request_middleware(app)
register_security_headers(app, https=not settings.is_development)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip().rstrip("/") for o in settings.allowed_origins.split(",") if o.strip()],
    allow_credentials=False,  # the API uses Bearer tokens, not cookies
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", REQUEST_ID_HEADER],
    expose_headers=[REQUEST_ID_HEADER],
)
register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(teacher.router)
app.include_router(teacher_dashboard.router)
app.include_router(lessons.router)
app.include_router(courses.router)
app.include_router(syllabus.router)
app.include_router(generation.router)
app.include_router(lesson_review.router)
app.include_router(student.router)
app.include_router(student_learning.router)
app.include_router(admin.router)
app.include_router(admin_data.router)
app.include_router(library.router)
app.include_router(combine.router)
app.include_router(devices.router)
app.include_router(doubts.router)
app.include_router(classroom.router)
app.include_router(classroom.teacher_router)
app.include_router(logbook.router)
app.include_router(monitoring.router)
app.include_router(public.router)
app.include_router(videos.router)

# Module 2 web UI (M2-P01): / redirects to the login page.
mount_frontend(app)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/health/db", tags=["system"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": db.get_bind().dialect.name}


if settings.is_development:

    @app.get("/debug/error", include_in_schema=False)
    def debug_error():
        """Development only: raises an error to demonstrate the 500 handler."""
        raise RuntimeError("Deliberate test error")
