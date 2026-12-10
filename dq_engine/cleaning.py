"""Data cleaning : propositions de correction (normalisations sûres, corrections à valider, fusions de doublons)."""
import pandas as pd

from .rules.base import EMAIL, blank, match, tel_normalise
from .rules.identite import piece_key, probable_duplicate_pairs

CORR_COLS = ["client_id", "agence_code", "rule_id", "champ", "valeur_actuelle", "valeur_proposee",
             "type_correction", "auto_applicable"]


def _proposals(df, mask, champ, proposee, type_corr, auto, rule_id=None):
    if not mask.any():
        return pd.DataFrame(columns=CORR_COLS)
    return pd.DataFrame({
        "client_id": df.loc[mask, "client_id"],
        "agence_code": df.loc[mask, "agence_code"],
        "rule_id": rule_id,
        "champ": champ,
        "valeur_actuelle": df.loc[mask, champ].astype("string"),
        "valeur_proposee": proposee[mask].astype("string"),
        "type_correction": type_corr,
        "auto_applicable": auto,
    })


def _merge_proposals(df, groups: pd.DataFrame, rule_id: str) -> pd.DataFrame:
    """groups : client_id, groupe. Le client le plus ancien du groupe est proposé comme client maître."""
    g = groups.merge(df[["client_id", "agence_code", "date_creation"]], on="client_id")
    g = g.sort_values(["groupe", "date_creation", "client_id"])
    g["maitre"] = g.groupby("groupe")["client_id"].transform("first")
    g = g[g.client_id != g.maitre].drop_duplicates("client_id")
    return pd.DataFrame({
        "client_id": g.client_id, "agence_code": g.agence_code, "rule_id": rule_id, "champ": "client_id",
        "valeur_actuelle": g.client_id, "valeur_proposee": g.maitre,
        "type_correction": "FUSION_DOUBLON", "auto_applicable": False,
    })


def build_corrections(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    out = []
    # Téléphone : forme canonique +216XXXXXXXX / +indicatif
    tel_norm = tel_normalise(df._tel)
    m = tel_norm.notna() & (df.telephone.astype("string") != tel_norm).fillna(False)
    out.append(_proposals(df, m, "telephone", tel_norm, "NORMALISATION_TEL", True))

    # Email : suppression des espaces et passage en minuscules
    m = match(df._email, EMAIL) & (df.email.astype("string") != df._email).fillna(False)
    out.append(_proposals(df, m, "email", df._email, "NORMALISATION_EMAIL", True))

    # Nom en majuscules, prénom en casse titre, espaces superflus supprimés
    for champ, fn in [("nom", lambda s: s.str.upper()), ("prenom", lambda s: s.str.title())]:
        clean = fn(df[champ].astype("string").str.strip().str.replace(r"\s+", " ", regex=True))
        m = ~blank(df[champ]) & (df[champ].astype("string") != clean).fillna(False) & df._pp
        out.append(_proposals(df, m, champ, clean, "NORMALISATION_NOM", True))

    # Civilité déduite du sexe (à valider)
    civ = df._sexe.map({"M": "M.", "F": "Mme"})
    m = df._pp & civ.notna() & ~((df._sexe == "M") & (df._civilite == "M.")).fillna(False) \
        & ~((df._sexe == "F") & df._civilite.isin(["Mme", "Mlle"])).fillna(False)
    out.append(_proposals(df, m, "civilite", civ, "DEDUCTION_CIVILITE", False, "ID_SEXE_CIVILITE"))

    # Statut de résidence déduit du pays de résidence (à valider)
    statut = df._pays_residence.map(lambda p: "RESIDENT" if p == "TN" else "NON_RESIDENT", na_action="ignore")
    m = df._pays_residence.notna() & df._statut_residence.notna() & (statut != df._statut_residence).fillna(False)
    out.append(_proposals(df, m, "statut_residence", statut, "DEDUCTION_RESIDENCE", False, "KYC_RES_STATUT"))

    # Fusion des doublons : exacts (pièce) puis probables (identité similaire)
    key = piece_key(df).where(~blank(df._piece) & ~blank(df._type_piece))
    dup = key.duplicated(keep=False) & key.notna()
    if dup.any():
        out.append(_merge_proposals(df, pd.DataFrame({"client_id": df.client_id[dup], "groupe": key[dup]}),
                                    "ID_DOUBLON_PIECE"))
    pairs = probable_duplicate_pairs(df, cfg["controles"]["doublon_seuil_similarite"])
    if not pairs.empty:
        groups = pd.concat([pairs[["client_a"]].rename(columns={"client_a": "client_id"}).assign(groupe=pairs.client_a),
                            pairs[["client_b"]].rename(columns={"client_b": "client_id"}).assign(groupe=pairs.client_a)])
        out.append(_merge_proposals(df, groups, "ID_DOUBLON_PROBABLE"))

    res = pd.concat([o for o in out if not o.empty], ignore_index=True) if any(not o.empty for o in out) \
        else pd.DataFrame(columns=CORR_COLS)
    res["statut"] = "PROPOSEE"
    return res
