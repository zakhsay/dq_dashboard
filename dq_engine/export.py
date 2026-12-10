"""Export des tables DQ en CSV (alimentation Power BI hors connexion SQL Server)."""
from pathlib import Path

from .config import ROOT
from .db import read

TABLES = ["DQ_RULE", "DIM_SNAPSHOT", "DIM_SEGMENT", "REF_AGENCE", "DQ_SNAPSHOT", "DQ_SNAPSHOT_CLIENT",
          "DQ_DETAIL", "DQ_ANOMALY", "DQ_ALERT", "DQ_CORRECTION", "DQ_RUN_LOG"]


def export_csv(engine, cfg) -> Path:
    out = ROOT / cfg["export"]["dossier"]
    out.mkdir(parents=True, exist_ok=True)
    for t in TABLES:
        read(engine, f"SELECT * FROM {t}").to_csv(out / f"{t}.csv", index=False, encoding="utf-8-sig")
    return out
