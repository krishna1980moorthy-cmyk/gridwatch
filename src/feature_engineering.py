"""Strictly leak-free feature engineering for GRIDWATCH (dt_maint_id ecosystem ONLY).

Never joins dt_master or dt_peak_loading_2026_05 (different salted-hash scheme).
Never uses rows with malfunct_start >= cutoff_date.
Guards malfunct_end and parts_serviced by malfunct_end < cutoff_date to avoid future leakage.
"""

from __future__ import annotations

import re
import numpy as np
import pandas as pd

from data_loader import FAILURE_TYPES, PREVENTIVE_TYPE

TEXT_KEYWORDS: dict[str, str] = {
    "kw_burnt": r"burn|burnt|char|fire",
    "kw_fail": r"fail|failed|failure|trip|tripped|fault|damaged",
    "kw_oil": r"\boil\b|topup|top up",
    "kw_leak": r"leak|leakage|seepage",
    "kw_cable": r"cable|lt cable|ht cable",
    "kw_dss": r"\bdss\b",
    "kw_dtpm": r"\bdtpm\b",
    "kw_overload": r"overload|over load|load|surge",
    "kw_fuse": r"fuse|jumper|drop out|do\b",
    "kw_breather": r"breather",
    "kw_silica": r"silica|gel",
    "kw_replace": r"replace|replacement",
    "kw_maint": r"maint|maintanance|maintenance|service",
    "kw_bushing": r"bushing|stud|coil|winding|earthing|neutral",
}

TOP_ZONE_PREFIXES = (
    "BCDD1_DLT",
    "BCDD1_PH-2",
    "BCDD1_UNIT-3",
    "BCDD1_U9G",
    "BCDD1_UN6",
    "BCDD1_SDN",
    "BCDD1_UN1",
    "BCDD1_U9F",
    "BCDD1_BRC",
    "BCDD1_UN2",
)


def parse_kva_rating(text: object) -> float:
    """Extract numeric kVA rating from equipment_text."""
    if not isinstance(text, str):
        return np.nan
    m = re.search(r"(\d+(?:\.\d+)?)\s*KVA", text.upper())
    if m:
        val = float(m.group(1))
        if 10 <= val <= 5000:
            return val
    return np.nan


def parse_zone_prefix(text: object) -> str:
    """Extract operational zone (first two tokens of functional_location_text)."""
    if not isinstance(text, str) or not text.strip():
        return "UNKNOWN"
    tokens = text.strip().upper().split()
    if len(tokens) >= 2:
        return f"{tokens[0]}_{tokens[1]}"
    return tokens[0]


