"""Crée les objets SQL de l'assistant Data Quality (vues, journal, logins) : sql/ia6_agent.sql.

Les mots de passe des logins sont lus dans .env (DQ_AGENT_PASSWORD, DQ_LOGGER_PASSWORD) ; avec --generer, des mots de
passe aléatoires sont créés et écrits dans .env s'ils sont vides. Connexion en authentification Windows sur le serveur
de config/config.yaml (ou --server).

Usage : python scripts/ia6_setup_sql.py [--generer] [--server .\\SQLEXPRESS]
"""
import argparse
import re
import secrets
import string
import sys
from pathlib import Path

import pyodbc

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dq_engine.config import load_config  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ENV = ROOT / ".env"
SCRIPT = ROOT / "sql" / "ia6_agent.sql"
VARIABLES = ("DQ_AGENT_PASSWORD", "DQ_LOGGER_PASSWORD")


def read_env() -> dict:
    if not ENV.exists():
        return {}
    pairs = (line.split("=", 1) for line in ENV.read_text(encoding="utf-8-sig").splitlines()
             if "=" in line and not line.lstrip().startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs}


def mot_de_passe() -> str:
    """24 caractères respectant la politique de complexité Windows (majuscule, minuscule, chiffre, symbole)."""
    alphabet = string.ascii_letters + string.digits + "-_.!"
    while True:
        p = "".join(secrets.choice(alphabet) for _ in range(24))
        if all(any(c in s for c in p) for s in (string.ascii_lowercase, string.ascii_uppercase, string.digits, "-_.!")):
            return p


def completer_env(env: dict) -> dict:
    if not ENV.exists():
        ENV.write_text((ROOT / ".env.example").read_text(encoding="utf-8"), encoding="utf-8")
    texte = ENV.read_text(encoding="utf-8-sig")
    for var in VARIABLES:
        if not env.get(var):
            env[var] = mot_de_passe()
            texte = re.sub(rf"^{var}=.*$", f"{var}={env[var]}", texte, flags=re.M)
    ENV.write_text(texte, encoding="utf-8")
    return env


def batches(sql: str, env: dict):
    for var in VARIABLES:
        sql = sql.replace(f"$({var})", env[var].replace("'", "''"))
    for batch in re.split(r"^\s*GO\s*$", sql, flags=re.M | re.I):
        if batch.strip():
            yield batch


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--server", help="instance SQL Server (défaut : config/config.yaml)")
    p.add_argument("--generer", action="store_true", help="générer les mots de passe manquants dans .env")
    args = p.parse_args()

    env = read_env()
    if args.generer:
        env = completer_env(env)
    manquants = [v for v in VARIABLES if not env.get(v)]
    if manquants:
        sys.exit(f"Variables manquantes dans .env : {', '.join(manquants)} (ou relancer avec --generer)")

    m = load_config()["database"]["mssql"]
    server = args.server or m["server"]
    conn = pyodbc.connect(f"DRIVER={{{m['driver']}}};SERVER={server};DATABASE={m['database']};"
                          "Trusted_Connection=yes;", autocommit=True)
    for batch in batches(SCRIPT.read_text(encoding="utf-8"), env):
        conn.execute(batch)
    cur = conn.execute("""SELECT name, type_desc FROM sys.objects
                          WHERE name IN ('V_DQ_KPI_AGENCE', 'V_DQ_REGLES', 'DQ_LLM_LOG') ORDER BY name""")
    for name, kind in cur.fetchall():
        print(f"{name:<18}{kind}")
    n = conn.execute("SELECT COUNT(*) FROM dbo.V_DQ_KPI_AGENCE").fetchone()[0]
    print(f"V_DQ_KPI_AGENCE : {n} lignes ; logins dq_agent_ro et dq_llm_logger à jour sur {server}")
    conn.close()


if __name__ == "__main__":
    main()
