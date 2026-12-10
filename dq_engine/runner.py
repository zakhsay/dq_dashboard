"""Orchestration d'une exécution du moteur DQ : extraction → contrôles → historisation → alertes → nettoyage."""
import logging
import time
from datetime import datetime

import pandas as pd

from . import db
from .alerts import build_alerts, weighted_score
from .cleaning import build_corrections
from .config import load_rules
from .extract import DIMS, prepare, read_clients
from .rules import REGISTRY, Ctx

log = logging.getLogger("dq_engine")

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def sync_rules(conn, cfg) -> pd.DataFrame:
    rules = load_rules(cfg)
    missing = sorted(set(rules.loc[rules.actif, "rule_id"]) - set(REGISTRY))
    if missing:
        log.warning("Règles actives sans implémentation (ignorées) : %s", missing)
    db.replace_rows(conn, db.DQ_RULE, rules)
    return rules


def evaluate(df: pd.DataFrame, rules: pd.DataFrame, ctx: Ctx):
    """Applique chaque règle active ; retourne (détail des anomalies, agrégats par règle x dimensions)."""
    snaps, details = [], []
    for r in rules[rules.actif].itertuples():
        fn = REGISTRY.get(r.rule_id)
        if fn is None:
            continue
        out = fn(df, ctx)
        pop = out.population.reindex(df.index).fillna(False).astype(bool)
        anom = out.anomalies.reindex(df.index).fillna(False).astype(bool) & pop
        g = (df[DIMS].assign(nb_controles=pop.astype(int), nb_anomalies=anom.astype(int))
             .groupby(DIMS, dropna=False, as_index=False)[["nb_controles", "nb_anomalies"]].sum())
        snaps.append(g[g.nb_controles > 0].assign(rule_id=r.rule_id))
        if anom.any():
            valeur = out.valeur if out.valeur is not None else df.get(r.champ)
            d = df.loc[anom, ["client_id"] + DIMS].assign(rule_id=r.rule_id, champ=r.champ)
            d["valeur"] = None if valeur is None else valeur[anom].astype("string").str.slice(0, 255)
            details.append(d)
    snap = pd.concat(snaps, ignore_index=True)
    detail = (pd.concat(details, ignore_index=True) if details
              else pd.DataFrame(columns=["client_id", *DIMS, "rule_id", "champ", "valeur"]))
    return detail, snap


def client_snapshot(df, detail, rules) -> pd.DataFrame:
    crit = set(rules.loc[rules.gravite == "CRITIQUE", "rule_id"])
    nb = detail.groupby("client_id").size()
    ko_crit = set(detail.loc[detail.rule_id.isin(crit), "client_id"])
    base = df[["client_id"] + DIMS].assign(
        nb_clients=1,
        nb_anomalies=df.client_id.map(nb).fillna(0).astype(int),
        nb_clients_ko_critique=df.client_id.isin(ko_crit).astype(int),
    )
    base["nb_clients_ko"] = (base.nb_anomalies > 0).astype(int)
    return base.groupby(DIMS, dropna=False, as_index=False)[
        ["nb_clients", "nb_clients_ko", "nb_clients_ko_critique", "nb_anomalies"]].sum()


