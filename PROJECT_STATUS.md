# GRIDWATCH — Project Status

Last updated: 2026-12-22

## Component Status

| Component | Status | Notes |
|---|---|---|
| Data inspection & relationship audit | DONE | Verified zero overlap between `dt_maint_id` and `dt_master`; isolated `dt_loading_key` join (`1,029` overlap, `4` colliding pairs flagged) |
| ML pipeline & explainability | DONE | 5 sklearn models compared (`LogisticRegression` best: CV AP `0.6236 ± 0.3376`, OOF AP `0.4114`, ROC-AUC `0.8190`) |
| 329-candidate submissions | DONE | `final_predictions.csv`, `ranked_transformers.csv`, `top_20_high_risk.csv`, `top_50_high_risk.csv` (329 unique `dt_maint_id`, 0 NaNs, rank-based tiers) |
| Calibration & sensitivity audits | DONE | `reports/calibration_audit.json`, `reports/sensitivity_audit.json`, uncalibrated risk score disclosure applied consistently |
| FastAPI + SQLite backend | DONE | All 12 endpoints wired to real artifacts & unified `risk_tier_policy`; `pytest` 8/8 passing |
| React + TypeScript + Vite frontend | DONE | Maximalist light-mode UI, 8 numbered pages, `Critical`/`High`/`Medium`/`Low` filters fixed, `tsc -b && vite build` exit 0 |
| Independent audit & remediation | DONE | `reports/FINAL_INDEPENDENT_AUDIT.md`, `reports/FINAL_REMEDIATION_REPORT.md`, backups in `_backups/audit_remediation/` |
| Launcher & docs | DONE | `README.md` (with Mermaid diagram & calibration disclosure), `.env.example`, `run_gridwatch.bat` |

## Key Backend Endpoints

- `GET /api/health`
- `GET /api/overview`
- `GET /api/rankings` & `GET /api/rankings/export`
- `GET /api/transformers/{transformer_id}` & `POST /api/transformers/{transformer_id}/inspection`
- `GET /api/analytics`
- `GET /api/model`
- `POST /api/predict`
- `GET /api/data/summary` & `POST /api/data/upload`
- `GET /api/audit-logs`

## Known Limitations (Honest Disclosure)

- `dt_maint_id` cannot join to `dt_master` or `dt_peak_loading_2026_05` (different salted hash schemes).
- `dt_peak_loading_2026_05` covers May 2026 only and contains 4 colliding `dt_loading_key` pairs.
- Hidden Jun–Sep 2026 test targets are withheld by organisers; only historical validation metrics are displayed.
- Only `14` positive failure examples in the `207`-DT training set (`6.76%`), with `11/14` from `zone_BCDD1_DLT`.
- Outputs are **uncalibrated risk scores (ranking scores)**, not calibrated failure probabilities.
- `122/329` candidates (37.1%) are cold-start DTs seen only during `Apr–May 2026`.
- `31` pre-cutoff train rows have retrospective `notif_date >= 2026-04-01`.
- `xgboost`, `lightgbm`, `catboost`, and `shap` are not installed in this Python 3.13 environment; permutation importance and standardized linear contribution proxies are used and labeled explicitly.
