# GRIDWATCH — Final Audit Remediation Report

- **Project path:** `D:\GridWatch`
- **Authoritative audit source:** `D:\GridWatch\reports\FINAL_INDEPENDENT_AUDIT.md`
- **Date:** 2026-12-22
- **Backup directory:** `D:\GridWatch\_backups\audit_remediation\` (all modified files backed up prior to editing)

---

## Summary of Remediations

| # | Audit FAIL Item | Action Taken | Verification |
|---|---|---|---|
| 1 | Probability calibration (`FAIL`) | Ran leakage-safe nested CV calibration experiment (`reports/calibration_audit.json`). Retained the existing reproducible ranking model (`best_model.pkl`, weights unchanged) because nested sigmoid calibration degraded OOF AP (`0.4114 → 0.3352`) given only 14 positives. Explicitly labeled outputs as **uncalibrated risk scores (ranking scores)** in `model_metadata.json`, API `/api/overview`, `/api/model`, and `config.py`. | Verified in `calibration_audit.json`, `model_metadata.json`, and API response checks. |
| 2 | Risk-tier policy mismatch (`FAIL`) | Replaced contradictory score-threshold config (`0.60 / 0.35`) with the single unified **rank-based policy** (`CRITICAL`: 1–20, `HIGH`: 21–50, `MEDIUM`: 51–120, `LOW`: 121–329) matching `src/predict.py` across `backend/config.py`, `backend/schemas.py`, `backend/data_service.py`, `backend/routes/rankings.py`, `models/model_metadata.json`, `frontend/src/types/api.ts`, `frontend/src/lib/format.ts`, `SettingsPage.tsx`, `OverviewPage.tsx`, and `ModelPerformancePage.tsx`. | `risk_thresholds` removed from `/api/overview`, `/api/rankings`, `/api/model`; replaced with `risk_tier_policy` (`policy_type: "rank_based"`). |
| 3 | `RankingPage.tsx` missing `Critical` filter (`FAIL`) | Added `'Critical'` to `RISK_FILTERS` in `frontend/src/pages/RankingPage.tsx:20` (`['All', 'Critical', 'High', 'Medium', 'Low']`). | Verified all 4 filters + `All` and CSV exports match exact rank ranges (`1-20`, `21-50`, `51-120`, `121-329`). |

---

## 1. Calibration Experiment Evidence (Leakage-Safe Outer 5-Fold StratifiedKFold)

- **Dataset:** `n = 207` DTs, `14` positives (`base_rate = 0.0676`).
- **Constant base-rate baseline:** `Brier = 0.0631`, `Log-loss = 0.2475`.
- **Saved artifact:** `D:\GridWatch\reports\calibration_audit.json`

| Model / Variant | CV AP (mean ± std) | OOF AP | OOF ROC-AUC | Brier Score | Log-loss | Mean Pred | Median Pred |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`LR_balanced_raw` *(Retained)*** | **`0.6236 ± 0.3376`** | **`0.4114`** | **`0.8190`** | `0.1147` | `0.3869` | `0.2603` | `0.1564` |
| `LR_unweighted_raw` | `0.6173 ± 0.3389` | `0.3960` | `0.8038` | **`0.0522`** | **`0.1974`** | `0.0712` | `0.0388` |
| `LR_balanced_sigmoid_nested` (3-fold inner) | `0.5817 ± 0.3562` | `0.3352` | `0.7816` | `0.0554` | `0.2077` | `0.0773` | `0.0406` |
| `LR_unweighted_sigmoid_nested` (3-fold inner) | `0.5710 ± 0.3054` | `0.2977` | `0.7554` | `0.0554` | `0.2096` | `0.0776` | `0.0455` |

**Decision:** Retain `LR_balanced_raw` (`models/best_model.pkl` **unchanged**) for maximum ranking quality (AP `0.4114`, ROC-AUC `0.8190`) and explicitly disclose that its scores are **uncalibrated ranking scores, not calibrated failure probabilities**.

---

## 2. Modified & Created Files

### Backed up to `D:\GridWatch\_backups\audit_remediation\`
- `backend/config.py`
- `backend/schemas.py`
- `backend/data_service.py`
- `backend/routes/rankings.py`
- `backend/routes/model.py`
- `models/model_metadata.json`
- `src/predict.py`
- `README.md`
- `frontend/src/types/api.ts`
- `frontend/src/lib/format.ts`
- `frontend/src/pages/RankingPage.tsx`
- `frontend/src/pages/SettingsPage.tsx`
- `frontend/src/pages/OverviewPage.tsx`
- `frontend/src/pages/ModelPerformancePage.tsx`

### Created
- `D:\GridWatch\reports\calibration_audit.json`
- `D:\GridWatch\reports\FINAL_REMEDIATION_REPORT.md`

---

## 3. Verification Results

- **Backend pytest (`backend/tests/test_api.py`):** **8 passed** (no regressions)
- **Frontend build (`tsc -b && vite build`):** **Exit 0** (`2,032` modules transformed in `4.32s`; `dist/index.html` 0.78 kB, CSS 26.18 kB, JS 825.74 kB)
- **Data integrity:** Original dataset at `D:\odisha_energy_dataset\statement_4\` untouched; `models/best_model.pkl` weights untouched; all **329** unique `dt_maint_id` values preserved.
- **Filter & CSV export matrix:** Verified via `TestClient` against live FastAPI routes (`All=329`, `Critical=20`, `High=30`, `Medium=70`, `Low=209`).

---

## 4. Remaining Known Limitations (Not Modified)

1. **Thin positive count (`14 / 207 = 6.76%`):** Fold-to-fold CV AP variance remains high (`±0.3376`).
2. **Zone concentration (`zone_BCDD1_DLT`):** 11/14 positives originate from `BCDD1_DLT` (documented in `FINAL_INDEPENDENT_AUDIT.md`).
3. **Retrospective `notif_date` logging:** 31 pre-cutoff rows had `notif_date >= 2026-04-01`.
4. **Cold-start candidates:** 122/329 candidates only appear in `val` (`Apr–May 2026`).
5. **Unjoinable IDs:** `dt_maint_id` and `dt_loading_key` remain strictly separated.
