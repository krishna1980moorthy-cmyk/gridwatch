from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from backend.config import settings


def _clean_val(val: Any) -> Any:
    """Convert numpy/pandas scalars and NaN/NaT to JSON-safe Python values."""
    if val is None:
        return None
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return None
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(val, pd.Timestamp):
        return val.strftime("%Y-%m-%d")
    if hasattr(val, "item"):
        try:
            return val.item()
        except Exception:
            pass
    if hasattr(val, "isoformat"):
        try:
            return val.isoformat()
        except Exception:
            pass
    return val


def _safe_float(val: Any) -> Optional[float]:
    v = _clean_val(val)
    if v is None:
        return None
    try:
        f = float(v)
        return None if (math.isnan(f) or math.isinf(f)) else f
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> Optional[int]:
    v = _clean_val(val)
    if v is None:
        return None
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def _read_parquet_safe(path: Path) -> Optional[pd.DataFrame]:
    if not path.exists():
        return None
    try:
        if path.is_dir():
            files = sorted(path.glob("*.parquet"))
            if not files:
                return None
            return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
        return pd.read_parquet(path)
    except Exception:
        return None


def _read_csv_safe(path: Path) -> Optional[pd.DataFrame]:
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception:
        return None


def _read_json_safe(path: Path) -> Optional[Any]:
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def classify_risk_by_rank(rank: Optional[int]) -> Optional[str]:
    if rank is None:
        return None
    if rank <= settings.RISK_CRITICAL_MAX_RANK:
        return "CRITICAL"
    if rank <= settings.RISK_HIGH_MAX_RANK:
        return "HIGH"
    if rank <= settings.RISK_MEDIUM_MAX_RANK:
        return "MEDIUM"
    return "LOW"


class GridWatchDataService:
    """Read-only loader over the Statement 4 dataset and ML artifacts."""

    def __init__(self) -> None:
        self._raw_cache: Dict[str, Optional[pd.DataFrame]] = {}
        self._dataset_loaded = False

    def clear_cache(self) -> None:
        self._raw_cache.clear()
        self._dataset_loaded = False

    def _dataset_file(self, *parts: str) -> Path:
        return settings.DATASET_DIR.joinpath(*parts)

    def dataset_available(self) -> bool:
        return settings.DATASET_DIR.exists() and (
            self._dataset_file("reference", "dt_master").exists()
            or self._dataset_file("test", "prediction_candidates").exists()
            or self._dataset_file("reference", "dt_master.parquet").exists()
        )

    def load_table(self, name: str) -> Optional[pd.DataFrame]:
        if name in self._raw_cache:
            return self._raw_cache[name]

        candidates_map: Dict[str, List[Path]] = {
            "dt_master": [
                self._dataset_file("reference", "dt_master"),
                self._dataset_file("reference", "dt_master.parquet"),
                self._dataset_file("samples", "dt_master.csv"),
            ],
            "dt_peak_loading": [
                self._dataset_file("reference", "dt_peak_loading_2026_05"),
                self._dataset_file("reference", "dt_peak_loading_2026_05.parquet"),
            ],
            "train_maint": [
                self._dataset_file("train", "maintenance_notifications"),
                self._dataset_file("train", "maintenance_notifications.parquet"),
            ],
            "val_maint": [
                self._dataset_file("val", "maintenance_notifications"),
                self._dataset_file("val", "maintenance_notifications.parquet"),
            ],
            "candidates": [
                self._dataset_file("test", "prediction_candidates"),
                self._dataset_file("test", "prediction_candidates.parquet"),
            ],
        }

        df: Optional[pd.DataFrame] = None
        for p in candidates_map.get(name, []):
            if p.suffix.lower() == ".csv":
                df = _read_csv_safe(p)
            else:
                df = _read_parquet_safe(p)
            if df is not None:
                break

        self._raw_cache[name] = df
        return df

    def artifacts_status(self) -> Dict[str, bool]:
        return {
            "best_model": (settings.MODELS_DIR / "best_model.pkl").exists(),
            "model_metadata": (settings.MODELS_DIR / "model_metadata.json").exists(),
            "feature_columns": (settings.MODELS_DIR / "feature_columns.json").exists(),
            "preprocessing_pipeline": (
                settings.MODELS_DIR / "preprocessing_pipeline.pkl"
            ).exists(),
            "ranked_transformers": (
                settings.SUBMISSION_DIR / "ranked_transformers.csv"
            ).exists(),
            "final_predictions": (
                settings.SUBMISSION_DIR / "final_predictions.csv"
            ).exists(),
            "top_20_high_risk": (
                settings.SUBMISSION_DIR / "top_20_high_risk.csv"
            ).exists(),
            "top_50_high_risk": (
                settings.SUBMISSION_DIR / "top_50_high_risk.csv"
            ).exists(),
            "dataset_profile": (settings.REPORTS_DIR / "dataset_profile.csv").exists(),
            "missing_values_report": (
                settings.REPORTS_DIR / "missing_values_report.csv"
            ).exists(),
            "duplicate_report": (settings.REPORTS_DIR / "duplicate_report.csv").exists(),
            "feature_dictionary": (
                settings.REPORTS_DIR / "feature_dictionary.csv"
            ).exists(),
            "dataset_inspection_md": (
                settings.REPORTS_DIR / "dataset_inspection.md"
            ).exists(),
            "data_relationship_report_md": (
                settings.REPORTS_DIR / "data_relationship_report.md"
            ).exists(),
            "model_comparison": self._find_model_comparison_path() is not None,
            "feature_importance": self._find_feature_importance_path() is not None,
            "shap_explanations": self._find_shap_path() is not None,
            "validation_curves": self._find_curves_path() is not None,
        }

    def _find_first_existing(self, paths: List[Path]) -> Optional[Path]:
        for p in paths:
            if p.exists():
                return p
        return None

    def _find_model_comparison_path(self) -> Optional[Path]:
        return self._find_first_existing(
            [
                settings.REPORTS_DIR / "model_comparison.csv",
                settings.REPORTS_DIR / "model_results.csv",
                settings.MODELS_DIR / "model_comparison.csv",
                settings.REPORTS_DIR / "model_comparison.json",
                settings.MODELS_DIR / "model_comparison.json",
            ]
        )

    def _find_feature_importance_path(self) -> Optional[Path]:
        return self._find_first_existing(
            [
                settings.REPORTS_DIR / "global_feature_importance.csv",
                settings.REPORTS_DIR / "feature_importance.csv",
                settings.REPORTS_DIR / "shap_global_importance.csv",
                settings.MODELS_DIR / "feature_importance.csv",
                settings.REPORTS_DIR / "feature_importance.json",
            ]
        )

    def _find_shap_path(self) -> Optional[Path]:
        return self._find_first_existing(
            [
                settings.REPORTS_DIR / "top_20_explanations.json",
                settings.REPORTS_DIR / "shap_top_20.json",
                settings.REPORTS_DIR / "shap_explanations.json",
                settings.REPORTS_DIR / "shap_local_explanations.json",
                settings.REPORTS_DIR / "shap_values.csv",
                settings.REPORTS_DIR / "shap_top_candidates.csv",
                settings.REPORTS_DIR / "shap_top_20.csv",
            ]
        )

    def _find_curves_path(self) -> Optional[Path]:
        return self._find_first_existing(
            [
                settings.REPORTS_DIR / "validation_curves.json",
                settings.REPORTS_DIR / "pr_roc_curves.json",
                settings.REPORTS_DIR / "eval_curves.json",
                settings.MODELS_DIR / "validation_curves.json",
            ]
        )

    def load_model_metadata(self) -> Dict[str, Any]:
        meta = _read_json_safe(settings.MODELS_DIR / "model_metadata.json")
        return meta if isinstance(meta, dict) else {}

    def load_feature_columns(self) -> List[str]:
        data = _read_json_safe(settings.MODELS_DIR / "feature_columns.json")
        if isinstance(data, list):
            return [str(x) for x in data]
        if isinstance(data, dict):
            cols = data.get("feature_columns") or data.get("features") or []
            if isinstance(cols, list):
                return [str(x) for x in cols]
        return []

    def load_predictions_df(self) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
        for fname in ("ranked_transformers.csv", "final_predictions.csv"):
            path = settings.SUBMISSION_DIR / fname
            df = _read_csv_safe(path)
            if df is not None and not df.empty:
                return df, f"submission/{fname}"
        return None, None

    def get_integrity_warnings(self) -> Tuple[str, List[Dict[str, str]]]:
        warnings: List[Dict[str, str]] = []
        if not self.dataset_available():
            warnings.append(
                {
                    "severity": "blocker",
                    "code": "DATASET_UNAVAILABLE",
                    "title": "Dataset directory not found",
                    "detail": f"Expected dataset at {settings.DATASET_DIR}.",
                }
            )
            return "blocked", warnings

        warnings.append(
            {
                "severity": "blocker",
                "code": "MAINT_MASTER_UNJOINABLE",
                "title": "Maintenance IDs do not join to DT Master or Loading",
                "detail": (
                    "Per official DATA_DICTIONARY.md and README.md, dt_maint_id uses a "
                    "different salted hash code system than dt_id/dt_loading_key. "
                    "GRIDWATCH never fabricates a join across these tables."
                ),
            }
        )
        warnings.append(
            {
                "severity": "warning",
                "code": "SPARSE_FAILURE_WINDOW",
                "title": "Rare failures & thin hidden test window",
                "detail": (
                    "Only 237 breakdown/corrective notifications exist in total (none after Sep 2026). "
                    "The withheld Jun-Sep 2026 test window has 52 failure notifications, with only "
                    "21 (on 14 transformers) falling on the 329 candidate transformers."
                ),
            }
        )
        warnings.append(
            {
                "severity": "warning",
                "code": "SINGLE_MONTH_LOADING",
                "title": "Peak loading covers May 2026 only",
                "detail": (
                    "dt_peak_loading_2026_05 contains a single month (May 2026, within the val period) "
                    "and has 4 pairs of transformers sharing a dt_loading_key due to source masking collision."
                ),
            }
        )
        warnings.append(
            {
                "severity": "info",
                "code": "HIDDEN_TEST_LABELS_WITHHELD",
                "title": "Hidden test labels are withheld locally",
                "detail": (
                    "Model metrics reported by GRIDWATCH are validation metrics computed on available "
                    "historical splits (train/val). Stage 2 test targets (Jun-Sep 2026) are held by organisers."
                ),
            }
        )

        # If model isn't trained yet, mark status clearly as limited
        status = "limited"
        return status, warnings

    def get_maintenance_combined(self) -> Optional[pd.DataFrame]:
        parts: List[pd.DataFrame] = []
        for split, key in (("train", "train_maint"), ("val", "val_maint")):
            df = self.load_table(key)
            if df is not None and not df.empty:
                copy = df.copy()
                copy["_split"] = split
                parts.append(copy)
        if not parts:
            return None
        return pd.concat(parts, ignore_index=True)

    @staticmethod
    def _is_failure_type(ntype: Any) -> bool:
        if ntype is None:
            return False
        s = str(ntype).strip().lower()
        return any(tok in s for tok in ("breakdown", "corrective", "failure"))

    def build_candidate_rows(self) -> Tuple[List[Dict[str, Any]], bool, Optional[str]]:
        """Build the unified candidate list from real dataset + real predictions if available."""
        candidates_df = self.load_table("candidates")
        maint_df = self.get_maintenance_combined()
        pred_df, pred_source = self.load_predictions_df()

        # Pre-aggregate maintenance history by valid key dt_maint_id
        maint_stats: Dict[str, Dict[str, Any]] = {}
        if maint_df is not None and "dt_maint_id" in maint_df.columns:
            valid_m = maint_df.dropna(subset=["dt_maint_id"]).copy()
            valid_m["_is_fail"] = valid_m["notification_type"].apply(self._is_failure_type)
            for dt_id, grp in valid_m.groupby("dt_maint_id"):
                total = int(len(grp))
                fail_cnt = int(grp["_is_fail"].sum())
                prev_cnt = total - fail_cnt
                last_dt = None
                if "malfunct_start" in grp.columns:
                    dts = pd.to_datetime(grp["malfunct_start"], errors="coerce").dropna()
                    if not dts.empty:
                        last_dt = dts.max().strftime("%Y-%m-%d")
                maint_stats[str(dt_id)] = {
                    "notification_count": total,
                    "failure_count": fail_cnt,
                    "preventive_count": prev_cnt,
                    "last_event_date": last_dt,
                }

        # Map prediction file columns flexibly (real artifacts only)
        pred_map: Dict[str, Dict[str, Any]] = {}
        scoring_available = False
        if pred_df is not None and not pred_df.empty:
            id_col = next(
                (c for c in ("dt_maint_id", "transformer_id", "id") if c in pred_df.columns),
                None,
            )
            score_col = next(
                (
                    c
                    for c in (
                        "risk_score",
                        "failure_probability",
                        "probability",
                        "predicted_probability",
                        "score",
                        "y_prob",
                    )
                    if c in pred_df.columns
                ),
                None,
            )
            label_col = next(
                (
                    c
                    for c in (
                        "predicted_label_at_best_f1",
                        "predicted_label",
                        "prediction",
                        "y_pred",
                        "high_risk_flag",
                    )
                    if c in pred_df.columns
                ),
                None,
            )
            cat_col = next(
                (c for c in ("risk_tier", "risk_category", "risk_band", "tier") if c in pred_df.columns),
                None,
            )
            rank_col = next((c for c in ("rank", "risk_rank") if c in pred_df.columns), None)

            if id_col is not None and score_col is not None:
                scoring_available = True
                for idx_row, row in pred_df.iterrows():
                    tid = str(row[id_col])
                    sc = _safe_float(row[score_col])
                    rk = _safe_int(row[rank_col]) if rank_col else None
                    rc = _clean_val(row[cat_col]) if cat_col else None
                    if rc is None and rk is not None:
                        rc = classify_risk_by_rank(rk)
                    pred_map[tid] = {
                        "risk_score": sc,
                        "risk_category": str(rc) if rc is not None else None,
                        "predicted_label": _safe_int(row[label_col]) if label_col else None,
                        "rank": rk,
                    }

        rows: List[Dict[str, Any]] = []
        if candidates_df is not None and "dt_maint_id" in candidates_df.columns:
            for _, row in candidates_df.iterrows():
                tid = str(row["dt_maint_id"])
                ms = maint_stats.get(tid, {})
                pm = pred_map.get(tid, {})
                ncount = ms.get("notification_count", 0)
                completeness = (
                    "maintenance_only" if ncount > 0 else "candidate_only_no_prior_rows"
                )
                rows.append(
                    {
                        "transformer_id": tid,
                        "id_type": "dt_maint_id",
                        "window_start": _clean_val(row.get("window_start")),
                        "window_end": _clean_val(row.get("window_end")),
                        "risk_score": pm.get("risk_score"),
                        "risk_category": pm.get("risk_category"),
                        "predicted_label": pm.get("predicted_label"),
                        "notification_count": ms.get("notification_count"),
                        "failure_count": ms.get("failure_count"),
                        "preventive_count": ms.get("preventive_count"),
                        "last_event_date": ms.get("last_event_date"),
                        "data_completeness": completeness,
                        "has_master_join": False,
                        "has_loading_join": False,
                        "_pred_rank": pm.get("rank"),
                    }
                )
        elif pred_map:
            for tid, pm in pred_map.items():
                ms = maint_stats.get(tid, {})
                rows.append(
                    {
                        "transformer_id": tid,
                        "id_type": "dt_maint_id",
                        "window_start": None,
                        "window_end": None,
                        "risk_score": pm.get("risk_score"),
                        "risk_category": pm.get("risk_category"),
                        "predicted_label": pm.get("predicted_label"),
                        "notification_count": ms.get("notification_count"),
                        "failure_count": ms.get("failure_count"),
                        "preventive_count": ms.get("preventive_count"),
                        "last_event_date": ms.get("last_event_date"),
                        "data_completeness": "maintenance_only",
                        "has_master_join": False,
                        "has_loading_join": False,
                        "_pred_rank": pm.get("rank"),
                    }
                )

        # Deterministic sort: risk_score desc if scored, else failure_count desc then notification_count desc
        if scoring_available:
            rows.sort(
                key=lambda r: (
                    r["risk_score"] is None,
                    -(r["risk_score"] or 0.0),
                    r["transformer_id"],
                )
            )
        else:
            rows.sort(
                key=lambda r: (
                    -(r["failure_count"] or 0),
                    -(r["notification_count"] or 0),
                    r["transformer_id"],
                )
            )

        for idx, r in enumerate(rows, start=1):
            r["rank"] = r.pop("_pred_rank", None) or idx

        return rows, scoring_available, pred_source if scoring_available else None

    def get_overview(self) -> Dict[str, Any]:
        master = self.load_table("dt_master")
        loading = self.load_table("dt_peak_loading")
        train_m = self.load_table("train_maint")
        val_m = self.load_table("val_maint")
        cands = self.load_table("candidates")

        status, warnings = self.get_integrity_warnings()

        # Maintenance breakdown by notification_type
        types = set()
        train_counts: Dict[str, int] = {}
        val_counts: Dict[str, int] = {}
        if train_m is not None and "notification_type" in train_m.columns:
            vc = train_m["notification_type"].fillna("Unknown").astype(str).value_counts()
            for k, v in vc.items():
                types.add(k)
                train_counts[k] = int(v)
        if val_m is not None and "notification_type" in val_m.columns:
            vc = val_m["notification_type"].fillna("Unknown").astype(str).value_counts()
            for k, v in vc.items():
                types.add(k)
                val_counts[k] = int(v)

        breakdown = sorted(
            [
                {
                    "notification_type": t,
                    "train_count": train_counts.get(t, 0),
                    "val_count": val_counts.get(t, 0),
                    "total_count": train_counts.get(t, 0) + val_counts.get(t, 0),
                }
                for t in types
            ],
            key=lambda x: -x["total_count"],
        )

        # Unique maintenance IDs and null dt_maint_id count
        maint_comb = self.get_maintenance_combined()
        null_maint_ids = None
        unique_maint_ids = None
        total_failure_events = None
        if maint_comb is not None:
            if "dt_maint_id" in maint_comb.columns:
                null_maint_ids = int(maint_comb["dt_maint_id"].isna().sum())
                unique_maint_ids = int(maint_comb["dt_maint_id"].dropna().nunique())
            if "notification_type" in maint_comb.columns:
                total_failure_events = int(
                    maint_comb["notification_type"].apply(self._is_failure_type).sum()
                )

        rows, scoring_available, scoring_source = self.build_candidate_rows()
        high_cnt = (
            sum(
                1
                for r in rows
                if str(r.get("risk_category") or "").upper() in ("CRITICAL", "HIGH")
            )
            if scoring_available
            else None
        )
        med_cnt = (
            sum(
                1
                for r in rows
                if str(r.get("risk_category") or "").upper() == "MEDIUM"
            )
            if scoring_available
            else None
        )
        low_cnt = (
            sum(
                1
                for r in rows
                if str(r.get("risk_category") or "").upper() == "LOW"
            )
            if scoring_available
            else None
        )

        meta = self.load_model_metadata()
        val_metrics = (
            meta.get("best_model_metrics")
            or meta.get("validation_metrics")
            or meta.get("metrics")
            or {}
        )
        if not isinstance(val_metrics, dict):
            val_metrics = {}
        val_ap = _safe_float(
            val_metrics.get("oof_average_precision")
            or val_metrics.get("average_precision")
            or val_metrics.get("cv_ap_mean")
            or val_metrics.get("ap")
            or val_metrics.get("AP")
            or meta.get("validation_ap")
        )
        selected_model = (
            meta.get("best_model_name")
            or meta.get("selected_model")
            or meta.get("best_model")
            or meta.get("model_name")
        )

        return {
            "dataset_available": self.dataset_available(),
            "data_integrity_status": status,
            "data_integrity_warnings": warnings,
            "counts": {
                "dt_master_rows": int(len(master)) if master is not None else None,
                "dt_peak_loading_rows": int(len(loading)) if loading is not None else None,
                "train_maintenance_rows": int(len(train_m)) if train_m is not None else None,
                "val_maintenance_rows": int(len(val_m)) if val_m is not None else None,
                "total_maintenance_rows": (
                    int(len(maint_comb)) if maint_comb is not None else None
                ),
                "total_failure_events": total_failure_events,
                "unique_maintenance_ids": unique_maint_ids,
                "null_maintenance_id_rows": null_maint_ids,
                "prediction_candidates": int(len(cands)) if cands is not None else len(rows),
                "high_risk_count": high_cnt,
                "medium_risk_count": med_cnt,
                "low_risk_count": low_cnt,
            },
            "maintenance_breakdown": breakdown,
            "risk_summary": {
                "scoring_available": scoring_available,
                "scoring_source": scoring_source,
                "high_risk_count": high_cnt,
                "medium_risk_count": med_cnt,
                "low_risk_count": low_cnt,
                "candidate_count": len(rows),
            },
            "model_summary": {
                "model_available": bool(meta) or (settings.MODELS_DIR / "best_model.pkl").exists(),
                "selected_model": selected_model,
                "score_type": "uncalibrated_risk_score",
                "score_calibration_note": (
                    "Scores are uncalibrated ranking scores from class_weight='balanced' "
                    "LogisticRegression, not calibrated failure probabilities."
                ),
                "validation_average_precision": val_ap,
                "validation_roc_auc": _safe_float(
                    val_metrics.get("oof_roc_auc")
                    or val_metrics.get("roc_auc")
                    or val_metrics.get("ROC_AUC")
                ),
                "hidden_test_labels_available": False,
            },
            "risk_tier_policy": settings.risk_tier_policy,
            "artifacts_status": self.artifacts_status(),
        }

    def get_transformer_profile(self, transformer_id: str) -> Optional[Dict[str, Any]]:
        tid = transformer_id.strip()
        rows, scoring_available, scoring_source = self.build_candidate_rows()
        row_match = next((r for r in rows if r["transformer_id"] == tid), None)

        maint_df = self.get_maintenance_combined()
        history: List[Dict[str, Any]] = []
        if maint_df is not None and "dt_maint_id" in maint_df.columns:
            sub = maint_df[maint_df["dt_maint_id"].astype(str) == tid].copy()
            if not sub.empty:
                if "malfunct_start" in sub.columns:
                    sub["_sort"] = pd.to_datetime(sub["malfunct_start"], errors="coerce")
                    sub = sub.sort_values("_sort", ascending=False)
                for _, r in sub.iterrows():
                    history.append(
                        {
                            "split": str(r.get("_split", "")),
                            "notification_type": _clean_val(r.get("notification_type")),
                            "notif_date": _clean_val(r.get("notif_date")),
                            "malfunct_start": _clean_val(r.get("malfunct_start")),
                            "malfunct_end": _clean_val(r.get("malfunct_end")),
                            "notification_text": _clean_val(r.get("notification_text")),
                            "functional_location_text": _clean_val(
                                r.get("functional_location_text")
                            ),
                            "equipment_text": _clean_val(r.get("equipment_text")),
                            "parts_serviced": _clean_val(r.get("parts_serviced")),
                        }
                    )

        master_df = self.load_table("dt_master")
        master_match = None
        if master_df is not None and "dt_id" in master_df.columns:
            m_sub = master_df[master_df["dt_id"].astype(str) == tid]
            if not m_sub.empty:
                master_match = {k: _clean_val(v) for k, v in m_sub.iloc[0].to_dict().items()}

        found_in_candidates = row_match is not None
        found_in_maintenance = len(history) > 0
        found_in_master = master_match is not None

        if not (found_in_candidates or found_in_maintenance or found_in_master):
            return None

        id_type = "dt_id" if (found_in_master and not found_in_candidates) else "dt_maint_id"
        attributes: Dict[str, Any] = {}
        missing_warnings: List[str] = []

        if master_match:
            attributes.update(master_match)
            # Valid join: dt_master <-> dt_peak_loading on dt_loading_key
            loading_key = master_match.get("dt_loading_key")
            loading_df = self.load_table("dt_peak_loading")
            if loading_key and loading_df is not None and "dt_loading_key" in loading_df.columns:
                l_sub = loading_df[loading_df["dt_loading_key"].astype(str) == str(loading_key)]
                if not l_sub.empty:
                    attributes["peak_loading_records_count"] = int(len(l_sub))
                    if "loading_fraction" in l_sub.columns:
                        attributes["max_loading_fraction"] = _safe_float(
                            l_sub["loading_fraction"].max()
                        )
                    if "persistent_loading_band" in l_sub.columns:
                        attributes["loading_bands"] = sorted(
                            set(l_sub["persistent_loading_band"].dropna().astype(str).tolist())
                        )
            missing_warnings.append(
                "Maintenance notifications use dt_maint_id (different code system) and cannot be joined to this dt_id."
            )
        else:
            if row_match:
                attributes["notification_count"] = row_match.get("notification_count")
                attributes["failure_count"] = row_match.get("failure_count")
                attributes["preventive_count"] = row_match.get("preventive_count")
                attributes["last_event_date"] = row_match.get("last_event_date")
                attributes["window_start"] = row_match.get("window_start")
                attributes["window_end"] = row_match.get("window_end")
            if history:
                equip_vals = sorted(
                    {h["equipment_text"] for h in history if h.get("equipment_text")}
                )
                loc_vals = sorted(
                    {
                        h["functional_location_text"]
                        for h in history
                        if h.get("functional_location_text")
                    }
                )
                if equip_vals:
                    attributes["equipment_text"] = equip_vals[0]
                if loc_vals:
                    attributes["functional_location_text"] = loc_vals[0]
            missing_warnings.append(
                "dt_master (feeder, kVA rating) and May 2026 peak loading cannot be joined to dt_maint_id."
            )
            if not history:
                missing_warnings.append(
                    "No maintenance notification rows found for this ID in train/val splits."
                )

        if not scoring_available:
            missing_warnings.append(
                "No scored model prediction artifact found yet in submission/."
            )

        explanation = self._get_local_explanation(tid)

        return {
            "transformer_id": tid,
            "id_type": id_type,
            "found_in_candidates": found_in_candidates,
            "found_in_maintenance": found_in_maintenance,
            "found_in_master": found_in_master,
            "window_start": row_match.get("window_start") if row_match else None,
            "window_end": row_match.get("window_end") if row_match else None,
            "risk_score": row_match.get("risk_score") if row_match else None,
            "risk_category": row_match.get("risk_category") if row_match else None,
            "rank": row_match.get("rank") if row_match else None,
            "predicted_label": row_match.get("predicted_label") if row_match else None,
            "attributes": attributes,
            "maintenance_history": history,
            "explanation": explanation,
            "missing_data_warnings": missing_warnings,
        }

    def _get_local_explanation(self, transformer_id: str) -> Dict[str, Any]:
        shap_path = self._find_shap_path()
        if shap_path is None:
            return {"available": False, "source": None, "features": []}

        if shap_path.suffix.lower() == ".json":
            data = _read_json_safe(shap_path)
            if isinstance(data, dict):
                # Support @data-ml top_20_explanations.json exact schema
                if "top_20_explanations" in data and isinstance(data["top_20_explanations"], list):
                    for item in data["top_20_explanations"]:
                        if isinstance(item, dict) and str(
                            item.get("dt_maint_id") or item.get("transformer_id") or ""
                        ) == transformer_id:
                            return {
                                "available": True,
                                "source": shap_path.name,
                                "shap_installed": data.get("shap_installed", False),
                                "method_note": data.get("method_note"),
                                "features": item.get("top_drivers") or item.get("features") or [],
                            }
                entry = data.get(transformer_id)
                if entry is None and "explanations" in data and isinstance(data["explanations"], dict):
                    entry = data["explanations"].get(transformer_id)
                if entry is None and "items" in data and isinstance(data["items"], list):
                    for item in data["items"]:
                        if isinstance(item, dict) and str(
                            item.get("dt_maint_id") or item.get("transformer_id") or ""
                        ) == transformer_id:
                            entry = item
                            break
                if entry is not None:
                    return {
                        "available": True,
                        "source": shap_path.name,
                        "features": entry if isinstance(entry, list) else entry.get("features", entry),
                    }
            elif isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and str(
                        item.get("dt_maint_id") or item.get("transformer_id") or ""
                    ) == transformer_id:
                        return {
                            "available": True,
                            "source": shap_path.name,
                            "features": item.get("features") or item.get("top_features") or item,
                        }
        else:
            df = _read_csv_safe(shap_path)
            if df is not None and not df.empty:
                id_col = next(
                    (c for c in ("dt_maint_id", "transformer_id", "id") if c in df.columns),
                    None,
                )
                if id_col:
                    sub = df[df[id_col].astype(str) == transformer_id]
                    if not sub.empty:
                        records = [
                            {k: _clean_val(v) for k, v in rec.items()}
                            for rec in sub.to_dict(orient="records")
                        ]
                        return {
                            "available": True,
                            "source": shap_path.name,
                            "features": records,
                        }

        return {"available": False, "source": shap_path.name, "features": []}

    def get_analytics(self) -> Dict[str, Any]:
        maint = self.get_maintenance_combined()
        loading = self.load_table("dt_peak_loading")
        notes: List[str] = [
            "Event distributions and monthly trends come directly from train/ and val/ maintenance_notifications.",
            "Loading band distribution comes directly from reference/dt_peak_loading_2026_05 (May 2026 only, not joined to dt_maint_id).",
        ]

        # Event distribution
        event_dist: List[Dict[str, Any]] = []
        monthly_events: List[Dict[str, Any]] = []
        top_parts: List[Dict[str, Any]] = []
        if maint is not None:
            if "notification_type" in maint.columns:
                vc = maint["notification_type"].fillna("Unknown").astype(str).value_counts()
                event_dist = [
                    {"notification_type": str(k), "count": int(v)} for k, v in vc.items()
                ]
            if "malfunct_start" in maint.columns:
                tmp = maint.copy()
                tmp["_dt"] = pd.to_datetime(tmp["malfunct_start"], errors="coerce")
                tmp = tmp.dropna(subset=["_dt"])
                if not tmp.empty:
                    tmp["_month"] = tmp["_dt"].dt.to_period("M").astype(str)
                    tmp["_is_fail"] = tmp["notification_type"].apply(self._is_failure_type)
                    for m, grp in tmp.groupby("_month"):
                        fails = int(grp["_is_fail"].sum())
                        total = int(len(grp))
                        monthly_events.append(
                            {
                                "month": str(m),
                                "total": total,
                                "failure_type": fails,
                                "preventive": total - fails,
                            }
                        )
                    monthly_events.sort(key=lambda x: x["month"])
            if "parts_serviced" in maint.columns:
                vc = (
                    maint["parts_serviced"]
                    .dropna()
                    .astype(str)
                    .str.strip()
                )
                vc = vc[vc != ""].value_counts().head(12)
                top_parts = [{"part": str(k), "count": int(v)} for k, v in vc.items()]

        # Loading band distribution
        loading_bands: List[Dict[str, Any]] = []
        if loading is not None and "persistent_loading_band" in loading.columns:
            vc = loading["persistent_loading_band"].fillna("Unknown").astype(str).value_counts()
            loading_bands = [{"band": str(k), "count": int(v)} for k, v in vc.items()]

        # Risk score histogram (real scored candidates only)
        rows, scoring_available, _ = self.build_candidate_rows()
        risk_histogram: List[Dict[str, Any]] = []
        if scoring_available:
            scores = [r["risk_score"] for r in rows if r.get("risk_score") is not None]
            bins = [(i / 10.0, (i + 1) / 10.0) for i in range(10)]
            for lo, hi in bins:
                if hi < 1.0:
                    cnt = sum(1 for s in scores if lo <= s < hi)
                else:
                    cnt = sum(1 for s in scores if lo <= s <= hi)
                risk_histogram.append(
                    {"bin": f"{lo:.1f}-{hi:.1f}", "low": lo, "high": hi, "count": cnt}
                )
        else:
            notes.append(
                "Risk score histogram is empty because no model prediction artifact is loaded yet."
            )

        # Feature importance
        feature_importance = self._load_feature_importance()
        pr_curve, roc_curve = self._load_curves()

        return {
            "event_distribution": event_dist,
            "monthly_events": monthly_events,
            "loading_band_distribution": loading_bands,
            "risk_histogram": risk_histogram,
            "feature_importance": feature_importance,
            "pr_curve": pr_curve,
            "roc_curve": roc_curve,
            "top_parts_serviced": top_parts,
            "notes": notes,
        }

    def _load_feature_importance(self) -> List[Dict[str, Any]]:
        path = self._find_feature_importance_path()
        if path is None:
            return []
        if path.suffix.lower() == ".json":
            data = _read_json_safe(path)
            if isinstance(data, list):
                return [x for x in data if isinstance(x, dict)][:30]
            if isinstance(data, dict):
                return [
                    {"feature": str(k), "importance": _safe_float(v)}
                    for k, v in list(data.items())[:30]
                ]
            return []
        df = _read_csv_safe(path)
        if df is None or df.empty:
            return []
        return [
            {k: _clean_val(v) for k, v in rec.items()}
            for rec in df.head(30).to_dict(orient="records")
        ]

    def _load_curves(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        path = self._find_curves_path()
        if path is not None:
            data = _read_json_safe(path)
            if isinstance(data, dict):
                pr = data.get("pr_curve") or data.get("precision_recall") or []
                roc = data.get("roc_curve") or data.get("roc") or []
                return (
                    pr if isinstance(pr, list) else [],
                    roc if isinstance(roc, list) else [],
                )

        # Compute real validation PR & ROC curves directly from data/oof_predictions.parquet
        oof_path = settings.PROJECT_ROOT / "data" / "oof_predictions.parquet"
        if oof_path.exists():
            try:
                from sklearn.metrics import precision_recall_curve, roc_curve

                oof_df = pd.read_parquet(oof_path)
                meta = self.load_model_metadata()
                best_col = (
                    meta.get("best_model_name")
                    or meta.get("selected_model")
                    or "LogisticRegression"
                )
                if "target" in oof_df.columns and best_col in oof_df.columns:
                    y_true = oof_df["target"].astype(int).to_numpy()
                    y_score = oof_df[best_col].astype(float).to_numpy()

                    prec, rec, pr_thr = precision_recall_curve(y_true, y_score)
                    pr_curve_pts: List[Dict[str, Any]] = []
                    for i in range(len(prec)):
                        pr_curve_pts.append(
                            {
                                "recall": round(float(rec[i]), 4),
                                "precision": round(float(prec[i]), 4),
                                "threshold": round(float(pr_thr[i]), 4) if i < len(pr_thr) else None,
                            }
                        )

                    fpr, tpr, roc_thr = roc_curve(y_true, y_score)
                    roc_curve_pts: List[Dict[str, Any]] = []
                    for i in range(len(fpr)):
                        thr_val = float(roc_thr[i])
                        roc_curve_pts.append(
                            {
                                "fpr": round(float(fpr[i]), 4),
                                "tpr": round(float(tpr[i]), 4),
                                "threshold": None if math.isinf(thr_val) else round(thr_val, 4),
                            }
                        )
                    return pr_curve_pts, roc_curve_pts
            except Exception:
                pass

        return [], []

    def get_model_info(self) -> Dict[str, Any]:
        meta = self.load_model_metadata()
        feature_cols = self.load_feature_columns()
        comp_path = self._find_model_comparison_path()
        comparison: List[Dict[str, Any]] = []
        if comp_path is not None:
            if comp_path.suffix.lower() == ".json":
                raw = _read_json_safe(comp_path)
                if isinstance(raw, list):
                    comparison = [x for x in raw if isinstance(x, dict)]
            else:
                df = _read_csv_safe(comp_path)
                if df is not None and not df.empty:
                    comparison = [
                        {k: _clean_val(v) for k, v in rec.items()}
                        for rec in df.to_dict(orient="records")
                    ]

        val_metrics = (
            meta.get("best_model_metrics")
            or meta.get("validation_metrics")
            or meta.get("metrics")
            or {}
        )
        if not isinstance(val_metrics, dict):
            val_metrics = {}

        selected = (
            meta.get("best_model_name")
            or meta.get("selected_model")
            or meta.get("best_model")
            or meta.get("model_name")
        )
        model_available = bool(meta) or (settings.MODELS_DIR / "best_model.pkl").exists()

        return {
            "model_available": model_available,
            "selected_model": selected,
            "problem_framing": str(
                meta.get("data_integrity_note")
                or meta.get("problem_framing")
                or (
                    "Candidate-level failure prediction using dt_maint_id maintenance history only "
                    "(dt_master and dt_peak_loading_2026_05 cannot be joined)."
                )
            ),
            "feature_count": len(feature_cols)
            if feature_cols
            else _safe_int(meta.get("n_features") or meta.get("feature_count")),
            "feature_columns": feature_cols,
            "validation_metrics": val_metrics,
            "hidden_test_status": {
                "labels_available_locally": False,
                "window": "2026-06-01 to 2026-09-30",
                "total_candidates": 329,
                "documented_hidden_failures": 52,
                "documented_candidate_failures": 21,
                "documented_affected_candidates": 14,
                "note": (
                    "Hidden test targets are withheld by the hackathon organisers for Stage 2 scoring. "
                    "Displayed metrics reflect historical validation only."
                ),
            },
            "algorithm_comparison": comparison,
            "metadata": meta,
            "risk_tier_policy": settings.risk_tier_policy,
            "artifacts": self.artifacts_status(),
        }

    def get_data_summary(self) -> Dict[str, Any]:
        tables_info: List[Dict[str, Any]] = []
        for table_name in ("dt_master", "dt_peak_loading", "train_maint", "val_maint", "candidates"):
            df = self.load_table(table_name)
            if df is None:
                tables_info.append(
                    {
                        "table": table_name,
                        "available": False,
                        "rows": 0,
                        "columns": [],
                        "null_counts": {},
                        "duplicate_rows": 0,
                    }
                )
            else:
                tables_info.append(
                    {
                        "table": table_name,
                        "available": True,
                        "rows": int(len(df)),
                        "columns": [str(c) for c in df.columns],
                        "null_counts": {str(c): int(df[c].isna().sum()) for c in df.columns},
                        "duplicate_rows": int(df.duplicated().sum()),
                    }
                )

        reports_available: Dict[str, Any] = {}
        for report_name in (
            "dataset_profile.csv",
            "missing_values_report.csv",
            "duplicate_report.csv",
            "feature_dictionary.csv",
        ):
            path = settings.REPORTS_DIR / report_name
            if path.exists():
                df = _read_csv_safe(path)
                reports_available[report_name] = {
                    "exists": True,
                    "rows": int(len(df)) if df is not None else 0,
                    "preview": (
                        [
                            {k: _clean_val(v) for k, v in rec.items()}
                            for rec in df.head(25).to_dict(orient="records")
                        ]
                        if df is not None
                        else []
                    ),
                }
            else:
                reports_available[report_name] = {"exists": False, "rows": 0, "preview": []}

        md_reports: Dict[str, Any] = {}
        for md_name in ("dataset_inspection.md", "data_relationship_report.md"):
            path = settings.REPORTS_DIR / md_name
            if path.exists():
                try:
                    content = path.read_text(encoding="utf-8")
                    md_reports[md_name] = {"exists": True, "content": content[:15000]}
                except Exception:
                    md_reports[md_name] = {"exists": True, "content": ""}
            else:
                md_reports[md_name] = {"exists": False, "content": ""}

        status, warnings = self.get_integrity_warnings()
        return {
            "dataset_dir": str(settings.DATASET_DIR),
            "dataset_available": self.dataset_available(),
            "data_integrity_status": status,
            "data_integrity_warnings": warnings,
            "tables": tables_info,
            "reports": reports_available,
            "markdown_reports": md_reports,
        }


data_service = GridWatchDataService()
