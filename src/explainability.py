"""Explainability for GRIDWATCH (global permutation importance + top-20 local drivers).

NOTE: SHAP is not installed in this Python 3.13 environment. We compute exact
scikit-learn Permutation Importance (Average Precision scoring) for global
feature importance and linear/standardized feature contributions (or model-derived
deviation-weighted importance) for the top 20 high-risk candidates.
"""

from __future__ import annotations

import json
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

from data_loader import GRIDWATCH_ROOT

DATA_DIR = GRIDWATCH_ROOT / "data"
MODELS_DIR = GRIDWATCH_ROOT / "models"
REPORTS_DIR = GRIDWATCH_ROOT / "reports"
PLOTS_DIR = GRIDWATCH_ROOT / "plots"
SUBMISSION_DIR = GRIDWATCH_ROOT / "submission"


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)

    train_val = pd.read_parquet(DATA_DIR / "train_val_feature_table.parquet")
    test_feat = pd.read_parquet(DATA_DIR / "test_candidate_features.parquet")
    top20 = pd.read_csv(SUBMISSION_DIR / "top_20_high_risk.csv")
    feature_cols = json.loads((MODELS_DIR / "feature_columns.json").read_text(encoding="utf-8"))
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    model = joblib.load(MODELS_DIR / "best_model.pkl")

    X = train_val[feature_cols]
    y = train_val["target"].values.astype(int)

    # Global permutation importance optimising Average Precision
    perm = permutation_importance(
        model, X, y, scoring="average_precision", n_repeats=20, random_state=42, n_jobs=-1
    )
    imp_df = pd.DataFrame(
        {
            "feature": feature_cols,
            "importance_mean": perm.importances_mean,
            "importance_std": perm.importances_std,
        }
    ).sort_values("importance_mean", ascending=False).reset_index(drop=True)

    # Also capture intrinsic coefficient / feature_importances_ when available
    clf = model.named_steps["clf"]
    if hasattr(clf, "coef_"):
        imp_df["intrinsic_weight"] = imp_df["feature"].map(
            dict(zip(feature_cols, clf.coef_[0]))
        )
        method_note = "Permutation importance (AP) + LogisticRegression standardized coefficients (SHAP not installed)."
    elif hasattr(clf, "feature_importances_"):
        imp_df["intrinsic_weight"] = imp_df["feature"].map(
            dict(zip(feature_cols, clf.feature_importances_))
        )
        method_note = "Permutation importance (AP) + tree feature_importances_ (SHAP not installed)."
    else:
        imp_df["intrinsic_weight"] = 0.0
        method_note = "Permutation importance (AP) (SHAP not installed)."

    imp_df.to_csv(REPORTS_DIR / "global_feature_importance.csv", index=False)

    # Plot top 15 features
    top_f = imp_df.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6))
    ax.barh(top_f["feature"], top_f["importance_mean"], xerr=top_f["importance_std"], color="#0f766e", alpha=0.9)
    ax.axvline(0, color="gray", linestyle="--", linewidth=1)
    ax.set_xlabel("Mean Decrease in Average Precision (Permutation Importance)")
    ax.set_title(f"GRIDWATCH — Top 15 Global Features ({meta['best_model_name']})")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "feature_importance.png", dpi=150)
    plt.close(fig)

    # Local driver explanations for top 20 high-risk candidates
    X_test_idx = test_feat.set_index("dt_maint_id")
    means = X.mean()
    stds = X.std().replace(0, 1.0)
    weights = imp_df.set_index("feature")["intrinsic_weight"].fillna(0.0)

    explanations = []
    for _, row in top20.iterrows():
        dt_id = row["dt_maint_id"]
        fv = X_test_idx.loc[dt_id, feature_cols]
        z = (fv - means) / stds
        if hasattr(clf, "coef_"):
            contrib = z * weights.reindex(feature_cols).fillna(0.0)
        else:
            contrib = z.abs() * weights.reindex(feature_cols).fillna(0.0) * np.sign(z.replace(0, 1))
        top_drivers = contrib.reindex(contrib.abs().sort_values(ascending=False).index).head(5)
        explanations.append(
            {
                "rank": int(row["rank"]),
                "dt_maint_id": dt_id,
                "risk_score": float(row["risk_score"]),
                "risk_tier": str(row["risk_tier"]),
                "top_drivers": [
                    {
                        "feature": feat,
                        "value": round(float(fv[feat]), 4),
                        "cohort_mean": round(float(means[feat]), 4),
                        "contribution_proxy": round(float(val), 4),
                    }
                    for feat, val in top_drivers.items()
                ],
            }
        )

    out_json = {
        "model_name": meta["best_model_name"],
        "shap_installed": False,
        "method_note": method_note,
        "top_20_explanations": explanations,
    }
    (REPORTS_DIR / "top_20_explanations.json").write_text(
        json.dumps(out_json, indent=2), encoding="utf-8"
    )
    print(f"Explainability saved: {REPORTS_DIR / 'global_feature_importance.csv'} & top_20_explanations.json")
    print("Top 5 global features:")
    print(imp_df.head(5)[["feature", "importance_mean", "intrinsic_weight"]].to_string(index=False))


if __name__ == "__main__":
    main()
