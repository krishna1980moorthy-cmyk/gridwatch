from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import init_db
from backend.routes import (
    analytics,
    data,
    health,
    model,
    overview,
    rankings,
    transformers,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="GRIDWATCH API",
    description=(
        "Predictive Maintenance Backend for Distribution Transformers "
        "(Odisha Energy Innovation Hackathon 2027 - Statement 4). "
        "Serves verified dataset facts, real ML artifacts, and SQLite audit logging."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(overview.router)
app.include_router(rankings.router)
app.include_router(transformers.router)
app.include_router(analytics.router)
app.include_router(model.router)
app.include_router(data.router)


@app.get("/")
def root() -> dict:
    return {
        "service": "GRIDWATCH API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }
