-- Module IA-6 : objets SQL de l'assistant Data Quality (base DQ_BANK, SQL Server)
--
--   * V_DQ_KPI_AGENCE : KPI par snapshot x agence x règle (agrégés sur les segments)
--   * V_DQ_REGLES     : référentiel des règles
--   * DQ_LLM_LOG      : journal des échanges avec l'assistant
--   * dq_agent_ro     : login de l'outil SQL de l'agent, SELECT sur les deux vues uniquement
--   * dq_llm_logger   : login de journalisation, INSERT sur DQ_LLM_LOG uniquement
--
-- Exécution (idempotente) : python scripts/ia6_setup_sql.py
-- ou : sqlcmd -S <serveur> -d DQ_BANK -E -v DQ_AGENT_PASSWORD="..." DQ_LOGGER_PASSWORD="..." -i sql/ia6_agent.sql
-- Les vues n'exposent aucune donnée client individuelle : uniquement des volumes agrégés.

CREATE OR ALTER VIEW dbo.V_DQ_REGLES AS
SELECT r.rule_id,
       r.nom          AS regle_nom,
       r.description,
       r.dimension,
       r.domaine,
       r.gravite,
       r.poids,
       r.seuil,
       r.champ,
       r.population,
       r.actif
FROM dbo.DQ_RULE r;
GO

CREATE OR ALTER VIEW dbo.V_DQ_KPI_AGENCE AS
SELECT s.snapshot_date,
       CAST(CASE WHEN s.snapshot_date = (SELECT MAX(snapshot_date) FROM dbo.DQ_SNAPSHOT) THEN 1 ELSE 0 END AS BIT)
                                                        AS est_dernier_snapshot,
       s.agence_code,
       a.agence_nom,
       a.region,
       s.rule_id,
       r.nom                                            AS regle_nom,
       r.domaine,
       r.dimension,
       r.gravite,
       r.poids,
       r.seuil,
       SUM(s.nb_controles)                              AS nb_controles,
       SUM(s.nb_anomalies)                              AS nb_anomalies,
       CAST(1.0 - 1.0 * SUM(s.nb_anomalies) / NULLIF(SUM(s.nb_controles), 0) AS DECIMAL(9, 6))
                                                        AS taux_conformite
FROM dbo.DQ_SNAPSHOT s
JOIN dbo.DQ_RULE r    ON r.rule_id = s.rule_id
JOIN dbo.REF_AGENCE a ON a.agence_code = s.agence_code
GROUP BY s.snapshot_date, s.agence_code, a.agence_nom, a.region, s.rule_id, r.nom, r.domaine, r.dimension,
         r.gravite, r.poids, r.seuil;
GO

IF OBJECT_ID(N'dbo.DQ_LLM_LOG', N'U') IS NULL
CREATE TABLE dbo.DQ_LLM_LOG (
    id          BIGINT IDENTITY(1, 1) PRIMARY KEY,
    ts          DATETIME2(3)   NOT NULL CONSTRAINT DF_DQ_LLM_LOG_ts DEFAULT SYSDATETIME(),
    session_id  NVARCHAR(100)  NULL,
    mode        NVARCHAR(20)   NULL,          -- rag / llm_seul
    modele      NVARCHAR(60)   NULL,
    question    NVARCHAR(2000) NOT NULL,
    sources     NVARCHAR(1000) NULL,          -- documents et vues SQL utilisés, séparés par « ; »
    sql_genere  NVARCHAR(4000) NULL,
    reponse     NVARCHAR(MAX)  NULL,
    latence_ms  INT            NULL,
    feedback    SMALLINT       NULL           -- 1 utile, -1 non utile, NULL sans avis
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_DQ_LLM_LOG_session')
CREATE INDEX IX_DQ_LLM_LOG_session ON dbo.DQ_LLM_LOG (session_id, ts);
GO

-- ---------------------------------------------------------------- Login de l'outil SQL (lecture seule)
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'dq_agent_ro')
    CREATE LOGIN dq_agent_ro WITH PASSWORD = N'$(DQ_AGENT_PASSWORD)', DEFAULT_DATABASE = DQ_BANK, CHECK_POLICY = ON;
ELSE
    ALTER LOGIN dq_agent_ro WITH PASSWORD = N'$(DQ_AGENT_PASSWORD)';
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'dq_agent_ro')
    CREATE USER dq_agent_ro FOR LOGIN dq_agent_ro WITH DEFAULT_SCHEMA = dbo;
GO
GRANT SELECT ON dbo.V_DQ_KPI_AGENCE TO dq_agent_ro;
GRANT SELECT ON dbo.V_DQ_REGLES     TO dq_agent_ro;
-- Défense en profondeur : aucun accès direct aux tables, même si un rôle était ajouté par erreur
DENY SELECT ON dbo.REF_CLIENT  TO dq_agent_ro;
DENY SELECT ON dbo.DQ_DETAIL   TO dq_agent_ro;
DENY SELECT ON dbo.DQ_ANOMALY  TO dq_agent_ro;
DENY SELECT ON dbo.DQ_CORRECTION TO dq_agent_ro;
DENY SELECT ON dbo.DQ_LLM_LOG  TO dq_agent_ro;
GO

-- ---------------------------------------------------------------- Login de journalisation
IF NOT EXISTS (SELECT 1 FROM sys.server_principals WHERE name = N'dq_llm_logger')
    CREATE LOGIN dq_llm_logger WITH PASSWORD = N'$(DQ_LOGGER_PASSWORD)', DEFAULT_DATABASE = DQ_BANK, CHECK_POLICY = ON;
ELSE
    ALTER LOGIN dq_llm_logger WITH PASSWORD = N'$(DQ_LOGGER_PASSWORD)';
GO
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'dq_llm_logger')
    CREATE USER dq_llm_logger FOR LOGIN dq_llm_logger WITH DEFAULT_SCHEMA = dbo;
GO
GRANT INSERT ON dbo.DQ_LLM_LOG TO dq_llm_logger;
GO
