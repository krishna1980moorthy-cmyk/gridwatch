"""Generate ranked risk predictions for ALL 329 test candidates (Jun–Sep 2026).

Strictly leak-free:
  - Uses maintenance_notifications from train/ + val/ with malfunct_start < 2026-06-01.
  - Uses NO hidden Jun–Sep 2026 outcomes.
  - Never joins dt_master or dt_peak_loading_2026_05.
Validates: exact 329 rows, 100% unique dt_maint_id, exact candidate match, zero NaNs,
probabilities in [0, 1], sorted descending by risk_score.
"""

from __future__ import annotations

import json
import joblib
import numpy as np
import pandas as pd

from data_loader import GRIDWATCH_ROOT, load_maintenance, load_prediction_candidates
from feature_engineering import build_transformer_features

MODELS_DIR = GRIDWATCH_ROOT / "models"
SUBMISSION_DIR = GRIDWATCH_ROOT / "submission"
DATA_DIR = GRIDWATCH_ROOT / "data"


def assign_risk_tier(rank: int) -> str:
    if rank <= 20:
        return "CRITICAL"
    if rank <= 50:
        return "HIGH"
    if rank <= 120:
        return "MEDIUM"
    return "LOW"


def main() -> None:
    SUBMISSION_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    train_raw = load_maintenance("train")
    val_raw = load_maintenance("val")
    candidates = load_prediction_candidates()
    history_df = pd.concat([train_raw, val_raw], ignore_index=True)

    feature_cols = json.loads((MODELS_DIR / "feature_columns.json").read_text(encoding="utf-8"))
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    model = joblib.load(MODELS_DIR / "best_model.pkl")

    cand_ids = candidates["dt_maint_id"].tolist()
    feat_df = build_transformer_features(
        history_df=history_df,
        cutoff_date="2026-06-01",
        candidate_ids=cand_ids,
    )
    feat_df.to_parquet(DATA_DIR / "test_candidate_features.parquet", index=False)

    X_test = feat_df[feature_cols].copy()
    risk_scores = np.clip(model.predict_proba(X_test)[:, 1], 0.0, 1.0)

    out = pd.DataFrame(
        {
            "dt_maint_id": feat_df["dt_maint_id"],
            "window_start": candidates["window_start"].dt.strftime("%Y-%m-%d").values,
            "window_end": candidates["window_end"].dt.strftime("%Y-%m-%d").values,
            "risk_score": np.round(risk_scores, 6),
            "predicted_label_at_best_f1": (risk_scores >= meta["best_model_metrics"]["best_threshold"]).astype(int),
            "model_name": meta["best_model_name"],
            "total_notifs_before_jun2026": feat_df["total_notifs"].astype(int),
            "n_failure_before_jun2026": feat_df["n_failure"].astype(int),
            "n_breakdown_before_jun2026": feat_df["n_breakdown"].astype(int),
            "n_preventive_before_jun2026": feat_df["n_preventive"].astype(int),
            "days_since_last_notif": np.round(feat_df["days_since_last_notif"], 1),
            "days_since_last_failure": np.round(feat_df["days_since_last_failure"], 1),
            "kva_rating": np.round(feat_df["kva_rating"], 0).astype(int),
        }
    )

    out = out.sort_values(["risk_score", "n_failure_before_jun2026", "dt_maint_id"], ascending=[False, False, True]).reset_index(drop=True)
    out.insert(0, "rank", np.arange(1, len(out) + 1))
    out["risk_tier"] = out["rank"].map(assign_risk_tier)

    # Strict validation assertions
    assert len(out) == 329, f"Expected 329 rows, got {len(out)}"
    assert out["dt_maint_id"].nunique() == 329, "Duplicate dt_maint_id detected!"
    assert set(out["dt_maint_id"]) == set(cand_ids), "Mismatch vs prediction_candidates.parquet!"
    assert out.isna().sum().sum() == 0, f"NaN values detected:\n{out.isna().sum()}"
    assert (out["risk_score"] >= 0).all() and (out["risk_score"] <= 1).all(), "risk_score out of [0,1]!"
    assert out["risk_score"].is_monotonic_decreasing, "risk_score is not sorted descending!"

    out.to_csv(SUBMISSION_DIR / "final_predictions.csv", index=False)
    out.to_csv(SUBMISSION_DIR / "ranked_transformers.csv", index=False)
    out.head(20).to_csv(SUBMISSION_DIR / "top_20_high_risk.csv", index=False)
    out.head(50).to_csv(SUBMISSION_DIR / "top_50_high_risk.csv", index=False)

    print(f"Predictions generated & validated for {len(out)} candidates.")
    print(f"Risk score range: {out['risk_score'].min():.4f} to {out['risk_score'].max():.4f} (median {out['risk_score'].median():.4f})")
    print("Top 5 high-risk candidates:")
    print(out[["rank", "dt_maint_id", "risk_score", "risk_tier", "n_failure_before_jun2026", "n_breakdown_before_jun2026", "days_since_last_failure", "kva_rating"]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
