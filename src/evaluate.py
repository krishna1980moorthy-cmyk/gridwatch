"""Generate evaluation curves & confusion matrix plots for GRIDWATCH."""

from __future__ import annotations

import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from data_loader import GRIDWATCH_ROOT

DATA_DIR = GRIDWATCH_ROOT / "data"
MODELS_DIR = GRIDWATCH_ROOT / "models"
PLOTS_DIR = GRIDWATCH_ROOT / "plots"
SUBMISSION_DIR = GRIDWATCH_ROOT / "submission"


def main() -> None:
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)
    oof = pd.read_parquet(DATA_DIR / "oof_predictions.parquet")
    meta = json.loads((MODELS_DIR / "model_metadata.json").read_text(encoding="utf-8"))
    best_name = meta["best_model_name"]
    best_thr = meta["best_model_metrics"]["best_threshold"]

    y = oof["target"].values.astype(int)
    model_cols = [c for c in oof.columns if c not in {"dt_maint_id", "target"}]

    # 1. Precision-Recall Curve
    fig, ax = plt.subplots(figsize=(8, 6))
    for col in model_cols:
        p, r, _ = precision_recall_curve(y, oof[col].values)
        ap = average_precision_score(y, oof[col].values)
        lw = 2.6 if col == best_name else 1.5
        alpha = 1.0 if col == best_name else 0.75
        ax.plot(r, p, label=f"{col} (AP={ap:.3f})", linewidth=lw, alpha=alpha)
    ax.axhline(y.mean(), linestyle="--", color="gray", alpha=0.7, label=f"Baseline ({y.mean():.3f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("GRIDWATCH — Out-of-Fold Precision-Recall Curves (n=207 DTs, 14 positives)")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "pr_curve.png", dpi=150)
    plt.close(fig)

    # 2. ROC Curve
    fig, ax = plt.subplots(figsize=(8, 6))
    for col in model_cols:
        fpr, tpr, _ = roc_curve(y, oof[col].values)
        auc_val = roc_auc_score(y, oof[col].values)
        lw = 2.6 if col == best_name else 1.5
        alpha = 1.0 if col == best_name else 0.75
        ax.plot(fpr, tpr, label=f"{col} (AUC={auc_val:.3f})", linewidth=lw, alpha=alpha)
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", alpha=0.7, label="Random (0.500)")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("GRIDWATCH — Out-of-Fold ROC Curves (n=207 DTs, 14 positives)")
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "roc_curve.png", dpi=150)
    plt.close(fig)

    # 3. Confusion Matrix for Best Model (at best F1 threshold)
    y_pred = (oof[best_name].values >= best_thr).astype(int)
    cm = confusion_matrix(y, y_pred)
    fig, ax = plt.subplots(figsize=(6, 5))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=["No Failure", "Failure"])
    disp.plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(f"GRIDWATCH — {best_name} Confusion Matrix\n(OOF, threshold={best_thr:.3f})")
    fig.tight_layout()
    fig.savefig(PLOTS_DIR / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    # 4. Risk distribution for 329 test candidates (if predictions exist)
    preds_path = SUBMISSION_DIR / "final_predictions.csv"
    if preds_path.exists():
        preds = pd.read_csv(preds_path)
        fig, ax = plt.subplots(figsize=(8, 5))
        ax.hist(preds["risk_score"], bins=25, color="#0f766e", edgecolor="white", alpha=0.9)
        ax.axvline(preds.iloc[19]["risk_score"], color="#dc2626", linestyle="--", label="Top 20 cutoff")
        ax.axvline(preds.iloc[49]["risk_score"], color="#f59e0b", linestyle="--", label="Top 50 cutoff")
        ax.set_xlabel("Predicted Failure Risk Score (Jun–Sep 2026)")
        ax.set_ylabel("Number of Candidate Transformers")
        ax.set_title("GRIDWATCH — Predicted Risk Score Distribution (329 Candidates)")
        ax.legend()
        ax.grid(alpha=0.25)
        fig.tight_layout()
        fig.savefig(PLOTS_DIR / "risk_distribution.png", dpi=150)
        plt.close(fig)

    print(f"Evaluation plots saved to {PLOTS_DIR}")


if __name__ == "__main__":
    main()
