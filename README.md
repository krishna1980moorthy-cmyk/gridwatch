# GRIDWATCH — Predictive Maintenance of Distribution Transformers

> Odisha Energy Innovation Hackathon 2027 · Statement 4

GRIDWATCH is an end-to-end predictive maintenance platform for distribution transformers. It pairs a **strictly leak-free scikit-learn ML pipeline** with a **FastAPI + SQLite backend** and a **React + TypeScript + Vite dashboard** built on verified Statement 4 data—without fabricated joins, invented labels, or hidden-test leakage.

## Architecture

```mermaid
flowchart LR
    subgraph Data["Statement 4 Dataset (Read-Only)"]
        M["dt_master\n(1,151 rows)"]
        L["dt_peak_loading_2026_05\n(12,385 rows)"]
        TR["train/maintenance_notifications\n(283 rows)"]
        VA["val/maintenance_notifications\n(186 rows)"]
        CA["test/prediction_candidates\n(329 dt_maint_id)"]
    end

    subgraph ML["ML Pipeline (src/)"]
        FE["feature_engineering.py\n(65 features, dt_maint_id only)"]
        MOD["train.py / evaluate.py\nLogisticRegression (Best)"]
        EXP["explainability.py\nPermutation + Linear Proxy"]
        OUT["models/ · reports/ · submission/\nfinal_predictions.csv (329 rows)"]
    end

    subgraph API["Backend (backend/)"]
        FA["FastAPI (:8000)\nREST API + CSV Export"]
        DB["SQLite (gridwatch.db)\nInspections · Audit Logs · Uploads"]
    end

    subgraph UI["Frontend (frontend/)"]
        WEB["React + TypeScript + Vite (:5173)\nMaximalist Light Editorial Dashboard"]
    end

    M -- "dt_loading_key (isolated)" --> L
    TR --> FE
    VA --> FE
    CA --> FE
    FE --> MOD --> OUT
    MOD --> EXP --> OUT
    OUT --> FA
    Data --> FA
    FA <--> DB
    FA <-- "/api proxy" --> WEB
```

## Verified Data-Integrity Rules

Per official `README.md` and `DATA_DICTIONARY.md` in `D:\odisha_energy_dataset\statement_4\`:

1. **No join across `dt_maint_id` and `dt_master` / `dt_peak_loading_2026_05`:** Different salted-hash code systems (0 overlapping IDs). GRIDWATCH never fabricates a cross-system join.
2. **Valid join kept isolated:** `dt_master` (1,151 rows, 1,147 unique keys, 4 colliding pairs) joins `dt_peak_loading_2026_05` (12,385 rows, 6,982 unique keys) on `dt_loading_key` (`data/loading_fleet_summary.parquet`).
3. **Single-month loading:** `dt_peak_loading_2026_05` covers May 2026 only (val period).
4. **Hidden test window withheld:** `test/prediction_candidates` lists 329 `dt_maint_id` candidates for `2026-06-01` to `2026-09-30`. All displayed metrics are historical validation metrics (Stratified 5-Fold CV & OOF on pre-`2026-04-01` features, `n=207` DTs, `14` positives).

## Validation Summary (Best Model)

| Model | CV AP (mean ± std) | OOF AP | PR-AUC | ROC-AUC | P@20 | R@50 | Best F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **LogisticRegression** *(Selected)* | **0.6236 ± 0.3376** | **0.4114** | **0.3743** | **0.8190** | 0.3500 | 0.6429 | **0.5455** |
| HistGradientBoosting | 0.6032 ± 0.3543 | 0.2912 | 0.2622 | 0.7234 | 0.4500 | 0.6429 | 0.5333 |
| ExtraTrees | 0.5679 ± 0.3216 | 0.3594 | 0.3218 | 0.7454 | 0.3500 | 0.6429 | 0.4615 |
| RandomForest | 0.5519 ± 0.2678 | 0.3792 | 0.3415 | 0.7672 | 0.3500 | 0.7143 | 0.5000 |
| DummyClassifier | 0.0676 ± 0.0094 | 0.0634 | 0.1273 | 0.4682 | 0.0500 | 0.2143 | 0.1267 |

## Risk-Tier Policy & Score Calibration Disclosure

- **Unified rank-based policy** (identical across `src/predict.py`, FastAPI, Settings, Ranking filters, and CSV exports):
  - **CRITICAL:** Ranks `1–20` (immediate field inspection priority)
  - **HIGH:** Ranks `21–50` (schedule preventive inspection within 7 days)
  - **MEDIUM:** Ranks `51–120` (enhanced monitoring on next cycle)
  - **LOW:** Ranks `121–329` (routine operational cadence)
- **Uncalibrated ranking scores, NOT failure probabilities:** `LogisticRegression(C=0.05, class_weight="balanced")` achieves the best ranking (`CV AP = 0.6236 ± 0.3376`, `OOF AP = 0.4114`, `ROC-AUC = 0.8190`), but its raw scores average `0.2603` vs the `0.0676` base rate (`Brier = 0.1147`, `Log-loss = 0.3869` vs constant baseline `0.0631` / `0.2475`). Nested sigmoid calibration with only 14 positives degraded OOF AP to `0.3352`. See [calibration_audit.json](reports/calibration_audit.json).
- **Cold-start transparency:** 122 of 329 candidates (37.1%) entered observation during `Apr–May 2026` only (zero pre-`2026-04-01` history).
- **Audits:** See [FINAL_INDEPENDENT_AUDIT.md](reports/FINAL_INDEPENDENT_AUDIT.md), [FINAL_REMEDIATION_REPORT.md](reports/FINAL_REMEDIATION_REPORT.md), and [sensitivity_audit.json](reports/sensitivity_audit.json).

## Project Structure

- `src/` — Data loading, validation, feature engineering, training, evaluation, prediction, explainability
- `data/` — Intermediate leak-free Parquet tables (`oof_predictions.parquet`, `loading_fleet_summary.parquet`)
- `models/` — `best_model.pkl`, `preprocessing_pipeline.pkl`, `model_metadata.json`, `feature_columns.json`
- `reports/` — Dataset profiling, relationship report, model comparison, global feature importance, `top_20_explanations.json`
- `plots/` — PR curve, ROC curve, confusion matrix, risk distribution, feature importance
- `submission/` — `final_predictions.csv`, `ranked_transformers.csv`, `top_20_high_risk.csv`, `top_50_high_risk.csv`
- `backend/` — FastAPI + SQLite API (`main.py`, `data_service.py`, `routes/`, `tests/`)
- `frontend/` — React + TypeScript + Vite + Tailwind + Recharts dashboard

## Quick Start (Windows)

```bat
D:\GridWatch\run_gridwatch.bat
```

Or run manually:

```powershell
# Backend (FastAPI + SQLite)
cd D:\GridWatch
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

# Frontend (Vite)
cd D:\GridWatch\frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

- **Frontend:** http://127.0.0.1:5173
- **API Docs (Swagger):** http://127.0.0.1:8000/docs
- **Health Check:** http://127.0.0.1:8000/api/health

## Running Tests

```powershell
cd D:\GridWatch
python -m pytest backend/tests/test_api.py -v
```
