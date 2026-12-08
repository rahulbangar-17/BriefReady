from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from app.routes.analysis import router as analysis_router
from app.routes.persistence import router as persistence_router
from briefready_ai.router import router as ai_router
from app.database.db import engine, Base
from app.models.project import Project
from app.models import relational  # noqa: F401 — register SQL handoff tables

app = FastAPI(
    title="BriefReady API",
    description="Backend API for BriefReady",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Automatically create database tables
Base.metadata.create_all(bind=engine)

# Register API routes
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(ai_router)
app.include_router(persistence_router)


@app.get("/")
def home():
    return {
        "message": "Welcome to BriefReady!",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}