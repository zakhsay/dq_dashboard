"""Chargement de la configuration et du référentiel de règles."""
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "config.yaml"
RULES_PATH = ROOT / "config" / "rules.yaml"

GRAVITE_ORDRE = {"CRITIQUE": 1, "HAUTE": 2, "MOYENNE": 3, "BASSE": 4}
GRAVITE_LIBELLE = {"CRITIQUE": "Critique", "HAUTE": "Haute", "MOYENNE": "Moyenne", "BASSE": "Basse"}


def load_config(path=None) -> dict:
    with open(path or CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_rules(cfg: dict, path=None) -> pd.DataFrame:
    """Lit rules.yaml et enrichit chaque règle (poids, ordre et libellé de gravité)."""
    with open(path or RULES_PATH, encoding="utf-8") as f:
        rules = pd.DataFrame(yaml.safe_load(f))
    if rules["rule_id"].duplicated().any():
        raise ValueError(f"rule_id dupliqués : {rules.loc[rules.rule_id.duplicated(), 'rule_id'].tolist()}")
    unknown = set(rules["gravite"]) - set(GRAVITE_ORDRE)
    if unknown:
        raise ValueError(f"Gravités inconnues : {unknown}")
    if "actif" not in rules:
        rules["actif"] = True
    rules["actif"] = rules["actif"].fillna(True).astype(bool)
    rules["poids"] = rules["gravite"].map(cfg["poids_gravite"]).astype(float)
    rules["seuil"] = rules["gravite"].map(cfg["alertes"]["seuil_regle"]).astype(float)
    rules["gravite_ordre"] = rules["gravite"].map(GRAVITE_ORDRE)
    rules["gravite_libelle"] = rules["gravite"].map(GRAVITE_LIBELLE)
    return rules
