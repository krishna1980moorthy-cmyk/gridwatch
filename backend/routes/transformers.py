from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.data_service import data_service
from backend.database import get_db
from backend.models_db import AuditLog, InspectionRecord
from backend.schemas import (
    InspectionCreateRequest,
    InspectionRecordOut,
    TransformerProfileResponse,
)

router = APIRouter(prefix="/api", tags=["transformers"])

_ALLOWED_PRIORITIES = {"Critical", "High", "Medium", "Low", "Deferred"}


def _to_inspection_out(rec: InspectionRecord) -> InspectionRecordOut:
    return InspectionRecordOut(
        id=rec.id,
        transformer_id=rec.transformer_id,
        priority=rec.priority,
        status=rec.status,
        recommended_action=rec.recommended_action,
        inspector_name=rec.inspector_name,
        notes=rec.notes,
        created_at=rec.created_at.isoformat() if rec.created_at else "",
    )


@router.get("/transformers/{transformer_id}", response_model=TransformerProfileResponse)
def get_transformer_profile(
    transformer_id: str,
    db: Session = Depends(get_db),
) -> TransformerProfileResponse:
    profile = data_service.get_transformer_profile(transformer_id)
    if profile is None:
        raise HTTPException(
            status_code=404,
            detail=f"Transformer ID '{transformer_id}' not found in candidates, maintenance, or dt_master.",
        )

    inspections: List[InspectionRecord] = (
        db.query(InspectionRecord)
        .filter(InspectionRecord.transformer_id == transformer_id.strip())
        .order_by(InspectionRecord.created_at.desc())
        .all()
    )
    profile["inspections"] = [_to_inspection_out(r) for r in inspections]
    return TransformerProfileResponse(**profile)


@router.post(
    "/transformers/{transformer_id}/inspection",
    response_model=InspectionRecordOut,
    status_code=201,
)
def create_inspection_record(
    transformer_id: str,
    payload: InspectionCreateRequest,
    db: Session = Depends(get_db),
) -> InspectionRecordOut:
    tid = transformer_id.strip()
    if not tid:
        raise HTTPException(status_code=400, detail="transformer_id must not be empty.")

    priority_norm = payload.priority.strip().title()
    if priority_norm not in _ALLOWED_PRIORITIES:
        raise HTTPException(
            status_code=400,
            detail=f"priority must be one of {sorted(_ALLOWED_PRIORITIES)}.",
        )

    profile = data_service.get_transformer_profile(tid)
    if profile is None:
        raise HTTPException(
            status_code=404,
            detail=f"Transformer ID '{tid}' not found in candidates, maintenance, or dt_master.",
        )

    rec = InspectionRecord(
        transformer_id=tid,
        priority=priority_norm,
        status=payload.status.strip() or "Scheduled",
        recommended_action=payload.recommended_action,
        inspector_name=payload.inspector_name,
        notes=payload.notes,
    )
    db.add(rec)
    db.flush()

    audit = AuditLog(
        action="INSPECTION_CREATED",
        entity_type="transformer",
        entity_id=tid,
        actor=payload.inspector_name or "operator",
        details=f"Advisory inspection set to priority={priority_norm}, status={rec.status}",
    )
    db.add(audit)
    db.commit()
    db.refresh(rec)

    return _to_inspection_out(rec)
