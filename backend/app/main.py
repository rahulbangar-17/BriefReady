import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from app.routes.analysis import router as analysis_router
from app.routes.persistence import router as persistence_router
from briefready_ai.router import router as ai_router
from app.database.db import engine, Base
from app.models.project import Project  # noqa: F401
from app.models import relational  # noqa: F401

app = FastAPI(title="BriefReady API", description="Backend API for BriefReady", version="1.1.0")

origins = [x.strip().rstrip("/") for x in os.getenv(
    "FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)


@app.on_event("startup")
def initialize_database():
    Base.metadata.create_all(bind=engine)
    # create_all does not add columns to an existing deployment.
    columns = {c["name"] for c in inspect(engine).get_columns("projects")}
    if "analysis_result" not in columns:
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE projects ADD COLUMN analysis_result TEXT"))


app.include_router(analysis_router, prefix="/api/v1")
app.include_router(ai_router)
app.include_router(persistence_router)


@app.get("/")
def home():
    return {"message": "Welcome to BriefReady!", "status": "running", "docs": "/docs"}


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception:
        return {"status": "degraded", "database": "unavailable"}
