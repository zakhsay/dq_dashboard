"""Cadre commun des règles : registre, contexte d'exécution et fonctions utilitaires."""
from dataclasses import dataclass
from typing import Callable

import pandas as pd

REGISTRY: dict[str, Callable] = {}


@dataclass
class Ctx:
    as_of: pd.Timestamp
    controles: dict


@dataclass
class RuleOutput:
    population: pd.Series          # lignes contrôlées par la règle
    anomalies: pd.Series           # lignes en anomalie (sous-ensemble de la population)
    valeur: pd.Series | None = None  # valeur restituée dans DQ_DETAIL (défaut : champ de la règle)


def rule(rule_id: str):
    """Enregistre une fonction de contrôle sous l'identifiant déclaré dans rules.yaml."""
    def deco(fn):
        if rule_id in REGISTRY:
            raise ValueError(f"Règle déjà enregistrée : {rule_id}")
        REGISTRY[rule_id] = fn
        return fn
    return deco


def blank(s: pd.Series) -> pd.Series:
    x = s.astype("string").str.strip()
    return (x.isna() | x.eq("")).fillna(True).astype(bool)


def filled(s: pd.Series) -> pd.Series:
    return ~blank(s)


def match(s: pd.Series, pattern: str) -> pd.Series:
    return s.astype("string").str.fullmatch(pattern).fillna(False).astype(bool)


def eq(s: pd.Series, value) -> pd.Series:
    return s.eq(value).fillna(False).astype(bool)


def isin(s: pd.Series, values) -> pd.Series:
    return s.isin(values).fillna(False).astype(bool)


def fmt_date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, errors="coerce").dt.strftime("%Y-%m-%d")


# Téléphone : tunisien (+216 / 00216 / 8 chiffres) ou international E.164
TEL_TN = r"(?:\+216|00216)?[2-9]\d{7}"
TEL_INTL = r"(?:\+|00)[1-9]\d{7,14}"
EMAIL = r"[a-z0-9._%+\-]+@[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.[a-z]{2,}"


def tel_valide(tel: pd.Series) -> pd.Series:
    return match(tel, TEL_TN) | match(tel, TEL_INTL)


def tel_normalise(tel: pd.Series) -> pd.Series:
    """Forme canonique : +216XXXXXXXX pour la Tunisie, +<indicatif><numéro> sinon ; NA si invalide."""
    t = tel.astype("string")
    tn = match(t, TEL_TN)
    intl = match(t, TEL_INTL) & ~tn
    out = pd.Series(pd.NA, index=tel.index, dtype="string")
    out[tn] = "+216" + t[tn].str[-8:]
    out[intl] = "+" + t[intl].str.replace(r"^(\+|00)", "", regex=True)
    return out
