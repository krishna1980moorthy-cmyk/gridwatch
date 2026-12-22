from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import text

from backend.config import settings
from backend.data_service import data_service
from backend.database import get_engine
from backend.schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    sqlite_ready = False
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
            sqlite_ready = True
    except Exception:
        sqlite_ready = False

    return HealthResponse(
        status="ok",
        service="gridwatch-backend",
        dataset_available=data_service.dataset_available(),
        dataset_dir=str(settings.DATASET_DIR),
        artifacts=data_service.artifacts_status(),
        sqlite_ready=sqlite_ready,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
