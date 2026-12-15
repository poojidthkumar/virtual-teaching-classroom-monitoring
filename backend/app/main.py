from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

import app.models  # noqa: F401  (registers the models on Base.metadata)
from app.api import admin, auth, courses, student, teacher
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine, get_db

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.app_env != "development" and settings.secret_key == "change_me":
        raise RuntimeError("SECRET_KEY must be changed outside development")
    # Development: create missing tables on startup.
    # Keep the models aligned with the team's database DDL.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(teacher.router)
app.include_router(courses.router)
app.include_router(student.router)
app.include_router(admin.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}


@app.get("/health/db", tags=["system"])
def health_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": db.get_bind().dialect.name}
