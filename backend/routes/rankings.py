from __future__ import annotations

import csv
import io
import math
from typing import List, Optional

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from backend.config import settings
from backend.data_service import data_service
from backend.schemas import RankingItem, RankingsResponse

router = APIRouter(prefix="/api", tags=["rankings"])


def _filter_and_sort(
    rows: List[dict],
    search: Optional[str],
    risk_category: Optional[str],
    sort_by: str,
    sort_dir: str,
) -> List[dict]:
    filtered = rows
    if search and search.strip():
        q = search.strip().lower()
        filtered = [r for r in filtered if q in str(r.get("transformer_id", "")).lower()]

    if risk_category and risk_category.strip() and risk_category.strip().lower() != "all":
        rc = risk_category.strip().lower()
        filtered = [
            r
            for r in filtered
            if (r.get("risk_category") or "").strip().lower() == rc
        ]

    reverse = sort_dir.lower() != "asc"
    valid_sort = {
        "rank": lambda r: (r.get("rank") is None, r.get("rank") or 999999),
        "risk_score": lambda r: (r.get("risk_score") is None, r.get("risk_score") if r.get("risk_score") is not None else -1.0),
        "transformer_id": lambda r: str(r.get("transformer_id", "")),
        "notification_count": lambda r: (r.get("notification_count") is None, r.get("notification_count") or 0),
        "failure_count": lambda r: (r.get("failure_count") is None, r.get("failure_count") or 0),
        "last_event_date": lambda r: (r.get("last_event_date") is None, r.get("last_event_date") or ""),
    }
    key_fn = valid_sort.get(sort_by, valid_sort["rank"])
    return sorted(filtered, key=key_fn, reverse=reverse)


@router.get("/rankings", response_model=RankingsResponse)
def get_rankings(
    search: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    sort_by: str = Query(default="rank"),
    sort_dir: str = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=500),
) -> RankingsResponse:
    rows, scoring_available, scoring_source = data_service.build_candidate_rows()
    filtered = _filter_and_sort(rows, search, risk_category, sort_by, sort_dir)

    total = len(filtered)
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    start = (page - 1) * page_size
    page_items = filtered[start : start + page_size]

    integrity_note = (
        "Candidate IDs use dt_maint_id (maintenance code system). "
        "dt_master and May 2026 peak loading cannot be joined."
    )
    if not scoring_available:
        integrity_note += " Risk scores are unavailable until model predictions exist in submission/."

    return RankingsResponse(
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        scoring_available=scoring_available,
        scoring_source=scoring_source,
        risk_tier_policy=settings.risk_tier_policy,
        items=[RankingItem(**r) for r in page_items],
        integrity_note=integrity_note,
    )


@router.get("/rankings/export")
def export_rankings_csv(
    search: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    sort_by: str = Query(default="rank"),
    sort_dir: str = Query(default="asc"),
) -> StreamingResponse:
    rows, _, _ = data_service.build_candidate_rows()
    filtered = _filter_and_sort(rows, search, risk_category, sort_by, sort_dir)

    buf = io.StringIO()
    fieldnames = [
        "rank",
        "transformer_id",
        "id_type",
        "window_start",
        "window_end",
        "risk_score",
        "risk_category",
        "predicted_label",
        "notification_count",
        "failure_count",
        "preventive_count",
        "last_event_date",
        "data_completeness",
        "has_master_join",
        "has_loading_join",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in filtered:
        writer.writerow({k: r.get(k) for k in fieldnames})

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=gridwatch_rankings.csv"},
    )
