"""Génère un référentiel client simulé et rejoue le moteur DQ sur plusieurs snapshots mensuels.

Usage : python scripts/simulate_history.py [--clients 20000] [--end 2026-10-28] [--months 12] [--export]
"""
import argparse
import logging
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dq_engine import db  # noqa: E402
from dq_engine.config import load_config  # noqa: E402
from dq_engine.export import export_csv  # noqa: E402
from dq_engine.runner import run  # noqa: E402
from simulation.generator import agences_df, generate  # noqa: E402


def snapshot_dates(end: pd.Timestamp, months: int) -> list[pd.Timestamp]:
    """Fins de mois précédentes + la date de fin (snapshot du jour)."""
    month_ends = pd.date_range(end=end - pd.offsets.MonthBegin(1), periods=months - 1, freq="ME")
    return [*month_ends, end]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--clients", type=int, default=20000)
    p.add_argument("--end", default=pd.Timestamp.today().strftime("%Y-%m-%d"))
    p.add_argument("--months", type=int, default=12)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--export", action="store_true")
    p.add_argument("--config")
    args = p.parse_args()
    logging.basicConfig(level=logging.WARNING)

    cfg = load_config(args.config)
    engine = db.get_engine(cfg)
    db.init_schema(engine, reset=True)

    dates = snapshot_dates(pd.Timestamp(args.end).normalize(), args.months)
    t0 = time.perf_counter()
    sim = generate(args.clients, dates[0], dates[-1], seed=args.seed)
    print(f"Référentiel simulé : {len(sim.clean)} fiches (dont doublons), "
          f"{int(sim.anom.values.sum())} anomalies injectées ({time.perf_counter() - t0:.1f}s)")

    with engine.begin() as conn:
        db.replace_rows(conn, db.REF_AGENCE, agences_df())

    print(f"{'snapshot':<12}{'clients':>9}{'anomalies':>11}{'score DQ':>10}{'alertes':>9}{'durée':>8}")
    for d in dates:
        state = sim.state(d)
        with engine.begin() as conn:
            db.replace_rows(conn, db.REF_CLIENT, state)
        s = run(engine, cfg, d)
        print(f"{str(s['snapshot_date']):<12}{s['nb_clients']:>9}{s['nb_anomalies']:>11}"
              f"{s['score_dq']:>10.2%}{s['nb_alertes']:>9}{s['duree_s']:>7.1f}s")

    if args.export:
        print(f"Export CSV : {export_csv(engine, cfg)}")
    print(f"Terminé en {time.perf_counter() - t0:.0f}s")


if __name__ == "__main__":
    main()
