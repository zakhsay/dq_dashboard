"""Règles du domaine Identité : complétude, validité, cohérence et doublons."""
import re
import unicodedata

import pandas as pd

from .base import Ctx, RuleOutput, blank, eq, filled, fmt_date, rule

try:
    from rapidfuzz.fuzz import ratio as _ratio
except ImportError:  # repli sans dépendance
    from difflib import SequenceMatcher

    def _ratio(a, b):
        return 100 * SequenceMatcher(None, a, b).ratio()


@rule("ID_NOM_VIDE")
def nom_vide(df, ctx: Ctx):
    return RuleOutput(df._pp, blank(df.nom))


@rule("ID_PRENOM_VIDE")
def prenom_vide(df, ctx: Ctx):
    return RuleOutput(df._pp, blank(df.prenom))


@rule("ID_RS_VIDE")
def raison_sociale_vide(df, ctx: Ctx):
    return RuleOutput(df._pm, blank(df.raison_sociale))


@rule("ID_DNAIS_VIDE")
def dnais_vide(df, ctx: Ctx):
    return RuleOutput(df._pp, df.date_naissance.isna())


@rule("ID_DNAIS_INVALIDE")
def dnais_invalide(df, ctx: Ctx):
    pop = df._pp & df.date_naissance.notna()
    anomalies = (df.date_naissance > ctx.as_of) | (df._age > ctx.controles["age_max"])
    return RuleOutput(pop, anomalies.fillna(False), fmt_date(df.date_naissance))


@rule("ID_NOM_CARACTERES")
def nom_caracteres(df, ctx: Ctx):
    pop = df._pp & filled(df.nom)
    pattern = r".*[0-9@#$%&*_=+!?<>{}\[\]|\\/;:\"].*"
    bad = (df.nom.astype("string").str.fullmatch(pattern).fillna(False)
           | df.prenom.astype("string").str.fullmatch(pattern).fillna(False))
    valeur = df.nom.astype("string").fillna("") + " " + df.prenom.astype("string").fillna("")
    return RuleOutput(pop, bad.astype(bool), valeur)


@rule("ID_SEXE_CIVILITE")
def sexe_civilite(df, ctx: Ctx):
    pop = df._pp & filled(df._sexe) & filled(df._civilite)
    bad = (eq(df._sexe, "M") & ~eq(df._civilite, "M.")) | (eq(df._sexe, "F") & ~df._civilite.isin(["Mme", "Mlle"]).fillna(False))
    valeur = "sexe=" + df._sexe.fillna("") + " / civilité=" + df._civilite.fillna("")
    return RuleOutput(pop, bad, valeur)


def piece_key(df) -> pd.Series:
    return df._type_piece.fillna("") + "|" + df._piece.fillna("")


@rule("ID_DOUBLON_PIECE")
def doublon_piece(df, ctx: Ctx):
    pop = filled(df._piece) & filled(df._type_piece)
    key = piece_key(df).where(pop)
    dup = key.duplicated(keep=False) & pop
    groups = df.loc[dup].groupby(key[dup])["client_id"].agg(",".join)
    valeur = key[dup].map(groups)
    valeur = "clients : " + valeur.reindex(df.index).astype("string")
    return RuleOutput(pop, dup, valeur)


def _norm_name(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def probable_duplicate_pairs(df, seuil: float) -> pd.DataFrame:
    """Paires de clients (PP) de même date de naissance dont nom+prénom sont similaires
    mais dont la pièce n'est pas identique. Retourne client_a, client_b, score."""
    pop = df._pp & df.date_naissance.notna() & filled(df.nom) & filled(df.prenom)
    sub = df.loc[pop, ["client_id", "date_naissance", "nom", "prenom", "_type_piece", "_piece"]].copy()
    sub = sub[sub.date_naissance.duplicated(keep=False)]
    if sub.empty:
        return pd.DataFrame(columns=["client_a", "client_b", "score"])
    sub["ident"] = (sub.nom.astype(str) + sub.prenom.astype(str)).map(_norm_name)
    sub["pk"] = sub._type_piece.fillna("") + "|" + sub._piece.fillna("")
    pairs = []
    for _, g in sub.groupby("date_naissance"):
        rows = list(g[["client_id", "ident", "pk"]].itertuples(index=False))
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i], rows[j]
                if a.pk == b.pk and a.pk != "|":
                    continue  # déjà couvert par ID_DOUBLON_PIECE
                score = _ratio(a.ident, b.ident)
                if score >= seuil:
                    pairs.append((a.client_id, b.client_id, round(score, 1)))
    return pd.DataFrame(pairs, columns=["client_a", "client_b", "score"])


@rule("ID_DOUBLON_PROBABLE")
def doublon_probable(df, ctx: Ctx):
    pop = df._pp & df.date_naissance.notna() & filled(df.nom) & filled(df.prenom)
    pairs = probable_duplicate_pairs(df, ctx.controles["doublon_seuil_similarite"])
    both = pd.concat([
        pairs.rename(columns={"client_a": "cid", "client_b": "other"}),
        pairs.rename(columns={"client_b": "cid", "client_a": "other"}),
    ])
    txt = both.assign(t=both.other + " (" + both.score.astype(str) + "%)").groupby("cid")["t"].agg(", ".join)
    anomalies = df.client_id.isin(txt.index)
    valeur = "similaire à " + df.client_id.map(txt).astype("string")
    return RuleOutput(pop, anomalies, valeur)
