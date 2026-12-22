from __future__ import annotations

from fastapi import APIRouter

from backend.data_service import data_service
from backend.schemas import AnalyticsResponse

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics() -> AnalyticsResponse:
    return AnalyticsResponse(**data_service.get_analytics())
