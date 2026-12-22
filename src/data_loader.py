"""Data loader utilities for GRIDWATCH (Statement 4: Odisha Energy Dataset)."""

from pathlib import Path
import pandas as pd

DATASET_ROOT = Path(r"D:\odisha_energy_dataset\statement_4")
GRIDWATCH_ROOT = Path(r"D:\GridWatch")

FAILURE_TYPES = frozenset({"Breakdown Maintenance", "Corrective Maintenance"})
PREVENTIVE_TYPE = "Preventive Maintenance"


def load_dt_master(base_dir: Path = DATASET_ROOT) -> pd.DataFrame:
    """Load static DT master table (1,151 transformers, keyed by dt_id / dt_loading_key)."""
    return pd.read_parquet(base_dir / "reference" / "dt_master.parquet")


def load_peak_loading(base_dir: Path = DATASET_ROOT) -> pd.DataFrame:
    """Load May 2026 daily peak loading table (joins dt_master on dt_loading_key only)."""
    df = pd.read_parquet(base_dir / "reference" / "dt_peak_loading_2026_05.parquet")
    df["month_year"] = pd.to_datetime(df["month_year"])
    df["analysis_date"] = pd.to_datetime(df["analysis_date"])
    return df


def load_maintenance(split: str, base_dir: Path = DATASET_ROOT) -> pd.DataFrame:
    """Load maintenance_notifications for 'train' or 'val'.

    NOTE: dt_maint_id uses a DIFFERENT salted-hash scheme from dt_master.dt_id and
    dt_peak_loading.dt_loading_key. Do NOT join maintenance notifications to them.
    """
    if split not in {"train", "val"}:
        raise ValueError(f"split must be 'train' or 'val', got {split!r}")
    df = pd.read_parquet(base_dir / split / "maintenance_notifications.parquet")
    for col in ("notif_date", "malfunct_start", "malfunct_end"):
        df[col] = pd.to_datetime(df[col])
    return df


def load_prediction_candidates(base_dir: Path = DATASET_ROOT) -> pd.DataFrame:
    """Load the 329 test prediction candidate dt_maint_id rows."""
    df = pd.read_parquet(base_dir / "test" / "prediction_candidates.parquet")
    df["window_start"] = pd.to_datetime(df["window_start"])
    df["window_end"] = pd.to_datetime(df["window_end"])
    return df


def load_all_tables(base_dir: Path = DATASET_ROOT) -> dict[str, pd.DataFrame]:
    """Load all official Parquet tables as a dictionary."""
    return {
        "dt_master": load_dt_master(base_dir),
        "dt_peak_loading_2026_05": load_peak_loading(base_dir),
        "train_maintenance_notifications": load_maintenance("train", base_dir),
        "val_maintenance_notifications": load_maintenance("val", base_dir),
        "test_prediction_candidates": load_prediction_candidates(base_dir),
    }


def load_sample_csvs(base_dir: Path = DATASET_ROOT) -> dict[str, pd.DataFrame]:
    """Load all CSV sample files in samples/."""
    samples_dir = base_dir / "samples"
    return {p.stem: pd.read_csv(p) for p in sorted(samples_dir.glob("*.csv"))}
