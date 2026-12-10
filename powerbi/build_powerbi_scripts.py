"""Source unique des mesures DAX et des relations du modèle Power BI.

Génère :
  - mesures.tmdl   : à coller dans la vue TMDL de Power BI Desktop (crée la table _Mesures avec formats et dossiers)
  - relations.tmdl : relations du modèle en étoile (vue TMDL)
  - mesures.dax    : alternative pour la vue de requête DAX (DEFINE MEASURE ... puis « Mettre à jour le modèle »)

Usage : python powerbi/build_powerbi_scripts.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent
TABLE = "_Mesures"

OBJECTIF_SCORE = 0.985   # = alertes.seuil_global dans config.yaml
SEUIL_AGENCE = 0.97      # = alertes.seuil_agence dans config.yaml
VERT, ORANGE, ROUGE, ROUGE_ORANGE = "#1E8E5A", "#E0A100", "#C0392B", "#E67E22"

AT_D = "DIM_SNAPSHOT[snapshot_date] = d"   # filtre « au snapshot courant »

# (nom, dossier, format, expression)
MEASURES = [
    # ---------------------------------------------------------------- 1. Snapshot
    ("Date Snapshot", "1. Snapshot", "dd/mm/yyyy", "MAX ( DIM_SNAPSHOT[snapshot_date] )"),
    ("Date Snapshot Précédent", "1. Snapshot", "dd/mm/yyyy", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( MAX ( DIM_SNAPSHOT[snapshot_date] ), REMOVEFILTERS ( DIM_SNAPSHOT ), DIM_SNAPSHOT[snapshot_date] < d )"""),
    ("Date Premier Snapshot", "1. Snapshot", "dd/mm/yyyy",
     "CALCULATE ( MIN ( DIM_SNAPSHOT[snapshot_date] ), REMOVEFILTERS ( DIM_SNAPSHOT ) )"),
    ("Titre Situation", "1. Snapshot", None, '"Situation au " & FORMAT ( [Date Snapshot], "dd/mm/yyyy" )'),
    # filtres de visuel (= 1) pour n'afficher que les lignes du snapshot courant dans les tableaux détaillés
    ("Filtre Détail Snapshot Courant", "1. Snapshot", "0", "INT ( MAX ( DQ_DETAIL[snapshot_date] ) = [Date Snapshot] )"),
    ("Filtre Alerte Snapshot Courant", "1. Snapshot", "0", "INT ( MAX ( DQ_ALERT[snapshot_date] ) = [Date Snapshot] )"),

    # ---------------------------------------------------------------- 2. Volumes
    ("Nb Contrôles", "2. Volumes", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( SUM ( DQ_SNAPSHOT[nb_controles] ), {AT_D} )"""),
    ("Nb Anomalies", "2. Volumes", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( SUM ( DQ_SNAPSHOT[nb_anomalies] ), {AT_D} )"""),
    ("Nb Conformes", "2. Volumes", "#,0", "[Nb Contrôles] - [Nb Anomalies]"),
    ("Nb Anomalies Critiques", "2. Volumes", "#,0",
     'CALCULATE ( [Nb Anomalies], DQ_RULE[gravite] = "CRITIQUE" ) + 0'),
    ("Nb Règles Contrôlées", "2. Volumes", "0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( DISTINCTCOUNT ( DQ_SNAPSHOT[rule_id] ), {AT_D} )"""),
    ("Nb Règles Sous Seuil", "2. Volumes", "0", """
COUNTROWS (
    FILTER (
        VALUES ( DQ_RULE[rule_id] ),
        [Nb Contrôles] > 0 && [Taux Conformité] < CALCULATE ( MAX ( DQ_RULE[seuil] ) )
    )
) + 0"""),
    ("Nb Anomalies (détail)", "2. Volumes", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( COUNTROWS ( DQ_DETAIL ), {AT_D} )"""),

    # ---------------------------------------------------------------- 3. Scores
    ("Taux Conformité", "3. Scores", "0.00%", "DIVIDE ( [Nb Conformes], [Nb Contrôles] )"),
    ("Taux Anomalies", "3. Scores", "0.00%", "DIVIDE ( [Nb Anomalies], [Nb Contrôles] )"),
    ("Score DQ", "3. Scores", "0.00%", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE (
        DIVIDE (
            SUMX ( DQ_SNAPSHOT, RELATED ( DQ_RULE[poids] ) * ( DQ_SNAPSHOT[nb_controles] - DQ_SNAPSHOT[nb_anomalies] ) ),
            SUMX ( DQ_SNAPSHOT, RELATED ( DQ_RULE[poids] ) * DQ_SNAPSHOT[nb_controles] )
        ),
        {AT_D}
    )"""),
    *[(f"Score {dim}", "3. Scores", "0.00%", f'CALCULATE ( [Score DQ], DQ_RULE[dimension] = "{dim}" )')
      for dim in ["Complétude", "Validité", "Unicité", "Cohérence", "Conformité"]],
    *[(f"Score {dom}", "3. Scores", "0.00%", f'CALCULATE ( [Score DQ], DQ_RULE[domaine] = "{dom}" )')
      for dom in ["Identité", "Réglementaire", "Contacts"]],
    ("Objectif Score", "3. Scores", "0.0%", str(OBJECTIF_SCORE)),
    ("Écart Objectif (pts)", "3. Scores", "+0.00;-0.00;0.00", "( [Score DQ] - [Objectif Score] ) * 100"),
    ("Seuil Règle", "3. Scores", "0%", "IF ( HASONEVALUE ( DQ_RULE[rule_id] ), MAX ( DQ_RULE[seuil] ) )"),
    ("Écart Seuil Règle (pts)", "3. Scores", "+0.00;-0.00;0.00",
     "IF ( HASONEVALUE ( DQ_RULE[rule_id] ), ( [Taux Conformité] - [Seuil Règle] ) * 100 )"),

    # ---------------------------------------------------------------- 4. Évolution
    ("Score DQ Précédent", "4. Évolution", "0.00%", """
VAR p = [Date Snapshot Précédent]
RETURN
    IF ( NOT ISBLANK ( p ), CALCULATE ( [Score DQ], REMOVEFILTERS ( DIM_SNAPSHOT ), DIM_SNAPSHOT[snapshot_date] = p ) )"""),
    ("Évolution Score (pts)", "4. Évolution", "+0.00;-0.00;0.00",
     "IF ( NOT ISBLANK ( [Score DQ Précédent] ), ( [Score DQ] - [Score DQ Précédent] ) * 100 )"),
    ("Score DQ Initial", "4. Évolution", "0.00%", """
VAR p0 = [Date Premier Snapshot]
RETURN
    CALCULATE ( [Score DQ], REMOVEFILTERS ( DIM_SNAPSHOT ), DIM_SNAPSHOT[snapshot_date] = p0 )"""),
    ("Progression Depuis Origine (pts)", "4. Évolution", "+0.00;-0.00;0.00",
     "( [Score DQ] - [Score DQ Initial] ) * 100"),
    ("Taux Conformité Précédent", "4. Évolution", "0.00%", """
VAR p = [Date Snapshot Précédent]
RETURN
    IF ( NOT ISBLANK ( p ), CALCULATE ( [Taux Conformité], REMOVEFILTERS ( DIM_SNAPSHOT ), DIM_SNAPSHOT[snapshot_date] = p ) )"""),
    ("Évolution Taux (pts)", "4. Évolution", "+0.00;-0.00;0.00",
     "IF ( NOT ISBLANK ( [Taux Conformité Précédent] ), ( [Taux Conformité] - [Taux Conformité Précédent] ) * 100 )"),
    ("Nb Anomalies Précédent", "4. Évolution", "#,0", """
VAR p = [Date Snapshot Précédent]
RETURN
    IF ( NOT ISBLANK ( p ), CALCULATE ( [Nb Anomalies], REMOVEFILTERS ( DIM_SNAPSHOT ), DIM_SNAPSHOT[snapshot_date] = p ) )"""),
    ("Évolution Anomalies", "4. Évolution", "+#,0;-#,0;0",
     "IF ( NOT ISBLANK ( [Nb Anomalies Précédent] ), [Nb Anomalies] - [Nb Anomalies Précédent] )"),
    ("Évolution Anomalies %", "4. Évolution", "+0.0%;-0.0%;0.0%",
     "DIVIDE ( [Évolution Anomalies], [Nb Anomalies Précédent] )"),
    ("Libellé Évolution Score", "4. Évolution", None, """
VAR e = [Évolution Score (pts)]
RETURN
    IF (
        ISBLANK ( e ),
        "Premier snapshot",
        FORMAT ( e, "+0.00;-0.00;0.00" ) & " pts vs " & FORMAT ( [Date Snapshot Précédent], "mmm yyyy" )
    )"""),

    # ---------------------------------------------------------------- 5. Clients
    ("Nb Clients", "5. Clients", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( SUM ( DQ_SNAPSHOT_CLIENT[nb_clients] ), {AT_D} )"""),
    ("Nb Clients avec Anomalie", "5. Clients", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( SUM ( DQ_SNAPSHOT_CLIENT[nb_clients_ko] ), {AT_D} )"""),
    ("Nb Clients Anomalie Critique", "5. Clients", "#,0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( SUM ( DQ_SNAPSHOT_CLIENT[nb_clients_ko_critique] ), {AT_D} )"""),
    ("% Clients Conformes", "5. Clients", "0.0%", "1 - DIVIDE ( [Nb Clients avec Anomalie], [Nb Clients] )"),
    ("% Clients Anomalie Critique", "5. Clients", "0.00%",
     "DIVIDE ( [Nb Clients Anomalie Critique], [Nb Clients] )"),
    ("Anomalies par Client Concerné", "5. Clients", "0.00", f"""
VAR d = [Date Snapshot]
RETURN
    DIVIDE ( CALCULATE ( SUM ( DQ_SNAPSHOT_CLIENT[nb_anomalies] ), {AT_D} ), [Nb Clients avec Anomalie] )"""),

    # ---------------------------------------------------------------- 6. Cycle de vie (DQ_ANOMALY)
    ("Anomalies Ouvertes", "6. Cycle de vie", "#,0", """
VAR d = [Date Snapshot]
RETURN
    COUNTROWS (
        FILTER (
            DQ_ANOMALY,
            DQ_ANOMALY[date_premiere_detection] <= d
                && ( ISBLANK ( DQ_ANOMALY[date_correction] ) || DQ_ANOMALY[date_correction] > d )
        )
    ) + 0"""),
    ("Anomalies Corrigées (cumul)", "6. Cycle de vie", "#,0", """
VAR d = [Date Snapshot]
RETURN
    COUNTROWS (
        FILTER ( DQ_ANOMALY, NOT ISBLANK ( DQ_ANOMALY[date_correction] ) && DQ_ANOMALY[date_correction] <= d )
    ) + 0"""),
    ("Anomalies Corrigées (période)", "6. Cycle de vie", "#,0", """
VAR d = [Date Snapshot]
VAR p = [Date Snapshot Précédent]
RETURN
    COUNTROWS (
        FILTER (
            DQ_ANOMALY,
            NOT ISBLANK ( DQ_ANOMALY[date_correction] )
                && DQ_ANOMALY[date_correction] > p
                && DQ_ANOMALY[date_correction] <= d
        )
    ) + 0"""),
    ("Nouvelles Anomalies (période)", "6. Cycle de vie", "#,0", """
VAR d = [Date Snapshot]
VAR p = [Date Snapshot Précédent]
RETURN
    COUNTROWS (
        FILTER ( DQ_ANOMALY, DQ_ANOMALY[date_premiere_detection] > p && DQ_ANOMALY[date_premiere_detection] <= d )
    ) + 0"""),
    ("Taux de Correction", "6. Cycle de vie", "0.0%", """
DIVIDE ( [Anomalies Corrigées (cumul)], [Anomalies Corrigées (cumul)] + [Anomalies Ouvertes] )"""),
    ("Délai Moyen de Correction (j)", "6. Cycle de vie", "0", """
VAR d = [Date Snapshot]
RETURN
    AVERAGEX (
        FILTER ( DQ_ANOMALY, NOT ISBLANK ( DQ_ANOMALY[date_correction] ) && DQ_ANOMALY[date_correction] <= d ),
        DATEDIFF ( DQ_ANOMALY[date_premiere_detection], DQ_ANOMALY[date_correction], DAY )
    )"""),
    ("Âge Moyen Anomalies Ouvertes (j)", "6. Cycle de vie", "0", """
VAR d = [Date Snapshot]
RETURN
    AVERAGEX (
        FILTER (
            DQ_ANOMALY,
            DQ_ANOMALY[date_premiere_detection] <= d
                && ( ISBLANK ( DQ_ANOMALY[date_correction] ) || DQ_ANOMALY[date_correction] > d )
        ),
        DATEDIFF ( DQ_ANOMALY[date_premiere_detection], d, DAY )
    )"""),
    ("Anomalies Ouvertes +90 j", "6. Cycle de vie", "#,0", """
VAR d = [Date Snapshot]
RETURN
    COUNTROWS (
        FILTER (
            DQ_ANOMALY,
            ( ISBLANK ( DQ_ANOMALY[date_correction] ) || DQ_ANOMALY[date_correction] > d )
                && DQ_ANOMALY[date_premiere_detection] <= d - 90
        )
    ) + 0"""),

    # ---------------------------------------------------------------- 7. Alertes & corrections
    ("Nb Alertes", "7. Alertes et corrections", "0", f"""
VAR d = [Date Snapshot]
RETURN
    CALCULATE ( COUNTROWS ( DQ_ALERT ), {AT_D} ) + 0"""),
    ("Nb Alertes Critiques", "7. Alertes et corrections", "0",
     'CALCULATE ( [Nb Alertes], DQ_ALERT[niveau] = "CRITIQUE" )'),
    ("Nb Alertes Majeures", "7. Alertes et corrections", "0",
     'CALCULATE ( [Nb Alertes], DQ_ALERT[niveau] = "MAJEURE" )'),
    ("Nb Corrections Proposées", "7. Alertes et corrections", "#,0", "COUNTROWS ( DQ_CORRECTION ) + 0"),
    ("Nb Corrections Automatisables", "7. Alertes et corrections", "#,0",
     "CALCULATE ( COUNTROWS ( DQ_CORRECTION ), DQ_CORRECTION[auto_applicable] = TRUE () ) + 0"),
    ("% Corrections Automatisables", "7. Alertes et corrections", "0.0%",
     "DIVIDE ( [Nb Corrections Automatisables], [Nb Corrections Proposées] )"),
    ("Nb Doublons à Fusionner", "7. Alertes et corrections", "#,0",
     'CALCULATE ( COUNTROWS ( DQ_CORRECTION ), DQ_CORRECTION[type_correction] = "FUSION_DOUBLON" ) + 0'),

    # ---------------------------------------------------------------- 8. Agences
    ("Seuil Agence", "8. Agences", "0%", str(SEUIL_AGENCE)),
    ("Rang Agence", "8. Agences", "0", """
IF (
    HASONEVALUE ( REF_AGENCE[agence_code] ),
    RANKX ( ALLSELECTED ( REF_AGENCE ), [Score DQ], , DESC, DENSE )
)"""),
    ("Nb Agences Sous Seuil", "8. Agences", "0", """
COUNTROWS ( FILTER ( VALUES ( REF_AGENCE[agence_code] ), [Score DQ] < [Seuil Agence] ) ) + 0"""),
    ("Agence Meilleur Score", "8. Agences", None, """
VAR t = FILTER ( ADDCOLUMNS ( VALUES ( REF_AGENCE[agence_nom] ), "@s", [Score DQ] ), NOT ISBLANK ( [@s] ) )
RETURN
    MAXX ( TOPN ( 1, t, [@s], DESC ), REF_AGENCE[agence_nom] )"""),
    ("Agence Score le Plus Faible", "8. Agences", None, """
VAR t = FILTER ( ADDCOLUMNS ( VALUES ( REF_AGENCE[agence_nom] ), "@s", [Score DQ] ), NOT ISBLANK ( [@s] ) )
RETURN
    MAXX ( TOPN ( 1, t, [@s], ASC ), REF_AGENCE[agence_nom] )"""),

    # ---------------------------------------------------------------- 9. Mise en forme
    ("Couleur Score", "9. Mise en forme", None, f"""
VAR s = [Score DQ]
RETURN
    SWITCH ( TRUE (), ISBLANK ( s ), BLANK (), s >= [Objectif Score], "{VERT}", s >= [Seuil Agence], "{ORANGE}", "{ROUGE}" )"""),
    ("Couleur Taux Règle", "9. Mise en forme", None, f"""
VAR t = [Taux Conformité]
VAR s = [Seuil Règle]
RETURN
    SWITCH ( TRUE (), ISBLANK ( t ) || ISBLANK ( s ), BLANK (), t >= s, "{VERT}", t >= s - 0.02, "{ORANGE}", "{ROUGE}" )"""),
    ("Couleur Évolution", "9. Mise en forme", None, f"""
VAR e = [Évolution Score (pts)]
RETURN
    SWITCH ( TRUE (), ISBLANK ( e ), BLANK (), e >= 0, "{VERT}", "{ROUGE}" )"""),
    ("Couleur Niveau Alerte", "9. Mise en forme", None, f"""
SWITCH (
    SELECTEDVALUE ( DQ_ALERT[niveau] ),
    "CRITIQUE", "{ROUGE}",
    "MAJEURE", "{ROUGE_ORANGE}",
    "MINEURE", "{ORANGE}"
)"""),
    ("Statut Règle", "9. Mise en forme", None, """
IF ( HASONEVALUE ( DQ_RULE[rule_id] ), IF ( [Taux Conformité] >= [Seuil Règle], "✔ Conforme", "✖ Sous seuil" ) )"""),
]

