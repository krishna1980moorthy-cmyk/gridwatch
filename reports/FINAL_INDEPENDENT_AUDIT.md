# GRIDWATCH — Final Independent Engineering Audit Report

- **Project path:** `D:\GridWatch`
- **Dataset path:** `D:\odisha_energy_dataset\statement_4`
- **Audit date:** 2026-12-22
- **Scope:** End-to-end independent audit of ML pipeline, metric reproducibility, CV & temporal leakage, label construction, candidate ID linkage, `zone_BCDD1_DLT` impact, all 65 features, probability calibration, 329 test predictions, risk-category thresholds, backend/frontend wiring, and CSV exports.
- **Change policy:** No working source code, UI, model artifacts, or hidden-test labels were modified during this audit.

---

## Executive Summary

| # | Audit Area | Status | Headline Finding |
|---|---|---|---|
| 1 | Complete ML pipeline (raw → saved model) | **PASS** | Clean, reproducible `src/` pipeline; `best_model.pkl` matches `train.py` & `feature_engineering.py`. |
| 2 | Independent metric reproduction | **PASS** | Reproduced OOF predictions to `0.00e+00` max abs diff (`CV AP = 0.6236 ± 0.3376`, `OOF AP = 0.4114`, `ROC-AUC = 0.8190`). |
| 3 | CV splitting & temporal leakage | **WARNING** | No transformer-level leakage (`1` row/DT), **but** `GridSearchCV` + OOF use the same 5-fold CV (optimism bias), and 31 train rows have `notif_date >= 2026-04-01` (retrospective logging availability bias). |
| 4 | 207 training examples & 14 positive labels | **PASS** | Exactly 207 unique non-null `dt_maint_id` in `train` (`malfunct_start < 2026-04-01`); 14 of them have Breakdown/Corrective in `val` (`Apr–May 2026`). |
| 5 | 329 candidates vs train/val IDs | **WARNING** | Exact union `train | val` = 329, `0` overlap with `dt_master`/`dt_peak_loading`. **However**, 122 of 329 candidates (37.1%) have zero pre-`2026-04-01` history (cold-start in `val` only), and 11 of 25 `val` failure DTs were excluded from training. |
| 6 | `zone_BCDD1_DLT` geographical/admin leakage | **WARNING** | Not direct target leakage, **but** 11 of 14 positives (78.6%) are in `BCDD1_DLT` (`26.8%` positive rate vs `1.8%` elsewhere). Model relies heavily on it (`coef = +0.7100`); dropping it lowers OOF AP `0.4114 → 0.3377`. |
| 7 | Audit of all 65 features for target leakage | **WARNING** | `malfunct_start`, `malfunct_end`, and `parts_serviced` are properly cutoff-guarded. **Two caveats:** 31 rows have retrospective `notif_date >= 2026-04-01`, and 7 features are constant (`nunique <= 1`) in training. |
| 8 | Logistic Regression probability calibration | **FAIL** | `class_weight="balanced"` inflates OOF mean probability to `0.2603` (**3.85×** the `0.0676` base rate). **Brier = `0.1147`** (worse than constant base rate `0.0631`) and **Log-loss = `0.3869`** (worse than `0.2475`). |
| 9 | 329 test predictions & candidate features | **PASS** | Independently reproduced all 329 scores to `0.00e+00` max abs diff; unique IDs = 329/329, zero NaNs, monotonic descending `[0.0025, 0.9776]`. |
| 10 | Risk-category threshold documentation | **FAIL** | **Contradiction:** `src/predict.py` assigns `risk_tier` by **rank** (`CRITICAL` 1–20, `HIGH` 21–50, `MEDIUM` 51–120, `LOW` 121–329), while `backend/config.py` and `SettingsPage.tsx` document **score thresholds** (`High >= 0.60`, `Medium >= 0.35`, `Low < 0.35`). |
| 11 | Dashboard pages vs backend responses | **FAIL** | All backend endpoints return `200 OK` and `8/8` pytest + `vite build` pass. **One UI bug:** `RankingPage.tsx` filters only `['All', 'High', 'Medium', 'Low']` — omitting **`CRITICAL`**, hiding the top 20 candidates when clicking `High` (which shows 30 rows instead of the Overview's 50). |
| 12 | CSV exports & identifier preservation | **PASS** | `final_predictions.csv`, `ranked_transformers.csv`, `top_20_high_risk.csv`, `top_50_high_risk.csv`, and `/api/rankings/export` preserve all 329 unique `dt_maint_id` values with zero NaNs and correct ordering. |

---

## Detailed Findings

### 1. Complete ML Pipeline (`PASS`)
- **Location:** `D:\GridWatch\src\{data_loader,feature_engineering,train,predict,evaluate,explainability}.py`, `D:\GridWatch\models\best_model.pkl`, `D:\GridWatch\models\model_metadata.json`
- **Evidence:** All modules execute cleanly from raw Parquet files in `D:\odisha_energy_dataset\statement_4\` to `models\best_model.pkl` (`Pipeline: SimpleImputer(median) → StandardScaler → LogisticRegression(C=0.05, class_weight="balanced", max_iter=2000)`).
- **Impact:** End-to-end provenance is intact and reproducible.
- **Recommended correction:** None required.

### 2. Independent Reproduction of Validation Metrics (`PASS`)
- **Location:** `D:\GridWatch\src\train.py:199-242`, `D:\GridWatch\reports\model_comparison.csv`, `D:\GridWatch\data\oof_predictions.parquet`
- **Evidence:**
  - Fold 1 (`n=42, pos=3`): AP = `0.5694`
  - Fold 2 (`n=42, pos=3`): AP = `0.4150`
  - Fold 3 (`n=41, pos=2`): AP = `1.0000`
  - Fold 4 (`n=41, pos=3`): AP = `0.1336`
  - Fold 5 (`n=41, pos=3`): AP = `1.0000`
  - **Reproduced CV AP:** `0.6236 ± 0.3376` (exact match to `model_comparison.csv`)
  - **Reproduced OOF AP:** `0.4114` (exact match; max abs diff vs saved OOF = `0.00e+00`)
  - **Reproduced OOF ROC-AUC:** `0.8190` (exact match)
- **Impact:** Reported metrics are completely genuine and reproducible.
- **Recommended correction:** Report OOF AP (`0.4114`) alongside CV AP (`0.6236 ± 0.3376`) prominently everywhere so stakeholders understand the high fold-to-fold variance (`±0.3376`) caused by having only 2–3 positives per fold.

### 3. CV Splitting & Temporal Leakage Audit (`WARNING`)
- **Location:** `D:\GridWatch\src\train.py:124,199-226`
- **Evidence:**
  - **Transformer-level leakage:** None. Every row in `X_df` is a distinct `dt_maint_id` (`207` rows, `207` unique IDs).
  - **Target window leakage:** None. All `train` rows have `malfunct_start <= 2026-03-26` (0 rows `>= 2026-04-01`); all `val` rows have `2026-04-01 <= malfunct_start <= 2026-05-30` (0 rows `< 2026-04-01` or `>= 2026-06-01`).
  - **Hyperparameter selection optimism:** `GridSearchCV` selects `(C=0.05, class_weight="balanced")` on `cv = StratifiedKFold(5, shuffle=True, random_state=42)` and then evaluates OOF predictions on the **exact same** 5 folds without nested CV or a held-out split.
  - **Retrospective `notif_date` availability bias:** `31` non-null `train` rows have `malfunct_start < 2026-04-01` but `notif_date >= 2026-04-01` (10 logged as late as `2026-07-13` / `2026-07-14`, after the val window ended). Those rows would not have been visible in real time on `2026-04-01`.
- **Impact:** Reported CV/OOF AP is likely somewhat optimistic relative to real-time live scoring with SAP reporting lag.
- **Recommended correction:** Use repeated or nested CV (`RepeatedStratifiedKFold(5, n_repeats=10)`) for hyperparameter selection, and run a sensitivity experiment excluding `notif_date >= 2026-04-01` rows to quantify real-time vs retrospective performance.

### 4. Exact Construction of 207 Training Examples & 14 Positives (`PASS`)
- **Location:** `D:\GridWatch\src\feature_engineering.py:67-93,268-286`
- **Evidence:**
  - `train/maintenance_notifications.parquet`: 283 rows → 42 null `dt_maint_id` dropped → **207 unique non-null `dt_maint_id`** (all `malfunct_start < 2026-04-01`).
  - `val/maintenance_notifications.parquet`: 186 rows → 16 null `dt_maint_id` → 30 non-null failure rows (`Breakdown` or `Corrective`) across 25 unique DTs (+ 2 null-ID failure rows).
  - Intersection of those 25 failure DTs with the 207 `train` DTs = **exactly 14 positive labels** (`14 / 207 = 6.76%`).
- **Impact:** Label construction matches the official failure definition accurately.
- **Recommended correction:** Explicitly document in `README.md` that the other 11 failure DTs in `val` had no pre-`2026-04-01` history and are therefore outside the 207-DT training set.

### 5. Relationship: 329 Candidates vs Train/Val IDs (`WARNING`)
- **Location:** `D:\GridWatch\src\predict.py:42-55`, `D:\GridWatch\data\test_candidate_features.parquet`
- **Evidence:**
  - `len(train_ids) = 207`, `len(val_ids) = 161`, `len(train_ids & val_ids) = 39`.
  - `len(train_ids | val_ids) = 329 == len(prediction_candidates)` (exact set equality: `True`).
  - Overlap with `dt_master.dt_id`: **`0`**. Overlap with `dt_peak_loading.dt_loading_key`: **`0`**.
  - `122` of `329` test candidates (**37.1%**) appeared *only* in `val` (`Apr–May 2026`) and had zero `train` history.
- **Impact:** Valid union check passes with zero cross-system fabrication, but the model's `train→val` evaluation only measured performance on DTs with prior history (`has_history_before_cutoff == 1`), not cold-start DTs.
- **Recommended correction:** Note in the Model Performance page and `README.md` that 122/329 candidates only entered observation during `Apr–May 2026`.

### 6. `zone_BCDD1_DLT` Geographical / Administrative Leakage Check (`WARNING`)
- **Location:** `D:\GridWatch\src\feature_engineering.py:34-45,58-65,260-262`
- **Evidence:**
  - `TOP_ZONE_PREFIXES` matches the top 10 zones strictly in `train` (zero `val`-only zones introduced).
  - Distribution across the 207 training DTs:
    - **`zone_BCDD1_DLT`:** `41` DTs, **`11` positives (`26.8%` positive rate — 78.6% of all 14 positives!)**
    - `zone_BCDD1_PH-2`: `40` DTs, `1` positive (`2.5%`)
    - `zone_BCDD1_SDN`: `13` DTs, `1` positive (`7.7%`)
    - `zone_BCDD1_U9G`: `19` DTs, `1` positive (`5.3%`)
    - Remaining 6 top zones (`UNIT-3`, `UN6`, `UN1`, `U9F`, `BRC`, `UN2`): **`0` positives combined** across `81` DTs.
  - `zone_BCDD1_DLT` has the #1 largest LogisticRegression coefficient (`+0.7100`, 2.4× larger than #2 `is_high_kva_ge_500 = +0.2931`).
  - **Ablation results (same 5-fold CV):**
    - Full 65 features: `CV AP = 0.6236 ± 0.3376`, `OOF AP = 0.4114`, `ROC-AUC = 0.8190`
    - Drop `zone_BCDD1_DLT` only: `CV AP = 0.6058 ± 0.3489`, **`OOF AP = 0.3377` (-0.0737)**, `ROC-AUC = 0.7650` (-0.0540)
    - Drop all `zone_*` features: `CV AP = 0.5995 ± 0.3534`, **`OOF AP = 0.3300` (-0.0814)**, `ROC-AUC = 0.7692` (-0.0498)
  - `zone_BCDD1_DLT` covers `47 / 329` test candidates.
- **Impact:** Not direct target leakage (it is a legitimate operational sub-division prefix), **but** 78.6% of positives concentrated in one zone means the model may be capturing **sub-division reporting/maintenance policy differences** rather than purely physical transformer degradation.
- **Recommended correction:** Report both **with-zone** and **zone-ablated** metrics in `model_metadata.json` / UI documentation, and inspect whether `BCDD1_DLT` failure reporting reflects higher asset stress or stricter SAP logging.

### 7. Audit of All 65 Features for Target Leakage (`WARNING`)
- **Location:** `D:\GridWatch\src\feature_engineering.py:86-265`
- **Evidence:**
  - All 65 features use `malfunct_start < cutoff`.
  - `malfunct_end` and `parts_serviced` are properly masked with `completed_mask = malfunct_end.notna() & (malfunct_end < cutoff)` (1 train row with `malfunct_end >= 2026-04-01` is safely excluded from `repair_days_known` and `part_*`).
  - `global_kva_median` is computed strictly from rows `< cutoff`.
  - **7 constant columns in training (`nunique <= 1`):** `has_history_before_cutoff`, `kw_leak`, `kw_overload`, `kw_fuse`, `kw_breather`, `kw_silica`, `kw_bushing` (carry zero variance/signal).
  - **Retrospective `notif_date` caveat:** 31 pre-cutoff rows had `notif_date >= 2026-04-01` (see Finding #3).
- **Impact:** No direct future target leakage in `malfunct_start`/`malfunct_end`/`parts_serviced`; 7 dead features slightly bloat dimensionality.
- **Recommended correction:** Drop constant features before fitting, and optionally add a `notif_date < cutoff` sensitivity variant.

### 8. Probability Calibration Audit (`FAIL`)
- **Location:** `D:\GridWatch\src\train.py:143-150`, `D:\GridWatch\models\best_model.pkl`
- **Evidence (OOF on `n = 207`, actual base rate = `0.0676`):**
  - **OOF mean predicted probability:** **`0.2603`** (**3.85×** the actual base rate!)
  - **OOF median predicted probability:** **`0.1564`**
  - **OOF Brier score:** **`0.1147`** (vs constant base-rate baseline **`0.0631`** — **82% worse**)
  - **OOF Log-loss:** **`0.3869`** (vs constant base-rate baseline **`0.2475`** — **56% worse**)
  - **Reliability bins:**
    - `[0.00, 0.10)`: `n=64`, mean pred `0.0631`, actual rate `0.0000` (`0/64`)
    - `[0.10, 0.25)`: `n=74`, mean pred `0.1585`, actual rate `0.0541` (`4/74`)
    - `[0.25, 0.50)`: `n=33`, mean pred `0.3685`, actual rate `0.0303` (`1/33`)
    - `[0.50, 0.75)`: `n=20`, mean pred `0.5944`, actual rate `0.1500` (`3/20`)
    - `[0.75, 1.01)`: `n=16`, mean pred **`0.8789`**, actual rate **`0.3750`** (`6/16`)
  - **Test candidate predictions (`n=329`):** mean = `0.2317`, median = `0.1454`.
  - **Comparison — unweighted LogisticRegression (`class_weight=None`):** OOF AP = `0.3960` (-0.0154), ROC-AUC = `0.8038`, mean pred = **`0.0712`**, Brier = **`0.0522`**, Log-loss = **`0.1974`**.
- **Impact:** The scores are **useful for relative ranking** (AP `0.4114`, ROC-AUC `0.8190`), **but MUST NOT be interpreted as true calibrated failure probabilities** (e.g., a score of `0.88` corresponds to roughly ~37.5% observed frequency, not 88%).
- **Recommended correction:** Either apply post-hoc probability calibration (Platt/sigmoid calibration on CV, or prior-odds intercept correction for `class_weight="balanced"`), OR switch UI labels from "Failure Probability" to "Un-calibrated Risk Score (balanced-weight LR)" and disclose the calibration gap explicitly.

### 9. Verification of 329 Test Predictions (`PASS`)
- **Location:** `D:\GridWatch\src\predict.py:42-93`, `D:\GridWatch\submission\final_predictions.csv`
- **Evidence:** Rebuilding candidate features from `train + val` (`malfunct_start < 2026-06-01`) and scoring with `best_model.pkl` reproduced all 329 rows with **`0.00e+00` max abs diff**. Unique `dt_maint_id` = `329/329`, zero NaNs, finite values in `[0.0025, 0.9776]`, strictly monotonic descending.
- **Impact:** Test inference is deterministic, leak-free, and exact.
- **Recommended correction:** None required.

### 10. Risk-Category Threshold Documentation Mismatch (`FAIL`)
- **Location:**
  - `D:\GridWatch\src\predict.py:25-32` (rank-based tiers)
  - `D:\GridWatch\backend\config.py:31-32` (score thresholds `0.60` / `0.35`)
  - `D:\GridWatch\frontend\src\pages\SettingsPage.tsx:25-53` (displays `High >= 0.60`, `Medium 0.35–0.59`, `Low < 0.35`)
- **Evidence:**
  - **Rank-based (`submission/ranked_transformers.csv`):** `CRITICAL = 20` (ranks 1–20), `HIGH = 30` (ranks 21–50), `MEDIUM = 70` (ranks 51–120), `LOW = 209` (ranks 121–329).
  - **Score-threshold-based (`0.60 / 0.35`):** `High = 30`, `Medium = 41`, `Low = 258`.
  - The two policies disagree on `49+` transformers!
- **Impact:** Users reading Settings see a probability-threshold policy that does **not** match the `risk_tier` badges displayed in Overview and Priority Queue.
- **Recommended correction:** Unify on the **rank-based tier policy** (`CRITICAL`: Top 20, `HIGH`: Ranks 21–50, `MEDIUM`: Ranks 51–120, `LOW`: Ranks 121–329) in `backend/config.py`, `/api/model`, and `SettingsPage.tsx` (which is also more honest given the uncalibrated scores from Finding #8).

### 11. Dashboard Pages vs Backend Responses (`FAIL` — Minor Filter Bug)
- **Location:** `D:\GridWatch\frontend\src\pages\RankingPage.tsx:20`, `D:\GridWatch\backend\routes\rankings.py:30-37`
- **Evidence:**
  - `python -m pytest D:\GridWatch\backend\tests\test_api.py -v` → **`8 passed`**.
  - `npm run build` (`tsc -b && vite build`) in `D:\GridWatch\frontend\` → **exit 0** (2,032 modules, 4.71s).
  - **UI filter mismatch:** `RankingPage.tsx:20` defines `const RISK_FILTERS = ['All', 'High', 'Medium', 'Low'];` — missing **`'Critical'`**. Because `backend/routes/rankings.py:35` checks exact case-insensitive equality (`r["risk_category"].lower() == rc`), clicking **`High`** returns only **30** rows (ranks 21–50) and hides the **20 `CRITICAL` transformers**, while Overview displays `high_risk_count = 50` (`CRITICAL` + `HIGH`).
- **Impact:** Users cannot filter directly to the top 20 `CRITICAL` candidates from the Priority Queue filter bar.
- **Recommended correction:** Add `'Critical'` to `RISK_FILTERS` in `RankingPage.tsx` (and make `RiskBadge` / backend filter consistent).

### 12. CSV Exports & Identifier Preservation (`PASS`)
- **Location:** `D:\GridWatch\submission\*.csv`, `D:\GridWatch\backend\routes\rankings.py:86-129`
- **Evidence:**
  - `final_predictions.csv == ranked_transformers.csv` (`True`, 329 rows, 329 unique `dt_maint_id`, 0 NaNs).
  - `top_20_high_risk.csv == final_predictions.csv.head(20)` (`True`).
  - `top_50_high_risk.csv == final_predictions.csv.head(50)` (`True`).
  - `/api/rankings/export` streams valid CSV containing all filtered rows with `transformer_id` preserved intact.
- **Impact:** Export pipeline preserves all candidate IDs and rankings accurately.
- **Recommended correction:** None required.

---

## Priority Remediation Checklist

1. **(High — Truthfulness)** Disclose that `LogisticRegression(class_weight="balanced")` scores are **uncalibrated ranking scores** (or apply prior-odds / sigmoid calibration so Brier beats the `0.0631` base rate).
2. **(High — Consistency)** Update `backend/config.py`, `/api/model`, and `SettingsPage.tsx` to document the **rank-based tier policy** (`CRITICAL` 1–20, `HIGH` 21–50, `MEDIUM` 51–120, `LOW` 121–329) actually used in `submission/ranked_transformers.csv`.
3. **(Medium — UI Bug)** Add `'Critical'` to `RISK_FILTERS` in `frontend/src/pages/RankingPage.tsx:20` so the top 20 transformers are filterable.
4. **(Medium — Rigor)** Add nested/repeated CV and a `notif_date < cutoff` + zone-ablated sensitivity report (`zone_BCDD1_DLT` ablation already verified: OOF AP `0.4114 → 0.3377`).
5. **(Low — Cleanup)** Drop the 7 constant zero-variance features in `feature_engineering.py` before fitting future model versions.
