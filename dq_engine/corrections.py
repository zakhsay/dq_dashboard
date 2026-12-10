"""Application des corrections automatiques (auto_applicable = 1) au référentiel client."""
import pandas as pd
from sqlalchemy import bindparam, update

from . import db


def apply_auto_corrections(engine, execute: bool = False) -> pd.DataFrame:
    corr = db.read(engine, "SELECT * FROM DQ_CORRECTION WHERE auto_applicable = 1 AND statut = 'PROPOSEE'")
    if corr.empty or not execute:
        return corr
    with engine.begin() as conn:
        for (champ,), grp in corr.groupby(["champ"]):
            col = db.REF_CLIENT.c[champ]
            conn.execute(
                update(db.REF_CLIENT).where(db.REF_CLIENT.c.client_id == bindparam("b_id")).values({col: bindparam("b_val")}),
                [{"b_id": r.client_id, "b_val": r.valeur_proposee} for r in grp.itertuples()],
            )
        conn.execute(update(db.DQ_CORRECTION)
                     .where(db.DQ_CORRECTION.c.correction_id.in_(corr.correction_id.tolist()))
                     .values(statut="APPLIQUEE"))
    return corr
