"""Extraction du référentiel client et préparation des colonnes techniques utilisées par les règles."""
import pandas as pd

from .db import read

DATE_COLS = ["date_creation", "date_naissance", "date_expiration_piece", "date_dernier_kyc"]
DIMS = ["agence_code", "segment", "type_client"]


def read_clients(engine) -> pd.DataFrame:
    return read(engine, "SELECT * FROM REF_CLIENT", dates=DATE_COLS)


def _str(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip()


def prepare(df: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """Ajoute des colonnes techniques préfixées par '_' (valeurs normalisées) sans modifier les données sources."""
    df = df.copy()
    for c in DATE_COLS:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df["_pp"] = df["type_client"].eq("PP")
    df["_pm"] = df["type_client"].eq("PM")
    df["_age"] = (as_of - df["date_naissance"]).dt.days / 365.25
    df["_tel"] = _str(df["telephone"]).str.replace(r"[\s.\-()/]", "", regex=True)
    df["_email"] = _str(df["email"]).str.lower()
    df["_piece"] = _str(df["num_piece"]).str.upper().str.replace(r"\s", "", regex=True)
    df["_type_piece"] = _str(df["type_piece"]).str.upper()
    for c in ["nationalite", "pays_residence", "statut_residence", "niveau_risque", "fatca_statut", "sexe", "civilite"]:
        df["_" + c] = _str(df[c])
    return df
