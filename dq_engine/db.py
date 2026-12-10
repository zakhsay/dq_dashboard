"""Connexion à la base et définition du schéma (source + tables d'historisation DQ)."""
import urllib.parse
from datetime import date

import pandas as pd
from sqlalchemy import (
    BigInteger, Boolean, Column, Date, DateTime, Float, Index, Integer, MetaData,
    SmallInteger, Table, Unicode, create_engine, delete, text,
)
from sqlalchemy.schema import CreateIndex, CreateTable

from .config import ROOT

metadata = MetaData()

# ----------------------------------------------------------------- Sources
REF_AGENCE = Table(
    "REF_AGENCE", metadata,
    Column("agence_code", Unicode(10), primary_key=True),
    Column("agence_nom", Unicode(80)),
    Column("ville", Unicode(50)),
    Column("gouvernorat", Unicode(50)),
    Column("region", Unicode(30)),
    Column("latitude", Float),
    Column("longitude", Float),
)

REF_CLIENT = Table(
    "REF_CLIENT", metadata,
    Column("client_id", Unicode(12), primary_key=True),
    Column("type_client", Unicode(2)),          # PP / PM
    Column("segment", Unicode(30)),
    Column("agence_code", Unicode(10)),
    Column("date_creation", Date),
    Column("civilite", Unicode(5)),
    Column("nom", Unicode(80)),
    Column("prenom", Unicode(80)),
    Column("sexe", Unicode(1)),
    Column("date_naissance", Date),
    Column("raison_sociale", Unicode(150)),
    Column("forme_juridique", Unicode(10)),
    Column("nationalite", Unicode(2)),
    Column("pays_residence", Unicode(2)),
    Column("statut_residence", Unicode(15)),
    Column("type_piece", Unicode(15)),
    Column("num_piece", Unicode(30)),
    Column("date_expiration_piece", Date),
    Column("telephone", Unicode(30)),
    Column("email", Unicode(120)),
    Column("adresse", Unicode(150)),
    Column("ville", Unicode(50)),
    Column("code_postal", Unicode(10)),
    Column("profession", Unicode(50)),
    Column("niveau_risque", Unicode(10)),
    Column("is_pep", SmallInteger),
    Column("fatca_statut", Unicode(15)),
    Column("date_dernier_kyc", Date),
)

# -------------------------------------------------------------- Référentiels DQ
DQ_RULE = Table(
    "DQ_RULE", metadata,
    Column("rule_id", Unicode(30), primary_key=True),
    Column("nom", Unicode(120)),
    Column("description", Unicode(400)),
    Column("dimension", Unicode(20)),
    Column("domaine", Unicode(20)),
    Column("gravite", Unicode(10)),
    Column("gravite_libelle", Unicode(10)),
    Column("gravite_ordre", SmallInteger),
    Column("poids", Float),
    Column("seuil", Float),                      # taux de conformité minimal attendu
    Column("champ", Unicode(40)),
    Column("population", Unicode(120)),
    Column("actif", Boolean),
)

DIM_SEGMENT = Table(
    "DIM_SEGMENT", metadata,
    Column("segment", Unicode(30), primary_key=True),
    Column("type_client", Unicode(2)),
    Column("libelle_type", Unicode(30)),
    Column("ordre", SmallInteger),
)

DIM_SNAPSHOT = Table(
    "DIM_SNAPSHOT", metadata,
    Column("snapshot_date", Date, primary_key=True),
    Column("annee", SmallInteger),
    Column("mois", SmallInteger),
    Column("libelle_mois", Unicode(20)),
    Column("ordre", Integer),
    Column("est_dernier", Boolean),
)

# -------------------------------------------------------------- Historisation
DQ_RUN_LOG = Table(
    "DQ_RUN_LOG", metadata,
    Column("run_id", Unicode(40), primary_key=True),
    Column("snapshot_date", Date),
    Column("debut", DateTime),
    Column("fin", DateTime),
    Column("duree_s", Float),
    Column("statut", Unicode(10)),
    Column("nb_clients", Integer),
    Column("nb_regles", Integer),
    Column("nb_anomalies", Integer),
    Column("score_dq", Float),
    Column("message", Unicode(400)),
)

