"""Train and compare predictive maintenance models for GRIDWATCH.

Problem definition (honest & leak-free):
  - Entity: dt_maint_id (maintenance notification ecosystem ONLY; no join to dt_master/loading).
  - Training/validation dataset: 207 unique dt_maint_id observed in train/ (malfunct_start < 2026-04-01).
  - Target y: 1 if that dt_maint_id has a Breakdown or Corrective notification in val/ (Apr-May 2026).
    (14 positive / 207 total = 6.76% positive rate.)
  - Evaluation:
      * Stratified 5-fold CV (for stable comparison given thin positive counts: 14 positives!)
      * Out-of-fold (OOF) AP, PR-AUC, ROC-AUC, Precision@20, Recall@50, F1 (best threshold)
  - Note on optional libraries: xgboost, lightgbm, catboost, shap are not installed in this
    Python 3.13 environment; we train scikit-learn baselines & ensembles and document this clearly.
"""

from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    average_precision_score,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from data_loader import GRIDWATCH_ROOT, load_maintenance
from feature_engineering import (
    build_target_labels,
    build_transformer_features,
    get_feature_columns,
)

warnings.filterwarnings("ignore")

MODELS_DIR = GRIDWATCH_ROOT / "models"
REPORTS_DIR = GRIDWATCH_ROOT / "reports"
DATA_DIR = GRIDWATCH_ROOT / "data"
RANDOM_STATE = 42


def precision_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    k = min(k, len(y_true))
    top_idx = np.argsort(y_score)[::-1][:k]
    return float(np.mean(y_true[top_idx]))


def recall_at_k(y_true: np.ndarray, y_score: np.ndarray, k: int) -> float:
    pos = np.sum(y_true)
    if pos == 0:
        return 0.0
    k = min(k, len(y_true))
    top_idx = np.argsort(y_score)[::-1][:k]
    return float(np.sum(y_true[top_idx]) / pos)


def best_f1_threshold(y_true: np.ndarray, y_score: np.ndarray) -> tuple[float, float]:
    precision, recall, thresholds = precision_recall_curve(y_true, y_score)
    if len(thresholds) == 0:
        return 0.5, 0.0
    f1s = 2 * precision[:-1] * recall[:-1] / np.clip(precision[:-1] + recall[:-1], 1e-12, None)
    idx = int(np.argmax(f1s))
    return float(thresholds[idx]), float(f1s[idx])


