from __future__ import annotations

import io
import json
from typing import Dict, List, Set

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from backend.config import settings
from backend.data_service import data_service
from backend.database import get_db
from backend.models_db import AuditLog, UploadHistory
from backend.schemas import AuditLogOut

router = APIRouter(prefix="/api", tags=["data"])

KNOWN_SCHEMAS: Dict[str, Set[str]] = {
    "dt_master": {"dt_id", "dt_loading_key", "dt_name", "feeder_name", "rating_kva"},
    "dt_peak_loading_2026_05": {
        "month_year",
        "analysis_date",
        "dt_loading_key",
        "dt_name",
        "dt_capacity_kva",
        "peak_kva_avg_8_slots",
        "loading_fraction",
        "time_slot",
        "persistent_loading_band",
    },
    "maintenance_notifications": {
        "dt_maint_id",
        "notification_type",
        "notif_date",
        "malfunct_start",
        "malfunct_end",
        "notification_text",
        "functional_location_text",
        "equipment_text",
        "parts_serviced",
    },
    "prediction_candidates": {"dt_maint_id", "window_start", "window_end"},
}


@router.get("/data/summary")
def get_data_summary(db: Session = Depends(get_db)) -> dict:
    summary = data_service.get_data_summary()
    uploads = (
        db.query(UploadHistory)
        .order_by(UploadHistory.created_at.desc())
        .limit(20)
        .all()
    )
    summary["recent_uploads"] = [
        {
            "id": u.id,
            "filename": u.filename,
            "detected_table": u.detected_table,
            "row_count": u.row_count,
            "column_count": u.column_count,
            "validation_status": u.validation_status,
            "created_at": u.created_at.isoformat() if u.created_at else "",
        }
        for u in uploads
    ]
    return summary


@router.post("/data/upload")
async def validate_uploaded_data(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict:
    filename = file.filename or "upload"
    lower = filename.lower()
    if not (lower.endswith(".csv") or lower.endswith(".parquet")):
        raise HTTPException(
            status_code=400,
            detail="Only .csv and .parquet files are supported for schema validation.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        if lower.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(raw))
        else:
            df = pd.read_parquet(io.BytesIO(raw))
    except Exception as exc:
        raise HTTPException(
            status_code=400, detail=f"Failed to parse uploaded file: {exc}"
        ) from exc

    cols = [str(c) for c in df.columns]
    col_set = set(cols)

    best_match = None
    best_overlap = 0
    for table_name, expected in KNOWN_SCHEMAS.items():
        overlap = len(col_set & expected)
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = table_name

    missing_cols: List[str] = []
    extra_cols: List[str] = []
    if best_match is not None and best_overlap >= 2:
        expected = KNOWN_SCHEMAS[best_match]
        missing_cols = sorted(expected - col_set)
        extra_cols = sorted(col_set - expected)
        if not missing_cols and not extra_cols:
            validation_status = "valid"
        elif not missing_cols:
            validation_status = "warning"
        else:
            validation_status = "warning"
    else:
        best_match = None
        validation_status = "invalid"

    # Save validated upload metadata only (NEVER overwrite D:\odisha_energy_dataset\statement_4\)
    null_counts = {str(c): int(df[c].isna().sum()) for c in df.columns}
    dup_rows = int(df.duplicated().sum())
    preview_rows = df.head(10).where(pd.notna(df.head(10)), None).to_dict(orient="records")
    # Convert non-JSON values safely
    preview_safe = json.loads(json.dumps(preview_rows, default=str))

    summary_payload = {
        "filename": filename,
        "detected_table": best_match,
        "validation_status": validation_status,
        "row_count": int(len(df)),
        "column_count": len(cols),
        "columns": cols,
        "missing_columns": missing_cols,
        "extra_columns": extra_cols,
        "null_counts": null_counts,
        "duplicate_rows": dup_rows,
        "dataset_overwritten": False,
        "note": (
            f"Validated in-memory without modifying {settings.DATASET_DIR}."
        ),
        "preview": preview_safe,
    }

    hist = UploadHistory(
        filename=filename,
        detected_table=best_match,
        row_count=int(len(df)),
        column_count=len(cols),
        validation_status=validation_status,
        summary_json=json.dumps({k: v for k, v in summary_payload.items() if k != "preview"}),
    )
    db.add(hist)
    db.add(
        AuditLog(
            action="DATA_UPLOAD_VALIDATED",
            entity_type="upload",
            entity_id=filename,
            actor="operator",
            details=f"status={validation_status}, detected={best_match}, rows={len(df)}, overwritten=False",
        )
    )
    db.commit()

    return summary_payload


@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> List[AuditLogOut]:
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        AuditLogOut(
            id=l.id,
            action=l.action,
            entity_type=l.entity_type,
            entity_id=l.entity_id,
            actor=l.actor,
            details=l.details,
            created_at=l.created_at.isoformat() if l.created_at else "",
        )
        for l in logs
    ]