def update_registry(registry: pd.DataFrame, detail: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """Met à jour le cycle de vie des anomalies (OUVERTE / CORRIGEE) pour la date as_of."""
    cur = detail[["rule_id", "client_id", "agence_code", "segment"]].drop_duplicates(["rule_id", "client_id"]).copy()
    cur["anomaly_key"] = cur.rule_id + "|" + cur.client_id
    if registry.empty:
        return cur.assign(date_premiere_detection=as_of, date_derniere_detection=as_of,
                          date_correction=pd.NaT, statut="OUVERTE", nb_detections=1)
    reg = registry.set_index("anomaly_key")
    cur = cur.set_index("anomaly_key")
    present = reg.index.isin(cur.index)

    # Anomalies disparues : corrigées à la date du run
    corrigees = ~present & (reg.statut == "OUVERTE")
    reg.loc[corrigees, "statut"] = "CORRIGEE"
    reg.loc[corrigees, "date_correction"] = as_of

    # Anomalies toujours (ou de nouveau) présentes
    idx = reg.index[present]
    nouvelle_detection = reg.loc[idx, "date_derniere_detection"] < as_of
    reg.loc[idx, "nb_detections"] = reg.loc[idx, "nb_detections"] + nouvelle_detection.astype(int)
    reg.loc[idx, "date_derniere_detection"] = as_of
    reg.loc[idx, "statut"] = "OUVERTE"
    reg.loc[idx, "date_correction"] = pd.NaT
    reg.loc[idx, ["agence_code", "segment"]] = cur.loc[idx, ["agence_code", "segment"]]

    new = cur[~cur.index.isin(reg.index)].assign(
        date_premiere_detection=as_of, date_derniere_detection=as_of, date_correction=pd.NaT,
        statut="OUVERTE", nb_detections=1)
    return pd.concat([reg, new]).reset_index().rename(columns={"index": "anomaly_key"})


def rebuild_dim_snapshot(conn) -> None:
    dates = db.read(conn, "SELECT DISTINCT snapshot_date FROM DQ_SNAPSHOT", dates=["snapshot_date"]).snapshot_date
    dates = dates.sort_values().reset_index(drop=True)
    dim = pd.DataFrame({
        "snapshot_date": dates,
        "annee": dates.dt.year,
        "mois": dates.dt.month,
        "libelle_mois": [f"{MOIS[d.month - 1]} {d.year}" for d in dates],
        "ordre": dates.dt.year * 100 + dates.dt.month,
        "est_dernier": dates == dates.max(),
    })
    db.replace_rows(conn, db.DIM_SNAPSHOT, dim)


def run(engine, cfg: dict, as_of=None) -> dict:
    as_of = pd.Timestamp(as_of or datetime.now().date()).normalize()
    d = as_of.date()
    run_id = f"RUN_{as_of:%Y%m%d}_{datetime.now():%H%M%S%f}"[:40]
    debut, t0 = datetime.now(), time.perf_counter()
    with engine.begin() as conn:
        rules = sync_rules(conn, cfg)
    df = prepare(read_clients(engine), as_of)
    if df.empty:
        raise RuntimeError("REF_CLIENT est vide : rien à contrôler.")
    ctx = Ctx(as_of=as_of, controles=cfg["controles"])

    detail, snap = evaluate(df, rules, ctx)
    snap_client = client_snapshot(df, detail, rules)
    poids = rules.set_index("rule_id").poids
    snap["poids"] = snap.rule_id.map(poids)
    prev_snap = db.read(engine, """
        SELECT rule_id, agence_code, SUM(nb_controles) AS nb_controles, SUM(nb_anomalies) AS nb_anomalies
        FROM DQ_SNAPSHOT
        WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM DQ_SNAPSHOT WHERE snapshot_date < :d)
        GROUP BY rule_id, agence_code""", {"d": d.isoformat()})
    prev_snap["poids"] = prev_snap.rule_id.map(poids)

    reg_dates = ["date_premiere_detection", "date_derniere_detection", "date_correction"]
    registry = db.read(engine, "SELECT * FROM DQ_ANOMALY", dates=reg_dates)
    if not registry.empty and registry.date_derniere_detection.max() > as_of:
        log.warning("Run antérieur au dernier run enregistré : registre des anomalies non mis à jour.")
    else:
        registry = update_registry(registry, detail, as_of)

    first = registry.set_index("anomaly_key").date_premiere_detection
    detail["date_premiere_detection"] = (detail.rule_id + "|" + detail.client_id).map(first)
    detail["anciennete_jours"] = (as_of - detail.date_premiere_detection).dt.days
    alerts = build_alerts(snap, prev_snap, rules, registry, as_of, cfg)
    corrections = build_corrections(df, cfg)
    score = weighted_score(snap)

    stamp = dict(run_id=run_id, snapshot_date=as_of)
    with engine.begin() as conn:
        for t in (db.DQ_SNAPSHOT, db.DQ_SNAPSHOT_CLIENT, db.DQ_DETAIL, db.DQ_ALERT):
            db.delete_snapshot(conn, t, d)
        db.append(conn, db.DQ_SNAPSHOT, snap.assign(**stamp))
        db.append(conn, db.DQ_SNAPSHOT_CLIENT, snap_client.assign(**stamp))
        db.append(conn, db.DQ_DETAIL, detail.assign(**stamp))
        db.append(conn, db.DQ_ALERT, alerts.assign(**stamp))
        db.replace_rows(conn, db.DQ_CORRECTION, corrections.assign(**stamp))
        db.replace_rows(conn, db.DQ_ANOMALY, registry)
        rebuild_dim_snapshot(conn)
        summary = dict(run_id=run_id, snapshot_date=d, nb_clients=len(df), nb_regles=int(snap.rule_id.nunique()),
                       nb_anomalies=len(detail), score_dq=round(score, 4), nb_alertes=len(alerts),
                       nb_corrections=len(corrections), duree_s=round(time.perf_counter() - t0, 2))
        db.append(conn, db.DQ_RUN_LOG, pd.DataFrame([{
            **{k: summary[k] for k in ("run_id", "snapshot_date", "nb_clients", "nb_regles", "nb_anomalies",
                                       "score_dq", "duree_s")},
            "debut": debut, "fin": datetime.now(), "statut": "OK",
            "message": f"{len(alerts)} alerte(s), {len(corrections)} proposition(s) de correction"}]))
    return summary
