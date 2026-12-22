from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from backend.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InspectionRecord(Base):
    __tablename__ = "inspection_records"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    transformer_id = Column(String(128), nullable=False, index=True)
    priority = Column(String(32), nullable=False)  # Critical, High, Medium, Low, Deferred
    status = Column(String(32), nullable=False, default="Scheduled")
    recommended_action = Column(String(128), nullable=True)
    inspector_name = Column(String(128), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    action = Column(String(64), nullable=False, index=True)
    entity_type = Column(String(64), nullable=False)
    entity_id = Column(String(128), nullable=True)
    actor = Column(String(128), nullable=False, default="system")
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)


class UploadHistory(Base):
    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    filename = Column(String(256), nullable=False)
    detected_table = Column(String(128), nullable=True)
    row_count = Column(Integer, nullable=False, default=0)
    column_count = Column(Integer, nullable=False, default=0)
    validation_status = Column(String(32), nullable=False)  # valid, warning, invalid
    summary_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow, nullable=False)
