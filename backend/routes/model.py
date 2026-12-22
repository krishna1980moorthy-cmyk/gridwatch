from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.data_service import data_service
from backend.database import get_db
from backend.models_db import AuditLog
from backend.schemas import ModelResponse, PredictResponse, RankingItem

router = APIRouter(prefix="/api", tags=["model"])


@router.get("/model", response_model=ModelResponse)
def get_model_info() -> ModelResponse:
    return ModelResponse(**data_service.get_model_info())


@router.post("/predict", response_model=PredictResponse)
def run_or_reload_predictions(db: Session = Depends(get_db)) -> PredictResponse:
    # Reload fresh artifacts from disk (never overwrites dataset or invents scores)
    data_service.clear_cache()
    rows, scoring_available, scoring_source = data_service.build_candidate_rows()

    scored_count = sum(1 for r in rows if r.get("risk_score") is not None)
    high_cnt = sum(
        1 for r in rows if str(r.get("risk_category") or "").upper() in ("CRITICAL", "HIGH")
    )
    med_cnt = sum(
        1 for r in rows if str(r.get("risk_category") or "").upper() == "MEDIUM"
    )
    low_cnt = sum(
        1 for r in rows if str(r.get("risk_category") or "").upper() == "LOW"
    )

    if scoring_available and scoring_source:
        status = "scored"
        source = scoring_source
        msg = f"Reloaded real scored predictions from {scoring_source} for {scored_count}/{len(rows)} candidates."
    else:
        status = "no_model_artifact"
        source = "dataset/test/prediction_candidates"
        msg = (
            "No trained prediction artifact found in submission/ yet. "
            "Returned the real candidate list with verified maintenance counts only (no fabricated scores)."
        )

    db.add(
        AuditLog(
            action="PREDICT_REFRESH",
            entity_type="model",
            entity_id=source,
            actor="operator",
            details=msg,
        )
    )
    db.commit()

    return PredictResponse(
        status=status,
        source=source,
        candidate_count=len(rows),
        scored_count=scored_count,
        high_risk_count=high_cnt,
        medium_risk_count=med_cnt,
        low_risk_count=low_cnt,
        message=msg,
        predictions=[RankingItem(**r) for r in rows],
    )
