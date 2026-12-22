from __future__ import annotations

import os
from pathlib import Path
from typing import List


class Settings:
    """Environment-backed configuration for the GRIDWATCH FastAPI backend."""

    PROJECT_ROOT: Path = Path(os.getenv("GRIDWATCH_ROOT", r"D:\GridWatch"))
    DATASET_DIR: Path = Path(
        os.getenv("GRIDWATCH_DATASET_DIR", r"D:\odisha_energy_dataset\statement_4")
    )
    REPORTS_DIR: Path = Path(os.getenv("GRIDWATCH_REPORTS_DIR", str(PROJECT_ROOT / "reports")))
    MODELS_DIR: Path = Path(os.getenv("GRIDWATCH_MODELS_DIR", str(PROJECT_ROOT / "models")))
    SUBMISSION_DIR: Path = Path(
        os.getenv("GRIDWATCH_SUBMISSION_DIR", str(PROJECT_ROOT / "submission"))
    )
    PLOTS_DIR: Path = Path(os.getenv("GRIDWATCH_PLOTS_DIR", str(PROJECT_ROOT / "plots")))
    UPLOADS_DIR: Path = Path(
        os.getenv("GRIDWATCH_UPLOADS_DIR", str(PROJECT_ROOT / "backend" / "uploads"))
    )
    SQLITE_PATH: Path = Path(
        os.getenv("GRIDWATCH_SQLITE_PATH", str(PROJECT_ROOT / "backend" / "gridwatch.db"))
    )
    API_HOST: str = os.getenv("GRIDWATCH_API_HOST", "127.0.0.1")
    API_PORT: int = int(os.getenv("GRIDWATCH_API_PORT", "8000"))

    # Unified rank-based risk-tier policy (matches src/predict.py exactly)
    # Scores are uncalibrated balanced-weight LR ranking scores, not failure probabilities.
    RISK_CRITICAL_MAX_RANK: int = int(os.getenv("GRIDWATCH_RISK_CRITICAL_MAX_RANK", "20"))
    RISK_HIGH_MAX_RANK: int = int(os.getenv("GRIDWATCH_RISK_HIGH_MAX_RANK", "50"))
    RISK_MEDIUM_MAX_RANK: int = int(os.getenv("GRIDWATCH_RISK_MEDIUM_MAX_RANK", "120"))

    @property
    def risk_tier_policy(self) -> dict:
        return {
            "policy_type": "rank_based",
            "score_type": "uncalibrated_risk_score",
            "description": (
                "Rank-based priority tiers over 329 candidates sorted descending by "
                "uncalibrated balanced-weight LogisticRegression risk score."
            ),
            "critical_max_rank": self.RISK_CRITICAL_MAX_RANK,
            "high_max_rank": self.RISK_HIGH_MAX_RANK,
            "medium_max_rank": self.RISK_MEDIUM_MAX_RANK,
            "tiers": [
                {
                    "category": "Critical",
                    "rank_range": f"1-{self.RISK_CRITICAL_MAX_RANK}",
                    "action": "Immediate field inspection priority",
                },
                {
                    "category": "High",
                    "rank_range": f"{self.RISK_CRITICAL_MAX_RANK + 1}-{self.RISK_HIGH_MAX_RANK}",
                    "action": "Schedule preventive inspection within 7 days",
                },
                {
                    "category": "Medium",
                    "rank_range": f"{self.RISK_HIGH_MAX_RANK + 1}-{self.RISK_MEDIUM_MAX_RANK}",
                    "action": "Enhanced monitoring on next cycle",
                },
                {
                    "category": "Low",
                    "rank_range": f"{self.RISK_MEDIUM_MAX_RANK + 1}-329",
                    "action": "Routine operational cadence",
                },
            ],
        }

    @property
    def cors_origins(self) -> List[str]:
        raw = os.getenv(
            "GRIDWATCH_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
        )
        return [o.strip() for o in raw.split(",") if o.strip()]


settings = Settings()