DQ_SNAPSHOT = Table(
    "DQ_SNAPSHOT", metadata,
    Column("snapshot_id", BigInteger, primary_key=True, autoincrement=True),
    Column("run_id", Unicode(40)),
    Column("snapshot_date", Date, nullable=False),
    Column("rule_id", Unicode(30), nullable=False),
    Column("agence_code", Unicode(10)),
    Column("segment", Unicode(30)),
    Column("type_client", Unicode(2)),
    Column("nb_controles", Integer),
    Column("nb_anomalies", Integer),
    Index("IX_DQ_SNAPSHOT_date_rule", "snapshot_date", "rule_id"),
)

DQ_SNAPSHOT_CLIENT = Table(
    "DQ_SNAPSHOT_CLIENT", metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("run_id", Unicode(40)),
    Column("snapshot_date", Date, nullable=False),
    Column("agence_code", Unicode(10)),
    Column("segment", Unicode(30)),
    Column("type_client", Unicode(2)),
    Column("nb_clients", Integer),
    Column("nb_clients_ko", Integer),
    Column("nb_clients_ko_critique", Integer),
    Column("nb_anomalies", Integer),
    Index("IX_DQ_SNAPSHOT_CLIENT_date", "snapshot_date"),
)

DQ_DETAIL = Table(
    "DQ_DETAIL", metadata,
    Column("detail_id", BigInteger, primary_key=True, autoincrement=True),
    Column("run_id", Unicode(40)),
    Column("snapshot_date", Date, nullable=False),
    Column("rule_id", Unicode(30), nullable=False),
    Column("client_id", Unicode(12), nullable=False),
    Column("agence_code", Unicode(10)),
    Column("segment", Unicode(30)),
    Column("type_client", Unicode(2)),
    Column("champ", Unicode(40)),
    Column("valeur", Unicode(255)),
    Column("date_premiere_detection", Date),
    Column("anciennete_jours", Integer),
    Index("IX_DQ_DETAIL_date_rule", "snapshot_date", "rule_id"),
    Index("IX_DQ_DETAIL_client", "client_id"),
)

# Cycle de vie de chaque anomalie (règle x client) : ouverture, détections, correction
DQ_ANOMALY = Table(
    "DQ_ANOMALY", metadata,
    Column("anomaly_key", Unicode(50), primary_key=True),
    Column("rule_id", Unicode(30)),
    Column("client_id", Unicode(12)),
    Column("agence_code", Unicode(10)),
    Column("segment", Unicode(30)),
    Column("date_premiere_detection", Date),
    Column("date_derniere_detection", Date),
    Column("date_correction", Date),
    Column("statut", Unicode(10)),               # OUVERTE / CORRIGEE
    Column("nb_detections", Integer),
)

DQ_ALERT = Table(
    "DQ_ALERT", metadata,
    Column("alert_id", BigInteger, primary_key=True, autoincrement=True),
    Column("run_id", Unicode(40)),
    Column("snapshot_date", Date),
    Column("type_alerte", Unicode(30)),
    Column("niveau", Unicode(10)),               # CRITIQUE / MAJEURE / MINEURE
    Column("rule_id", Unicode(30)),
    Column("agence_code", Unicode(10)),
    Column("indicateur", Unicode(60)),
    Column("valeur", Float),
    Column("seuil", Float),
    Column("valeur_precedente", Float),
    Column("message", Unicode(400)),
)

# Propositions de nettoyage (dernier run uniquement)
DQ_CORRECTION = Table(
    "DQ_CORRECTION", metadata,
    Column("correction_id", BigInteger, primary_key=True, autoincrement=True),
    Column("run_id", Unicode(40)),
    Column("snapshot_date", Date),
    Column("client_id", Unicode(12)),
    Column("agence_code", Unicode(10)),
    Column("rule_id", Unicode(30)),
    Column("champ", Unicode(40)),
    Column("valeur_actuelle", Unicode(255)),
    Column("valeur_proposee", Unicode(255)),
    Column("type_correction", Unicode(30)),
    Column("auto_applicable", Boolean),
    Column("statut", Unicode(12)),               # PROPOSEE / APPLIQUEE
)