def build_transformer_features(
    history_df: pd.DataFrame,
    cutoff_date: str | pd.Timestamp,
    candidate_ids: list[str] | pd.Index | None = None,
) -> pd.DataFrame:
    """Build one feature row per dt_maint_id using ONLY events strictly before cutoff_date.

    Parameters
    ----------
    history_df:
        Maintenance notifications dataframe (train, or train+val for final inference).
    cutoff_date:
        Exclusive upper bound on malfunct_start (and malfunct_end for repair/parts fields).
    candidate_ids:
        Optional explicit ordered list of dt_maint_id to include. If None, uses all
        non-null dt_maint_id observed before cutoff_date.
    """
    cutoff = pd.Timestamp(cutoff_date)
    df = history_df.copy()
    df["malfunct_start"] = pd.to_datetime(df["malfunct_start"])
    df["malfunct_end"] = pd.to_datetime(df["malfunct_end"])

    # Strict temporal cutoff & exclude null IDs
    df = df.loc[(df["dt_maint_id"].notna()) & (df["malfunct_start"] < cutoff)].copy()

    if candidate_ids is None:
        ids = sorted(df["dt_maint_id"].unique().tolist())
    else:
        ids = list(dict.fromkeys(candidate_ids))

    # Precompute row-level indicators
    df["is_failure"] = df["notification_type"].isin(FAILURE_TYPES).astype(int)
    df["is_breakdown"] = (df["notification_type"] == "Breakdown Maintenance").astype(int)
    df["is_corrective"] = (df["notification_type"] == "Corrective Maintenance").astype(int)
    df["is_preventive"] = (df["notification_type"] == PREVENTIVE_TYPE).astype(int)
    df["days_ago"] = (cutoff - df["malfunct_start"]).dt.total_seconds() / 86400.0
    df["kva_parsed"] = df["equipment_text"].map(parse_kva_rating)
    df["zone_prefix"] = df["functional_location_text"].map(parse_zone_prefix)

    # Guard malfunct_end and parts_serviced strictly before cutoff
    completed_mask = df["malfunct_end"].notna() & (df["malfunct_end"] < cutoff)
    df["repair_days_known"] = np.where(
        completed_mask,
        (df["malfunct_end"] - df["malfunct_start"]).dt.total_seconds() / 86400.0,
        np.nan,
    )
    df.loc[df["repair_days_known"] < 0, "repair_days_known"] = np.nan

    parts_known = df["parts_serviced"].fillna("").astype(str).str.upper()
    parts_known = parts_known.where(completed_mask, "")
    df["part_transformer"] = parts_known.str.contains("TRANSFORMER$", regex=True).astype(int)
    df["part_oil"] = parts_known.str.contains("OIL", regex=False).astype(int)
    df["part_breather"] = parts_known.str.contains("BREATHER", regex=False).astype(int)
    df["part_silica_gel"] = parts_known.str.contains("SILICA", regex=False).astype(int)
    df["part_relay_or_conservator"] = parts_known.str.contains("BUCHHOLTZ|CONSERVATOR", regex=True).astype(int)

    notif_text = df["notification_text"].fillna("").astype(str).str.lower()
    for kw_col, pattern in TEXT_KEYWORDS.items():
        df[kw_col] = notif_text.str.contains(pattern, regex=True).astype(int)

    grouped = {k: g.sort_values("malfunct_start") for k, g in df.groupby("dt_maint_id")}

    # Determine sensible fallback kVA median strictly from history_df < cutoff
    global_kva_median = float(df["kva_parsed"].median()) if df["kva_parsed"].notna().any() else 250.0
    max_horizon_days = float(df["days_ago"].max()) if len(df) else 365.0

    rows = []
    for dt_id in ids:
        g = grouped.get(dt_id)
        rec: dict[str, object] = {"dt_maint_id": dt_id}
        if g is None or len(g) == 0:
            rec["has_history_before_cutoff"] = 0
            rec["total_notifs"] = 0
            rec["n_failure"] = 0
            rec["n_breakdown"] = 0
            rec["n_corrective"] = 0
            rec["n_preventive"] = 0
            rec["failure_ratio"] = 0.0
            rec["breakdown_ratio"] = 0.0
            rec["preventive_ratio"] = 0.0
            rec["has_failure_history"] = 0
            rec["has_breakdown_history"] = 0
            rec["has_preventive_history"] = 0
            rec["days_since_last_notif"] = max_horizon_days + 30.0
            rec["days_since_first_notif"] = max_horizon_days + 30.0
            rec["active_span_days"] = 0.0
            rec["days_since_last_failure"] = max_horizon_days + 30.0
            rec["days_since_last_breakdown"] = max_horizon_days + 30.0
            rec["days_since_last_preventive"] = max_horizon_days + 30.0
            rec["notif_rate_per_30d"] = 0.0
            rec["failure_rate_per_30d"] = 0.0
            rec["notifs_last_30d"] = 0
            rec["notifs_last_60d"] = 0
            rec["notifs_last_90d"] = 0
            rec["failures_last_30d"] = 0
            rec["failures_last_60d"] = 0
            rec["failures_last_90d"] = 0
            rec["preventive_last_90d"] = 0
            rec["n_repeat_events"] = 0
            rec["mean_gap_days"] = max_horizon_days + 30.0
            rec["min_gap_days"] = max_horizon_days + 30.0
            rec["n_completed_repairs"] = 0
            rec["mean_repair_days"] = 0.0
            rec["max_repair_days"] = 0.0
            rec["kva_rating"] = global_kva_median
            rec["is_high_kva_ge_500"] = 0
            rec["is_low_kva_le_100"] = 0
            for kw_col in TEXT_KEYWORDS:
                rec[kw_col] = 0
            for pcol in ("part_transformer", "part_oil", "part_breather", "part_silica_gel", "part_relay_or_conservator"):
                rec[pcol] = 0
            for z in TOP_ZONE_PREFIXES:
                rec[f"zone_{z}"] = 0
            rows.append(rec)
            continue

        total = len(g)
        n_fail = int(g["is_failure"].sum())
        n_bk = int(g["is_breakdown"].sum())
        n_corr = int(g["is_corrective"].sum())
        n_prev = int(g["is_preventive"].sum())

        first_dt = g["malfunct_start"].min()
        last_dt = g["malfunct_start"].max()
        days_since_last = float((cutoff - last_dt).total_seconds() / 86400.0)
        days_since_first = float((cutoff - first_dt).total_seconds() / 86400.0)
        active_span = float((last_dt - first_dt).total_seconds() / 86400.0)

        g_fail = g[g["is_failure"] == 1]
        g_bk = g[g["is_breakdown"] == 1]
        g_prev = g[g["is_preventive"] == 1]

        days_since_fail = float((cutoff - g_fail["malfunct_start"].max()).total_seconds() / 86400.0) if len(g_fail) else max_horizon_days + 30.0
        days_since_bk = float((cutoff - g_bk["malfunct_start"].max()).total_seconds() / 86400.0) if len(g_bk) else max_horizon_days + 30.0
        days_since_prev = float((cutoff - g_prev["malfunct_start"].max()).total_seconds() / 86400.0) if len(g_prev) else max_horizon_days + 30.0

        # Inter-event gaps
        if total >= 2:
            gaps = g["malfunct_start"].diff().dt.total_seconds().dropna() / 86400.0
            mean_gap = float(gaps.mean())
            min_gap = float(gaps.min())
        else:
            mean_gap = max_horizon_days + 30.0
            min_gap = max_horizon_days + 30.0

        denom_months = max(days_since_first / 30.0, 1.0)
        repairs = g["repair_days_known"].dropna()
        kva_vals = g["kva_parsed"].dropna()
        kva_rating = float(kva_vals.iloc[-1]) if len(kva_vals) else global_kva_median

        rec["has_history_before_cutoff"] = 1
        rec["total_notifs"] = total
        rec["n_failure"] = n_fail
        rec["n_breakdown"] = n_bk
        rec["n_corrective"] = n_corr
        rec["n_preventive"] = n_prev
        rec["failure_ratio"] = n_fail / total
        rec["breakdown_ratio"] = n_bk / total
        rec["preventive_ratio"] = n_prev / total
        rec["has_failure_history"] = int(n_fail > 0)
        rec["has_breakdown_history"] = int(n_bk > 0)
        rec["has_preventive_history"] = int(n_prev > 0)
        rec["days_since_last_notif"] = days_since_last
        rec["days_since_first_notif"] = days_since_first
        rec["active_span_days"] = active_span
        rec["days_since_last_failure"] = days_since_fail
        rec["days_since_last_breakdown"] = days_since_bk
        rec["days_since_last_preventive"] = days_since_prev
        rec["notif_rate_per_30d"] = total / denom_months
        rec["failure_rate_per_30d"] = n_fail / denom_months
        rec["notifs_last_30d"] = int((g["days_ago"] <= 30).sum())
        rec["notifs_last_60d"] = int((g["days_ago"] <= 60).sum())
        rec["notifs_last_90d"] = int((g["days_ago"] <= 90).sum())
        rec["failures_last_30d"] = int(((g["days_ago"] <= 30) & (g["is_failure"] == 1)).sum())
        rec["failures_last_60d"] = int(((g["days_ago"] <= 60) & (g["is_failure"] == 1)).sum())
        rec["failures_last_90d"] = int(((g["days_ago"] <= 90) & (g["is_failure"] == 1)).sum())
        rec["preventive_last_90d"] = int(((g["days_ago"] <= 90) & (g["is_preventive"] == 1)).sum())
        rec["n_repeat_events"] = int(total - 1)
        rec["mean_gap_days"] = mean_gap
        rec["min_gap_days"] = min_gap
        rec["n_completed_repairs"] = int(len(repairs))
        rec["mean_repair_days"] = float(repairs.mean()) if len(repairs) else 0.0
        rec["max_repair_days"] = float(repairs.max()) if len(repairs) else 0.0
        rec["kva_rating"] = kva_rating
        rec["is_high_kva_ge_500"] = int(kva_rating >= 500)
        rec["is_low_kva_le_100"] = int(kva_rating <= 100)

        for kw_col in TEXT_KEYWORDS:
            rec[kw_col] = int(g[kw_col].sum())

        for pcol in ("part_transformer", "part_oil", "part_breather", "part_silica_gel", "part_relay_or_conservator"):
            rec[pcol] = int(g[pcol].sum())

        zones_seen = set(g["zone_prefix"].dropna().tolist())
        for z in TOP_ZONE_PREFIXES:
            rec[f"zone_{z}"] = int(z in zones_seen)

        rows.append(rec)

    feat_df = pd.DataFrame(rows)
    return feat_df


def build_target_labels(
    future_df: pd.DataFrame,
    dt_ids: list[str] | pd.Index,
    window_start: str | pd.Timestamp,
    window_end: str | pd.Timestamp,
) -> pd.Series:
    """Create binary target: 1 if dt_maint_id has Breakdown or Corrective in [window_start, window_end]."""
    ws = pd.Timestamp(window_start)
    we = pd.Timestamp(window_end)
    df = future_df.copy()
    df["malfunct_start"] = pd.to_datetime(df["malfunct_start"])
    mask = (
        df["dt_maint_id"].notna()
        & (df["malfunct_start"] >= ws)
        & (df["malfunct_start"] <= we)
        & (df["notification_type"].isin(FAILURE_TYPES))
    )
    pos_ids = set(df.loc[mask, "dt_maint_id"].unique().tolist())
    return pd.Series([int(dt_id in pos_ids) for dt_id in dt_ids], index=dt_ids, name="target")


def get_feature_columns(df: pd.DataFrame) -> list[str]:
    """Return ordered list of numeric model feature columns."""
    return [c for c in df.columns if c not in {"dt_maint_id", "target"}]
