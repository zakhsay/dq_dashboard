-- Requêtes de contrôle et d'analyse (SQL Server, base DQ_BANK)
-- Utiles pour valider les chiffres du tableau de bord Power BI.

-- 1. Historique des exécutions
SELECT run_id, snapshot_date, nb_clients, nb_anomalies, score_dq, duree_s, message
FROM DQ_RUN_LOG ORDER BY snapshot_date;

-- 2. Score DQ pondéré par snapshot (= mesure [Score DQ])
SELECT s.snapshot_date,
       SUM(r.poids * (s.nb_controles - s.nb_anomalies)) / SUM(r.poids * s.nb_controles) AS score_dq,
       SUM(s.nb_anomalies) AS nb_anomalies
FROM DQ_SNAPSHOT s JOIN DQ_RULE r ON r.rule_id = s.rule_id
GROUP BY s.snapshot_date ORDER BY s.snapshot_date;

-- 3. Taux de conformité par règle au dernier snapshot, comparé au seuil
DECLARE @d DATE = (SELECT MAX(snapshot_date) FROM DQ_SNAPSHOT);
SELECT r.domaine, r.rule_id, r.nom, r.gravite, r.seuil,
       SUM(s.nb_controles) AS nb_controles, SUM(s.nb_anomalies) AS nb_anomalies,
       1.0 - 1.0 * SUM(s.nb_anomalies) / NULLIF(SUM(s.nb_controles), 0) AS taux_conformite
FROM DQ_SNAPSHOT s JOIN DQ_RULE r ON r.rule_id = s.rule_id
WHERE s.snapshot_date = @d
GROUP BY r.domaine, r.rule_id, r.nom, r.gravite, r.seuil
ORDER BY taux_conformite;

-- 4. Score par dimension et par agence au dernier snapshot
SELECT a.agence_nom, r.dimension,
       SUM(r.poids * (s.nb_controles - s.nb_anomalies)) / SUM(r.poids * s.nb_controles) AS score
FROM DQ_SNAPSHOT s
JOIN DQ_RULE r ON r.rule_id = s.rule_id
JOIN REF_AGENCE a ON a.agence_code = s.agence_code
WHERE s.snapshot_date = (SELECT MAX(snapshot_date) FROM DQ_SNAPSHOT)
GROUP BY a.agence_nom, r.dimension
ORDER BY a.agence_nom, r.dimension;

-- 5. Liste de travail : anomalies critiques ouvertes les plus anciennes
SELECT TOP 100 d.client_id, d.agence_code, r.nom AS regle, d.champ, d.valeur,
       d.date_premiere_detection, d.anciennete_jours
FROM DQ_DETAIL d JOIN DQ_RULE r ON r.rule_id = d.rule_id
WHERE d.snapshot_date = (SELECT MAX(snapshot_date) FROM DQ_DETAIL) AND r.gravite = 'CRITIQUE'
ORDER BY d.anciennete_jours DESC;

-- 6. Cycle de vie : délai moyen de correction par règle
SELECT rule_id,
       SUM(CASE WHEN statut = 'OUVERTE' THEN 1 ELSE 0 END) AS ouvertes,
       SUM(CASE WHEN statut = 'CORRIGEE' THEN 1 ELSE 0 END) AS corrigees,
       AVG(CASE WHEN statut = 'CORRIGEE'
                THEN DATEDIFF(DAY, date_premiere_detection, date_correction) * 1.0 END) AS delai_moyen_j
FROM DQ_ANOMALY GROUP BY rule_id ORDER BY ouvertes DESC;

-- 7. Fiche client : toutes les anomalies d'un client au dernier snapshot
SELECT c.*, d.rule_id, d.valeur
FROM REF_CLIENT c
LEFT JOIN DQ_DETAIL d ON d.client_id = c.client_id
     AND d.snapshot_date = (SELECT MAX(snapshot_date) FROM DQ_DETAIL)
WHERE c.client_id = 'C00000042';

-- 8. Alertes du dernier snapshot
SELECT niveau, type_alerte, rule_id, agence_code, message
FROM DQ_ALERT WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM DQ_ALERT)
ORDER BY CASE niveau WHEN 'CRITIQUE' THEN 1 WHEN 'MAJEURE' THEN 2 ELSE 3 END;