SEGMENTS = [
    ("Particulier", "PP", "Personne physique", 1),
    ("Premium", "PP", "Personne physique", 2),
    ("Professionnel", "PP", "Personne physique", 3),
    ("PME", "PM", "Personne morale", 4),
    ("Grande Entreprise", "PM", "Personne morale", 5),
]


def get_engine(cfg: dict):
    db = cfg["database"]
    if db["backend"] == "mssql":
        m = db["mssql"]
        _ensure_mssql_database(m)
        odbc = (f"DRIVER={{{m['driver']}}};SERVER={m['server']};DATABASE={m['database']};"
                "Trusted_Connection=yes;")
        return create_engine("mssql+pyodbc:///?odbc_connect=" + urllib.parse.quote_plus(odbc),
                             fast_executemany=True)
    if db["backend"] == "sqlite":
        path = ROOT / db["sqlite"]["path"]
        path.parent.mkdir(parents=True, exist_ok=True)
        return create_engine(f"sqlite:///{path}")
    raise ValueError(f"backend inconnu : {db['backend']}")


def _ensure_mssql_database(m: dict) -> None:
    import pyodbc
    conn = pyodbc.connect(f"DRIVER={{{m['driver']}}};SERVER={m['server']};DATABASE=master;"
                          "Trusted_Connection=yes;", autocommit=True)
    try:
        conn.execute(f"IF DB_ID(N'{m['database']}') IS NULL CREATE DATABASE [{m['database']}]")
    finally:
        conn.close()


def init_schema(engine, reset: bool = False) -> None:
    if reset:
        metadata.drop_all(engine)
    metadata.create_all(engine)
    with engine.begin() as conn:
        conn.execute(delete(DIM_SEGMENT))
        conn.execute(DIM_SEGMENT.insert(), [
            dict(segment=s, type_client=t, libelle_type=l, ordre=o) for s, t, l, o in SEGMENTS])


def ddl(dialect_name: str = "mssql") -> str:
    from sqlalchemy.dialects import mssql, sqlite
    dialect = {"mssql": mssql.dialect(), "sqlite": sqlite.dialect()}[dialect_name]
    if dialect_name == "mssql":
        dialect.server_version_info = (16, 0)   # SQL Server 2022+ : types DATE / NVARCHAR(max)
        dialect._setup_version_attributes()
    parts = []
    for t in metadata.sorted_tables:
        parts.append(str(CreateTable(t).compile(dialect=dialect)).strip() + ";")
        parts += [str(CreateIndex(i).compile(dialect=dialect)).strip() + ";" for i in t.indexes]
    return "\n\n".join(parts) + "\n"


def to_sql_dates(df: pd.DataFrame, cols) -> pd.DataFrame:
    """Convertit les colonnes DATE en objets date (stockage portable SQL Server / SQLite)."""
    out = df.copy()
    for col in cols:
        v = pd.to_datetime(out[col], errors="coerce")
        out[col] = [None if pd.isna(x) else x.date() for x in v]
    return out


def append(conn, table: Table, df: pd.DataFrame) -> None:
    if df.empty:
        return
    cols = [c.name for c in table.columns if c.name in df.columns]
    date_cols = [c.name for c in table.columns if c.name in df.columns and isinstance(c.type, Date)]
    out = to_sql_dates(df[cols], date_cols).astype(object).where(lambda x: x.notna(), None)
    out.to_sql(table.name, conn, if_exists="append", index=False, chunksize=5000)


def replace_rows(conn, table: Table, df: pd.DataFrame) -> None:
    conn.execute(delete(table))
    append(conn, table, df)


def delete_snapshot(conn, table: Table, snapshot_date: date) -> None:
    conn.execute(delete(table).where(table.c.snapshot_date == snapshot_date))


def read(engine_or_conn, sql: str, params: dict | None = None, dates=()) -> pd.DataFrame:
    df = pd.read_sql(text(sql), engine_or_conn, params=params)
    for c in dates:
        if c in df:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df
