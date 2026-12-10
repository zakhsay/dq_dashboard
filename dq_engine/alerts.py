"""Génération des alertes à partir du snapshot courant, du snapshot précédent et du registre des anomalies."""
import pandas as pd

ALERT_COLS = ["type_alerte", "niveau", "rule_id", "agence_code", "indicateur", "valeur", "seuil",
              "valeur_precedente", "message"]


def weighted_score(snap: pd.DataFrame) -> float:
    """Score DQ pondéré = Σ poids × conformes / Σ poids × contrôles."""
    den = (snap.poids * snap.nb_controles).sum()
    return float((snap.poids * (snap.nb_controles - snap.nb_anomalies)).sum() / den) if den else 1.0


def _score_by(snap: pd.DataFrame, key: str) -> pd.Series:
    s = snap.assign(w_ok=snap.poids * (snap.nb_controles - snap.nb_anomalies), w_ctl=snap.poids * snap.nb_controles)
    g = s.groupby(key)[["w_ok", "w_ctl"]].sum()
    return g.w_ok / g.w_ctl


def _taux_by_rule(snap: pd.DataFrame) -> pd.Series:
    g = snap.groupby("rule_id")[["nb_controles", "nb_anomalies"]].sum()
    g = g[g.nb_controles > 0]
    return 1 - g.nb_anomalies / g.nb_controles


def build_alerts(snap, prev_snap, rules, registry, as_of, cfg) -> pd.DataFrame:
    a_cfg = cfg["alertes"]
    rules_i = rules.set_index("rule_id")
    alerts = []

    def add(type_alerte, niveau, indicateur, valeur, seuil, message, rule_id=None, agence=None, prev=None):
        alerts.append(dict(type_alerte=type_alerte, niveau=niveau, rule_id=rule_id, agence_code=agence,
                           indicateur=indicateur, valeur=round(float(valeur), 4), seuil=seuil,
                           valeur_precedente=None if prev is None or pd.isna(prev) else round(float(prev), 4),
                           message=message))

    # 1. Score global
    score = weighted_score(snap)
    prev_score = weighted_score(prev_snap) if not prev_snap.empty else None
    if score < a_cfg["seuil_global"]:
        add("SEUIL_GLOBAL", "CRITIQUE", "Score DQ global", score, a_cfg["seuil_global"],
            f"Score DQ global à {score:.2%}, sous l'objectif de {a_cfg['seuil_global']:.0%}.", prev=prev_score)

    # 2. Règles sous leur seuil de conformité
    taux = _taux_by_rule(snap)
    taux_prev = _taux_by_rule(prev_snap) if not prev_snap.empty else pd.Series(dtype=float)
    niveau_par_gravite = {"CRITIQUE": "CRITIQUE", "HAUTE": "MAJEURE", "MOYENNE": "MINEURE", "BASSE": "MINEURE"}
    for rid, t in taux.items():
        r = rules_i.loc[rid]
        seuil = r.seuil
        prev = taux_prev.get(rid)
        if t < seuil:
            add("SEUIL_REGLE", niveau_par_gravite[r.gravite], "Taux de conformité", t, seuil,
                f"{r.nom} : conformité {t:.2%} < seuil {seuil:.0%} (gravité {r.gravite_libelle}).",
                rule_id=rid, prev=prev)
        # 3. Dégradation par rapport au snapshot précédent
        if prev is not None and pd.notna(prev) and prev - t > a_cfg["degradation_pts"]:
            add("DEGRADATION_REGLE", "MAJEURE", "Variation taux de conformité", t, a_cfg["degradation_pts"],
                f"{r.nom} : conformité en baisse de {(prev - t) * 100:.2f} pts ({prev:.2%} → {t:.2%}).",
                rule_id=rid, prev=prev)

    # 4. Agences sous le seuil
    sc_ag = _score_by(snap, "agence_code")
    sc_ag_prev = _score_by(prev_snap, "agence_code") if not prev_snap.empty else pd.Series(dtype=float)
    for ag, s in sc_ag.items():
        if s < a_cfg["seuil_agence"]:
            niveau = "CRITIQUE" if s < a_cfg["seuil_agence"] - 0.03 else "MAJEURE"
            add("SEUIL_AGENCE", niveau, "Score DQ agence", s, a_cfg["seuil_agence"],
                f"Agence {ag} : score DQ {s:.2%} < seuil {a_cfg['seuil_agence']:.0%}.",
                agence=ag, prev=sc_ag_prev.get(ag))

    # 5. Anomalies critiques ouvertes depuis trop longtemps
    if not registry.empty:
        crit = rules.loc[rules.gravite == "CRITIQUE", "rule_id"]
        ouv = registry[(registry.statut == "OUVERTE") & registry.rule_id.isin(crit)]
        age = (as_of - ouv.date_premiere_detection).dt.days
        vieilles = ouv[age > a_cfg["anciennete_critique_jours"]]
        for rid, n in vieilles.groupby("rule_id").size().items():
            add("ANCIENNETE", "CRITIQUE", "Anomalies critiques anciennes", n, a_cfg["anciennete_critique_jours"],
                f"{rules_i.loc[rid].nom} : {n} anomalie(s) ouverte(s) depuis plus de "
                f"{a_cfg['anciennete_critique_jours']} jours.", rule_id=rid)

    return pd.DataFrame(alerts, columns=ALERT_COLS)
