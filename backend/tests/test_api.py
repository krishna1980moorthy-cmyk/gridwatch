from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import database
from backend.config import settings
from backend.data_service import data_service
from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # Isolate SQLite DB per test session run so production DB stays clean
    db_file = tmp_path / "test_gridwatch.db"
    monkeypatch.setattr(settings, "SQLITE_PATH", db_file)
    database._engine = None
    database._SessionLocal = None
    database.init_db()
    data_service.clear_cache()

    with TestClient(app) as tc:
        yield tc

    database._engine = None
    database._SessionLocal = None


def test_root_and_health(client: TestClient):
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["service"] == "GRIDWATCH API"

    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["sqlite_ready"] is True
    assert isinstance(body["dataset_available"], bool)
    assert "artifacts" in body


def test_overview_real_counts_and_integrity_warnings(client: TestClient):
    r = client.get("/api/overview")
    assert r.status_code == 200
    body = r.json()
    assert body["dataset_available"] is True
    assert body["data_integrity_status"] in ("verified", "limited", "blocked")
    assert any(w["code"] == "MAINT_MASTER_UNJOINABLE" for w in body["data_integrity_warnings"])
    counts = body["counts"]
    assert counts["dt_master_rows"] == 1151
    assert counts["dt_peak_loading_rows"] == 12385
    assert counts["train_maintenance_rows"] == 283
    assert counts["val_maintenance_rows"] == 186
    assert counts["prediction_candidates"] == 329
    assert len(body["maintenance_breakdown"]) > 0


def test_rankings_pagination_search_and_csv_export(client: TestClient):
    r = client.get("/api/rankings?page=1&page_size=10")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 329
    assert len(body["items"]) == 10
    assert body["page"] == 1
    assert body["total_pages"] == 33
    first_id = body["items"][0]["transformer_id"]
    assert body["items"][0]["has_master_join"] is False

    r_search = client.get(f"/api/rankings?search={first_id[:8]}")
    assert r_search.status_code == 200
    assert any(item["transformer_id"] == first_id for item in r_search.json()["items"])

    r_csv = client.get("/api/rankings/export")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers["content-type"]
    lines = [ln for ln in r_csv.text.splitlines() if ln.strip()]
    assert len(lines) == 330  # header + 329 candidates


def test_transformer_profile_and_inspection_audit_log(client: TestClient):
    first_id = client.get("/api/rankings?page=1&page_size=1").json()["items"][0]["transformer_id"]

    r = client.get(f"/api/transformers/{first_id}")
    assert r.status_code == 200
    profile = r.json()
    assert profile["transformer_id"] == first_id
    assert profile["found_in_candidates"] is True
    assert len(profile["missing_data_warnings"]) > 0

    r_missing = client.get("/api/transformers/NON_EXISTENT_ID_999")
    assert r_missing.status_code == 404

    r_post = client.post(
        f"/api/transformers/{first_id}/inspection",
        json={
            "priority": "High",
            "status": "Scheduled",
            "recommended_action": "Visual inspection & oil check",
            "inspector_name": "pytest-operator",
            "notes": "Advisory test record",
        },
    )
    assert r_post.status_code == 201
    created = r_post.json()
    assert created["priority"] == "High"
    assert created["transformer_id"] == first_id

    r_bad = client.post(
        f"/api/transformers/{first_id}/inspection",
        json={"priority": "SuperUrgent"},
    )
    assert r_bad.status_code == 400

    # Verify profile now lists the inspection record
    r_after = client.get(f"/api/transformers/{first_id}")
    assert len(r_after.json()["inspections"]) == 1

    # Verify audit log recorded it
    r_logs = client.get("/api/audit-logs")
    assert r_logs.status_code == 200
    assert any(l["action"] == "INSPECTION_CREATED" and l["entity_id"] == first_id for l in r_logs.json())


def test_analytics_and_model_endpoints(client: TestClient):
    r_an = client.get("/api/analytics")
    assert r_an.status_code == 200
    an = r_an.json()
    assert len(an["event_distribution"]) > 0
    assert len(an["monthly_events"]) > 0
    assert len(an["loading_band_distribution"]) > 0
    assert len(an["risk_histogram"]) == 10
    assert len(an["feature_importance"]) > 0
    assert len(an["pr_curve"]) > 0
    assert len(an["roc_curve"]) > 0

    r_mod = client.get("/api/model")
    assert r_mod.status_code == 200
    mod = r_mod.json()
    assert mod["model_available"] is True
    assert mod["selected_model"] == "LogisticRegression"
    assert mod["feature_count"] == 65
    assert len(mod["algorithm_comparison"]) == 5
    assert mod["hidden_test_status"]["labels_available_locally"] is False
    assert mod["hidden_test_status"]["total_candidates"] == 329


def test_real_ml_scores_and_explanations_wired(client: TestClient):
    ov = client.get("/api/overview").json()
    assert ov["risk_summary"]["scoring_available"] is True
    assert ov["risk_summary"]["high_risk_count"] == 50  # CRITICAL (20) + HIGH (30)
    assert ov["model_summary"]["selected_model"] == "LogisticRegression"
    assert ov["model_summary"]["validation_average_precision"] is not None

    rk = client.get("/api/rankings?page=1&page_size=5").json()
    assert rk["scoring_available"] is True
    top = rk["items"][0]
    assert top["risk_score"] is not None
    assert top["risk_category"] == "CRITICAL"

    prof = client.get(f"/api/transformers/{top['transformer_id']}").json()
    assert prof["explanation"]["available"] is True
    assert prof["explanation"]["source"] == "top_20_explanations.json"
    assert len(prof["explanation"]["features"]) > 0


def test_predict_endpoint_records_audit_log(client: TestClient):
    r = client.post("/api/predict")
    assert r.status_code == 200
    body = r.json()
    assert body["candidate_count"] == 329
    assert body["status"] in ("scored", "no_model_artifact")
    assert len(body["predictions"]) == 329

    logs = client.get("/api/audit-logs").json()
    assert any(l["action"] == "PREDICT_REFRESH" for l in logs)


def test_data_summary_and_upload_validation(client: TestClient):
    r_sum = client.get("/api/data/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["dataset_available"] is True
    assert len(r_sum.json()["tables"]) == 5

    # Valid CSV matching prediction_candidates schema
    valid_csv = b"dt_maint_id,window_start,window_end\nabc123,2026-06-01,2026-09-30\n"
    r_up = client.post(
        "/api/data/upload",
        files={"file": ("candidates_sample.csv", io.BytesIO(valid_csv), "text/csv")},
    )
    assert r_up.status_code == 200
    up = r_up.json()
    assert up["detected_table"] == "prediction_candidates"
    assert up["validation_status"] == "valid"
    assert up["dataset_overwritten"] is False
    assert up["row_count"] == 1

    # Invalid extension rejected
    r_bad = client.post(
        "/api/data/upload",
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert r_bad.status_code == 400