# (table de faits, colonne, dimension, colonne) — relations 1:* à sens unique
RELATIONS = [
    *[(f, "snapshot_date", "DIM_SNAPSHOT", "snapshot_date")
      for f in ["DQ_SNAPSHOT", "DQ_SNAPSHOT_CLIENT", "DQ_DETAIL", "DQ_ALERT"]],
    *[(f, "rule_id", "DQ_RULE", "rule_id")
      for f in ["DQ_SNAPSHOT", "DQ_DETAIL", "DQ_ANOMALY", "DQ_ALERT", "DQ_CORRECTION"]],
    *[(f, "agence_code", "REF_AGENCE", "agence_code")
      for f in ["DQ_SNAPSHOT", "DQ_SNAPSHOT_CLIENT", "DQ_DETAIL", "DQ_ANOMALY", "DQ_ALERT", "DQ_CORRECTION"]],
    *[(f, "segment", "DIM_SEGMENT", "segment")
      for f in ["DQ_SNAPSHOT", "DQ_SNAPSHOT_CLIENT", "DQ_DETAIL", "DQ_ANOMALY"]],
]


def _indent(expr: str, tabs: int) -> str:
    return "\n".join("\t" * tabs + line if line.strip() else "" for line in expr.strip("\n").splitlines())


def build_tmdl() -> str:
    lines = ["createOrReplace", "", f"\ttable {TABLE}", ""]
    for name, folder, fmt, expr in MEASURES:
        expr = expr.strip("\n")
        if "\n" in expr:
            lines += [f"\t\tmeasure '{name}' = ```", _indent(expr, 4), "\t\t\t\t```"]
        else:
            lines.append(f"\t\tmeasure '{name}' = {expr}")
        if fmt:
            lines.append(f"\t\t\tformatString: {fmt}")
        lines += [f"\t\t\tdisplayFolder: {folder}", ""]
    lines += [
        "\t\tcolumn Valeur",
        "\t\t\tdataType: int64",
        "\t\t\tisHidden",
        "\t\t\tformatString: 0",
        "\t\t\tisNameInferred",
        "\t\t\tsourceColumn: [Valeur]",
        "",
        f"\t\tpartition {TABLE} = calculated",
        "\t\t\tmode: import",
        '\t\t\tsource = ROW ( "Valeur", 0 )',
        "",
    ]
    return "\n".join(lines)


