from __future__ import annotations

from fastapi import APIRouter

from backend.data_service import data_service
from backend.schemas import OverviewResponse

router = APIRouter(prefix="/api", tags=["overview"])


@router.get("/overview", response_model=OverviewResponse)
def get_overview() -> OverviewResponse:
    return OverviewResponse(**data_service.get_overview())