def compute_metrics(y_true: np.ndarray, y_score: np.ndarray) -> dict[str, float]:
    ap = float(average_precision_score(y_true, y_score))
    prec, rec, _ = precision_recall_curve(y_true, y_score)
    pr_auc = float(auc(rec, prec))
    try:
        roc_auc = float(roc_auc_score(y_true, y_score))
    except ValueError:
        roc_auc = 0.5
    p20 = precision_at_k(y_true, y_score, 20)
    r50 = recall_at_k(y_true, y_score, 50)
    thr, f1 = best_f1_threshold(y_true, y_score)
    return {
        "average_precision": round(ap, 4),
        "pr_auc": round(pr_auc, 4),
        "roc_auc": round(roc_auc, 4),
        "precision_at_20": round(p20, 4),
        "recall_at_50": round(r50, 4),
        "best_f1": round(f1, 4),
        "best_threshold": round(thr, 4),
    }


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    train_raw = load_maintenance("train")
    val_raw = load_maintenance("val")

    # Build strictly leak-free features as of 2026-04-01 predicting val (Apr-May 2026)
    X_df = build_transformer_features(train_raw, cutoff_date="2026-04-01")
    y_series = build_target_labels(val_raw, X_df["dt_maint_id"].tolist(), "2026-04-01", "2026-05-31")

    feature_cols = get_feature_columns(X_df)
    X = X_df[feature_cols].copy()
    y = y_series.values.astype(int)

    # Persist modeling table for transparency & reproducibility
    modeling_table = X_df.copy()
    modeling_table["target"] = y
    modeling_table.to_parquet(DATA_DIR / "train_val_feature_table.parquet", index=False)

    print(f"Modeling dataset: {X.shape[0]} DTs, {X.shape[1]} features, {int(y.sum())} positives ({100*y.mean():.2f}%)")

    # Check optional boosting libraries
    optional_status = {}
    for pkg in ("xgboost", "lightgbm", "catboost", "shap"):
        try:
            __import__(pkg)
            optional_status[pkg] = "installed"
        except ImportError:
            optional_status[pkg] = "not_installed"

    # Candidate pipelines with modest tuning grids (optimising Average Precision)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)

    model_specs = {
        "DummyClassifier": (
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", DummyClassifier(strategy="prior")),
            ]),
            {},
        ),
        "LogisticRegression": (
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)),
            ]),
            {
                "clf__C": [0.01, 0.05, 0.1, 0.5, 1.0],
                "clf__class_weight": [None, "balanced"],
            },
        ),
        "RandomForest": (
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=-1)),
            ]),
            {
                "clf__n_estimators": [200, 400],
                "clf__max_depth": [3, 5, None],
                "clf__min_samples_leaf": [2, 4],
                "clf__class_weight": ["balanced", "balanced_subsample"],
            },
        ),
        "ExtraTrees": (
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", ExtraTreesClassifier(random_state=RANDOM_STATE, n_jobs=-1)),
            ]),
            {
                "clf__n_estimators": [200, 400],
                "clf__max_depth": [3, 5, None],
                "clf__min_samples_leaf": [2, 4],
                "clf__class_weight": ["balanced", "balanced_subsample"],
            },
        ),
        "HistGradientBoosting": (
            Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("clf", HistGradientBoostingClassifier(random_state=RANDOM_STATE)),
            ]),
            {
                "clf__max_depth": [2, 3, 4],
                "clf__learning_rate": [0.03, 0.05, 0.1],
                "clf__min_samples_leaf": [5, 10, 15],
                "clf__l2_regularization": [0.1, 1.0, 5.0],
            },
        ),
    }

    results = []
    oof_preds: dict[str, np.ndarray] = {}
    fitted_models: dict[str, Pipeline] = {}

    for name, (pipe, grid) in model_specs.items():
        if grid:
            gs = GridSearchCV(
                estimator=pipe,
                param_grid=grid,
                scoring="average_precision",
                cv=cv,
                n_jobs=-1,
                refit=True,
            )
            gs.fit(X, y)
            best_pipe = gs.best_estimator_
            cv_ap_mean = float(gs.best_score_)
            cv_ap_std = float(gs.cv_results_["std_test_score"][gs.best_index_])
            best_params = gs.best_params_
        else:
            fold_aps = []
            for tr_idx, va_idx in cv.split(X, y):
                pipe.fit(X.iloc[tr_idx], y[tr_idx])
                p = pipe.predict_proba(X.iloc[va_idx])[:, 1]
                fold_aps.append(average_precision_score(y[va_idx], p))
            pipe.fit(X, y)
            best_pipe = pipe
            cv_ap_mean = float(np.mean(fold_aps))
            cv_ap_std = float(np.std(fold_aps))
            best_params = {"strategy": "prior"}

        # Strict out-of-fold predictions using the tuned estimator clone
        oof = np.zeros(len(y), dtype=float)
        from sklearn.base import clone
        for tr_idx, va_idx in cv.split(X, y):
            est = clone(best_pipe)
            est.fit(X.iloc[tr_idx], y[tr_idx])
            oof[va_idx] = est.predict_proba(X.iloc[va_idx])[:, 1]

        oof_preds[name] = oof
        fitted_models[name] = best_pipe
        m = compute_metrics(y, oof)
        row = {
            "model": name,
            "cv_ap_mean": round(cv_ap_mean, 4),
            "cv_ap_std": round(cv_ap_std, 4),
            **m,
            "best_params": json.dumps(best_params),
        }
        results.append(row)
        print(
            f"{name:22s} | CV AP: {cv_ap_mean:.4f} ± {cv_ap_std:.4f} | "
            f"OOF AP: {m['average_precision']:.4f} | ROC-AUC: {m['roc_auc']:.4f} | "
            f"P@20: {m['precision_at_20']:.4f} | R@50: {m['recall_at_50']:.4f} | F1: {m['best_f1']:.4f}"
        )

    res_df = pd.DataFrame(results).sort_values("cv_ap_mean", ascending=False).reset_index(drop=True)
    res_df.to_csv(REPORTS_DIR / "model_comparison.csv", index=False)

    # Save OOF predictions for evaluate.py
    oof_df = pd.DataFrame({"dt_maint_id": X_df["dt_maint_id"], "target": y, **oof_preds})
    oof_df.to_parquet(DATA_DIR / "oof_predictions.parquet", index=False)

    # Select best non-dummy model by cv_ap_mean (or overall best if it beats dummy)
    best_row = res_df.iloc[0]
    best_name = str(best_row["model"])
    if best_name == "DummyClassifier" and len(res_df) > 1:
        best_name = str(res_df.iloc[1]["model"])
        best_row = res_df.iloc[1]

    best_pipeline = fitted_models[best_name]

    # Save artifacts
    joblib.dump(best_pipeline, MODELS_DIR / "best_model.pkl")

    # Separate preprocessing pipeline artifact (imputer + scaler if present)
    prep_steps = [(n, s) for n, s in best_pipeline.steps if n != "clf"]
    joblib.dump(Pipeline(prep_steps), MODELS_DIR / "preprocessing_pipeline.pkl")

    (MODELS_DIR / "feature_columns.json").write_text(
        json.dumps(feature_cols, indent=2), encoding="utf-8"
    )

    metadata = {
        "project": "GRIDWATCH — Predictive Maintenance of Distribution Transformers",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "entity_key": "dt_maint_id",
        "data_integrity_note": (
            "Strictly uses maintenance_notifications ecosystem only. "
            "No join to dt_master or dt_peak_loading_2026_05 (different salted-hash scheme)."
        ),
        "optional_libraries_status": optional_status,
        "train_cutoff_date": "2026-04-01",
        "val_window": {"start": "2026-04-01", "end": "2026-05-31"},
        "n_train_dts": int(len(X)),
        "n_val_positives": int(y.sum()),
        "positive_rate": round(float(y.mean()), 4),
        "n_features": int(len(feature_cols)),
        "cv_scheme": "StratifiedKFold(n_splits=5, shuffle=True, random_state=42)",
        "selection_metric": "average_precision",
        "best_model_name": best_name,
        "best_model_metrics": {
            "cv_ap_mean": float(best_row["cv_ap_mean"]),
            "cv_ap_std": float(best_row["cv_ap_std"]),
            "oof_average_precision": float(best_row["average_precision"]),
            "oof_pr_auc": float(best_row["pr_auc"]),
            "oof_roc_auc": float(best_row["roc_auc"]),
            "precision_at_20": float(best_row["precision_at_20"]),
            "recall_at_50": float(best_row["recall_at_50"]),
            "best_f1": float(best_row["best_f1"]),
            "best_threshold": float(best_row["best_threshold"]),
        },
        "best_params": json.loads(str(best_row["best_params"])),
    }
    (MODELS_DIR / "model_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    print(f"\nBest model selected: {best_name} (CV AP={best_row['cv_ap_mean']:.4f}, OOF AP={best_row['average_precision']:.4f})")
    print(f"Saved model artifacts to {MODELS_DIR}")


if __name__ == "__main__":
    main()