def build_relations_tmdl() -> str:
    lines = ["createOrReplace", ""]
    for f, fc, d, dc in RELATIONS:
        lines += [f"\trelationship rel_{f}_{d}", f"\t\tfromColumn: {f}.{fc}", f"\t\ttoColumn: {d}.{dc}", ""]
    return "\n".join(lines)


def build_dax() -> str:
    lines = [f"// Prérequis : une table '{TABLE}' (Accueil > Entrer des données > nom : {TABLE}).",
             "// Vue de requête DAX : coller, exécuter, puis « Mettre à jour le modèle avec les modifications ».",
             "// Les formats et dossiers d'affichage sont à définir ensuite (ou utiliser mesures.tmdl).", "",
             "DEFINE"]
    for name, folder, fmt, expr in MEASURES:
        lines += [f"\t// {folder}" + (f" | format : {fmt}" if fmt else ""),
                  f"\tMEASURE '{TABLE}'[{name}] =", _indent(expr, 2), ""]
    lines += ["EVALUATE", "\tROW (", '\t\t"Date", [Date Snapshot],', '\t\t"Score DQ", [Score DQ],',
              '\t\t"Anomalies", [Nb Anomalies],', '\t\t"Clients", [Nb Clients],', '\t\t"Alertes", [Nb Alertes]',
              "\t)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    (OUT / "mesures.tmdl").write_text(build_tmdl(), encoding="utf-8")
    (OUT / "relations.tmdl").write_text(build_relations_tmdl(), encoding="utf-8")
    (OUT / "mesures.dax").write_text(build_dax(), encoding="utf-8")
    print(f"{len(MEASURES)} mesures, {len(RELATIONS)} relations -> {OUT}")
