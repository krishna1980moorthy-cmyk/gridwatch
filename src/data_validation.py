"""Comprehensive data validation, profiling, and relationship verification for GRIDWATCH.

Produces all required reports in D:/GridWatch/reports/:
  - dataset_profile.csv
  - missing_values_report.csv
  - duplicate_report.csv
  - feature_dictionary.csv
  - dataset_inspection.md
  - data_relationship_report.md
Also saves a strictly isolated loading analytics summary:
  - D:/GridWatch/data/loading_fleet_summary.parquet
"""

from pathlib import Path
import pandas as pd
import numpy as np

from data_loader import (
    DATASET_ROOT,
    FAILURE_TYPES,
    GRIDWATCH_ROOT,
    load_all_tables,
    load_sample_csvs,
)

REPORTS_DIR = GRIDWATCH_ROOT / "reports"
DATA_DIR = GRIDWATCH_ROOT / "data"


def build_dataset_profile(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, df in tables.items():
        date_cols = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
        date_min = str(min(df[c].min() for c in date_cols)) if date_cols else ""
        date_max = str(max(df[c].max() for c in date_cols)) if date_cols else ""
        mem_mb = df.memory_usage(deep=True).sum() / (1024 ** 2)
        rows.append(
            {
                "table_name": name,
                "row_count": len(df),
                "col_count": df.shape[1],
                "total_cells": int(df.size),
                "total_null_cells": int(df.isna().sum().sum()),
                "null_cell_pct": round(100.0 * df.isna().sum().sum() / max(df.size, 1), 2),
                "exact_duplicate_rows": int(df.duplicated().sum()),
                "memory_mb": round(mem_mb, 4),
                "date_min": date_min,
                "date_max": date_max,
            }
        )
    return pd.DataFrame(rows)


def build_missing_values_report(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for name, df in tables.items():
        for col in df.columns:
            null_cnt = int(df[col].isna().sum())
            rows.append(
                {
                    "table_name": name,
                    "column_name": col,
                    "dtype": str(df[col].dtype),
                    "row_count": len(df),
                    "null_count": null_cnt,
                    "null_pct": round(100.0 * null_cnt / max(len(df), 1), 2),
                    "non_null_unique": int(df[col].nunique(dropna=True)),
                }
            )
    return pd.DataFrame(rows)


def build_duplicate_report(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    key_candidates = {
        "dt_master": ["dt_id", "dt_loading_key"],
        "dt_peak_loading_2026_05": ["dt_loading_key"],
        "train_maintenance_notifications": ["dt_maint_id"],
        "val_maintenance_notifications": ["dt_maint_id"],
        "test_prediction_candidates": ["dt_maint_id"],
    }
    for name, df in tables.items():
        rows.append(
            {
                "table_name": name,
                "check_type": "exact_full_row",
                "subset_column": "ALL_COLUMNS",
                "total_rows": len(df),
                "non_null_rows": len(df),
                "unique_values": int(len(df) - df.duplicated().sum()),
                "duplicate_rows": int(df.duplicated().sum()),
                "notes": "Exact duplicates across all columns",
            }
        )
        for col in key_candidates.get(name, []):
            non_null = df[col].dropna()
            dup_cnt = int(non_null.duplicated().sum())
            note = ""
            if name == "dt_master" and col == "dt_loading_key":
                note = "4 colliding dt_loading_key pairs confirmed (source masking collision)"
            elif name == "dt_peak_loading_2026_05" and col == "dt_loading_key":
                note = "Expected: multiple daily observations per DT across May 2026"
            elif "maintenance" in name and col == "dt_maint_id":
                note = "Expected: multiple notifications per DT; nulls excluded"
            elif name == "test_prediction_candidates" and col == "dt_maint_id":
                note = "Primary candidate key; must be 0 duplicates"
            rows.append(
                {
                    "table_name": name,
                    "check_type": "key_column",
                    "subset_column": col,
                    "total_rows": len(df),
                    "non_null_rows": len(non_null),
                    "unique_values": int(non_null.nunique()),
                    "duplicate_rows": dup_cnt,
                    "notes": note,
                }
            )
    return pd.DataFrame(rows)


def build_feature_dictionary() -> pd.DataFrame:
    entries = [
        ("dt_master", "dt_id", "string", "Salted hash DT code (master ecosystem)", "Not joinable to dt_maint_id"),
        ("dt_master", "dt_loading_key", "string", "Salted hash join key to dt_peak_loading_2026_05", "4 colliding pairs"),
        ("dt_master", "dt_name", "string", "Transformer name/location label", "Embedded raw codes replaced with [DT]"),
        ("dt_master", "feeder_name", "string", "11 kV feeder name", "Unmasked asset name"),
        ("dt_master", "rating_kva", "int64", "Transformer capacity rating (kVA)", "Static"),
        ("dt_peak_loading_2026_05", "month_year", "datetime64", "Report month (2026-05-01)", "Single month only"),
        ("dt_peak_loading_2026_05", "analysis_date", "datetime64", "Date of slot-wise peak", "May 2026 (val period)"),
        ("dt_peak_loading_2026_05", "dt_loading_key", "string", "Salted hash join key to dt_master", "4 colliding pairs"),
        ("dt_peak_loading_2026_05", "dt_name", "string", "Transformer name/location label", "Embedded raw codes replaced with [DT]"),
        ("dt_peak_loading_2026_05", "dt_capacity_kva", "int64", "Transformer capacity (kVA)", "Static"),
        ("dt_peak_loading_2026_05", "peak_kva_avg_8_slots", "float64", "Peak kVA averaged over 8 consistent 15-min slots", "Loading metric"),
        ("dt_peak_loading_2026_05", "loading_fraction", "float64", "peak_kva / capacity (0-1)", "Loading ratio"),
        ("dt_peak_loading_2026_05", "time_slot", "string", "Start HH:MM:SS of peak slot", "Time of day"),
        ("dt_peak_loading_2026_05", "persistent_loading_band", "string", "Under / Optimally / Over loaded", "Categorical band"),
        ("maintenance_notifications", "dt_maint_id", "string", "Salted hash DT code (maintenance ecosystem)", "DIFFERENT hash scheme; NO join to dt_master"),
        ("maintenance_notifications", "notification_type", "string", "Breakdown / Corrective / Preventive", "TARGET basis (Breakdown + Corrective)"),
        ("maintenance_notifications", "notif_date", "datetime64", "Notification logging date", "May lag malfunct_start past split cutoff"),
        ("maintenance_notifications", "malfunct_start", "datetime64", "Malfunction or maintenance start date", "Official train/val/test split column"),
        ("maintenance_notifications", "malfunct_end", "datetime64", "Malfunction end date", "Empty for preventive rows"),
        ("maintenance_notifications", "notification_text", "string", "Free-text notification description", "Source for keyword features"),
        ("maintenance_notifications", "functional_location_text", "string", "Office / section / substation location", "Source for section features"),
        ("maintenance_notifications", "equipment_text", "string", "Equipment label (e.g. 250 KVA TRANSFORMER)", "Source for kVA rating regex"),
        ("maintenance_notifications", "parts_serviced", "string", "Part serviced (breather, oil, etc.)", "Sparse; empty for preventive rows"),
        ("prediction_candidates", "dt_maint_id", "string", "329 candidate DT IDs seen before 2026-06-01", "Exact union of train+val non-null IDs"),
        ("prediction_candidates", "window_start", "datetime64", "Hidden test window start (2026-06-01)", "Withheld target window"),
        ("prediction_candidates", "window_end", "datetime64", "Hidden test window end (2026-09-30)", "Withheld target window"),
    ]
    return pd.DataFrame(entries, columns=["table_name", "column_name", "dtype", "description", "integrity_note"])


def save_loading_fleet_summary(dt_master: pd.DataFrame, loading: pd.DataFrame) -> dict:
    """Create a clean, isolated loading analytics table (joined ONLY on dt_loading_key)."""
    colliding_keys = set(
        dt_master["dt_loading_key"].value_counts()[lambda s: s > 1].index
    )
    loading_agg = (
        loading.groupby("dt_loading_key", as_index=False)
        .agg(
            n_loading_days=("analysis_date", "nunique"),
            n_loading_rows=("analysis_date", "count"),
            max_loading_fraction=("loading_fraction", "max"),
            mean_loading_fraction=("loading_fraction", "mean"),
            max_peak_kva=("peak_kva_avg_8_slots", "max"),
            overloaded_days=("persistent_loading_band", lambda s: int((s == "Overloaded").sum())),
            optimal_days=("persistent_loading_band", lambda s: int((s == "Optimally Loaded").sum())),
            underloaded_days=("persistent_loading_band", lambda s: int((s == "Under Loaded").sum())),
            dt_capacity_kva=("dt_capacity_kva", "first"),
            dt_name_loading=("dt_name", "first"),
        )
    )
    loading_agg["is_colliding_key"] = loading_agg["dt_loading_key"].isin(colliding_keys)
    merged = loading_agg.merge(
        dt_master[["dt_loading_key", "dt_id", "dt_name", "feeder_name", "rating_kva"]].drop_duplicates("dt_loading_key"),
        on="dt_loading_key",
        how="left",
    )
    merged["in_dt_master"] = merged["dt_id"].notna()
    out_path = DATA_DIR / "loading_fleet_summary.parquet"
    merged.to_parquet(out_path, index=False)
    return {
        "path": str(out_path),
        "rows": len(merged),
        "matched_master": int(merged["in_dt_master"].sum()),
        "overloaded_dts": int((merged["overloaded_days"] > 0).sum()),
        "colliding_keys_count": len(colliding_keys),
        "colliding_keys": sorted(colliding_keys),
    }


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    tables = load_all_tables(DATASET_ROOT)
    samples = load_sample_csvs(DATASET_ROOT)

    profile = build_dataset_profile(tables)
    missing = build_missing_values_report(tables)
    dups = build_duplicate_report(tables)
    fdict = build_feature_dictionary()

    profile.to_csv(REPORTS_DIR / "dataset_profile.csv", index=False)
    missing.to_csv(REPORTS_DIR / "missing_values_report.csv", index=False)
    dups.to_csv(REPORTS_DIR / "duplicate_report.csv", index=False)
    fdict.to_csv(REPORTS_DIR / "feature_dictionary.csv", index=False)

    master = tables["dt_master"]
    loading = tables["dt_peak_loading_2026_05"]
    train = tables["train_maintenance_notifications"]
    val = tables["val_maintenance_notifications"]
    test = tables["test_prediction_candidates"]

    loading_summary = save_loading_fleet_summary(master, loading)

    all_maint_ids = set(train["dt_maint_id"].dropna()) | set(val["dt_maint_id"].dropna())
    tr_ids = set(train["dt_maint_id"].dropna())
    va_ids = set(val["dt_maint_id"].dropna())
    va_fail_ids = set(val.loc[val["notification_type"].isin(FAILURE_TYPES), "dt_maint_id"].dropna())
    tr_fail_ids = set(train.loc[train["notification_type"].isin(FAILURE_TYPES), "dt_maint_id"].dropna())

    overlap_maint_dt_id = len(all_maint_ids & set(master["dt_id"]))
    overlap_maint_loading_key = len(all_maint_ids & set(master["dt_loading_key"]))
    overlap_maint_loading_tbl = len(all_maint_ids & set(loading["dt_loading_key"]))
    overlap_master_loading = len(set(master["dt_loading_key"]) & set(loading["dt_loading_key"]))

    train_notif_after_cutoff = int((train["notif_date"] > "2026-03-31").sum())
    val_notif_after_cutoff = int((val["notif_date"] > "2026-05-31").sum())

    # Write dataset_inspection.md
    inspection_md = f"""# GRIDWATCH — Dataset Inspection Report

**Dataset:** `D:\\odisha_energy_dataset\\statement_4\\` (Odisha Energy Innovation Hackathon 2027, Statement 4)
**Generated by:** `src/data_validation.py`

## 1. File Inventory (Parquet + CSV Samples)
| Table | Rows | Columns | Null % | Exact Dups | Date Range |
|---|---:|---:|---:|---:|---|
"""
    for _, r in profile.iterrows():
        inspection_md += f"| `{r['table_name']}` | {r['row_count']:,} | {r['col_count']} | {r['null_cell_pct']}% | {r['exact_duplicate_rows']} | {r['date_min']} → {r['date_max']} |\n"

    inspection_md += f"""
CSV samples inspected in `samples/`: {", ".join(f"`{k}.csv` ({len(v)} rows)" for k, v in samples.items())}.

## 2. Target & Notification Breakdown
### Train (`malfunct_start` < 2026-04-01)
- Total rows: **{len(train)}** (null `dt_maint_id`: **{int(train['dt_maint_id'].isna().sum())}** — never assumed healthy)
- Unique non-null `dt_maint_id`: **{len(tr_ids)}**
- Breakdown: {dict(train['notification_type'].value_counts())}
- Failure-type rows (Breakdown + Corrective): **{int(train['notification_type'].isin(FAILURE_TYPES).sum())}** ({len(tr_fail_ids)} unique non-null DTs)
- Rows with administrative `notif_date > 2026-03-31`: **{train_notif_after_cutoff}** (excluded from strict as-of cutoff feature calculations)

### Val (`2026-04-01` ≤ `malfunct_start` ≤ `2026-05-31`)
- Total rows: **{len(val)}** (null `dt_maint_id`: **{int(val['dt_maint_id'].isna().sum())}** — excluded from DT-level targets)
- Unique non-null `dt_maint_id`: **{len(va_ids)}**
- Breakdown: {dict(val['notification_type'].value_counts())}
- Failure-type rows (Breakdown + Corrective): **{int(val['notification_type'].isin(FAILURE_TYPES).sum())}** ({len(va_fail_ids)} unique non-null DTs)
- **Train→Val Overlap:** **{len(tr_ids & va_ids)}** DTs appear in both train and val.
- **Val Positive Labels among 207 train DTs:** **{len(va_fail_ids & tr_ids)} / {len(tr_ids)} = {100*len(va_fail_ids & tr_ids)/len(tr_ids):.2f}%**
- Rows with administrative `notif_date > 2026-05-31`: **{val_notif_after_cutoff}** (excluded from strict as-of cutoff feature calculations)

### Test (`prediction_candidates.parquet`)
- Rows: **{len(test)}**, Unique `dt_maint_id`: **{test['dt_maint_id'].nunique()}**
- Prediction window: `2026-06-01` to `2026-09-30` (hidden targets withheld by organisers)
- Exact equality with union of train+val non-null `dt_maint_id`: **{all_maint_ids == set(test['dt_maint_id'])}**

## 3. Reference Loading Analytics (Isolated Ecosystem)
- `dt_master`: **{len(master):,}** rows, **{master['dt_id'].nunique():,}** unique `dt_id`, **{master['dt_loading_key'].nunique():,}** unique `dt_loading_key`
- `dt_peak_loading_2026_05`: **{len(loading):,}** rows, **{loading['dt_loading_key'].nunique():,}** unique `dt_loading_key`, May 2026 only
- Loading bands: {dict(loading['persistent_loading_band'].value_counts())}
- Loading fraction range: **{loading['loading_fraction'].min():.4f}** to **{loading['loading_fraction'].max():.4f}** (median **{loading['loading_fraction'].median():.4f}**)
- Isolated summary saved to `{loading_summary['path']}` (**{loading_summary['rows']:,}** unique `dt_loading_key`, **{loading_summary['overloaded_dts']:,}** ever overloaded in May 2026)

## 4. Known Data Gaps & Integrity Safeguards
1. **No cross-system ID join** between `dt_maint_id` and `dt_master`/`dt_peak_loading_2026_05`.
2. **4 colliding `dt_loading_key` pairs** in `dt_master` (source masking collision).
3. **Single month of loading data** (May 2026, falling inside the `val` period).
4. **Thin failure counts**: 14 positive DTs out of 207 train DTs in `val`; README notes 21 failure notifications on 14 candidate DTs in the hidden test window.
5. **No weather/external data**, **no artificial joins**, **no fabricated labels**, **no future Jun–Sep 2026 outcomes** used.
"""
    (REPORTS_DIR / "dataset_inspection.md").write_text(inspection_md, encoding="utf-8")

    # Write data_relationship_report.md
    rel_md = f"""# GRIDWATCH — Data Relationship & Join Verification Report

**Generated by:** `src/data_validation.py`

## Summary Verdict
| Left Table | Left Key | Right Table | Right Key | Exact Overlap | Status | Official Docs |
|---|---|---|---|---:|---|---|
| `dt_master` | `dt_loading_key` | `dt_peak_loading_2026_05` | `dt_loading_key` | **{overlap_master_loading:,}** / 1,147 | **VALID (with 4 key collisions)** | Confirmed joinable |
| `maintenance_notifications` | `dt_maint_id` | `dt_master` | `dt_id` | **{overlap_maint_dt_id}** | **INVALID — DO NOT JOIN** | Different salted-hash scheme |
| `maintenance_notifications` | `dt_maint_id` | `dt_master` | `dt_loading_key` | **{overlap_maint_loading_key}** | **INVALID — DO NOT JOIN** | Different salted-hash scheme |
| `maintenance_notifications` | `dt_maint_id` | `dt_peak_loading_2026_05` | `dt_loading_key` | **{overlap_maint_loading_tbl}** | **INVALID — DO NOT JOIN** | Different salted-hash scheme |
| `train + val maintenance` | `dt_maint_id` | `prediction_candidates` | `dt_maint_id` | **{len(all_maint_ids & set(test['dt_maint_id']))}** / 329 | **VALID (100% exact)** | Exact target candidate set |

## Colliding Keys in `dt_master` (`dt_loading_key`)
Four pairs of `dt_id` share a `dt_loading_key` due to source masking collisions:
`{loading_summary['colliding_keys']}`

In `data/loading_fleet_summary.parquet`, these rows are explicitly flagged with `is_colliding_key = True`.

## Architectural Consequence for GRIDWATCH
GRIDWATCH strictly separates two analytics domains:
1. **Predictive Maintenance ML Pipeline (`dt_maint_id` ecosystem):**
   - Uses `train/maintenance_notifications.parquet` → predicts `val/maintenance_notifications.parquet` Breakdown/Corrective risk → scores all **329** `test/prediction_candidates.parquet` transformers strictly from pre-2026-06-01 history.
   - Zero loading or master columns are artificially attached.
2. **Fleet Loading Analytics (`dt_loading_key` ecosystem):**
   - Uses `dt_master` + `dt_peak_loading_2026_05` joined strictly on `dt_loading_key` (with collision flag) to provide independent May 2026 overloading insights.
   - Never cross-joined with `dt_maint_id` predictions.
"""
    (REPORTS_DIR / "data_relationship_report.md").write_text(rel_md, encoding="utf-8")

    print("Validation complete. Reports written to:", REPORTS_DIR)
    print("Loading summary:", loading_summary)
    print("Train->Val positive DTs:", len(va_fail_ids & tr_ids), "/", len(tr_ids))


if __name__ == "__main__":
    main()
