"""Règles du domaine Réglementaire (KYC, LAB-FT, FATCA, cohérence nationalité / résidence / pièce)."""
import pandas as pd

from .base import Ctx, RuleOutput, blank, eq, filled, fmt_date, isin, match, rule

DOCS_DATES = ["PASSEPORT", "CARTE_SEJOUR"]
RISQUES = ["FAIBLE", "MOYEN", "ELEVE"]


@rule("KYC_PIECE_VIDE")
def piece_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df._type_piece) | blank(df._piece),
                      df.type_piece.astype("string").fillna("") + " " + df.num_piece.astype("string").fillna(""))


@rule("KYC_CIN_FORMAT")
def cin_format(df, ctx: Ctx):
    pop = eq(df._type_piece, "CIN") & filled(df._piece)
    return RuleOutput(pop, ~match(df._piece, r"\d{8}"))


@rule("KYC_PASSEPORT_FORMAT")
def passeport_format(df, ctx: Ctx):
    pop = eq(df._type_piece, "PASSEPORT") & filled(df._piece)
    ok = match(df._piece, r"[A-Z0-9]{6,9}") & df._piece.str.contains(r"\d", regex=True).fillna(False).astype(bool)
    return RuleOutput(pop, ~ok)


@rule("KYC_MF_FORMAT")
def mf_format(df, ctx: Ctx):
    pop = df._pm & eq(df._type_piece, "MF") & filled(df._piece)
    return RuleOutput(pop, ~match(df._piece, r"\d{7}[A-Z](?:/[A-Z]/[A-Z]/\d{3})?"))


@rule("KYC_PIECE_EXPIREE")
def piece_expiree(df, ctx: Ctx):
    pop = isin(df._type_piece, DOCS_DATES) & df.date_expiration_piece.notna()
    return RuleOutput(pop, (df.date_expiration_piece < ctx.as_of).fillna(False), fmt_date(df.date_expiration_piece))


@rule("KYC_EXPIRATION_VIDE")
def expiration_vide(df, ctx: Ctx):
    return RuleOutput(isin(df._type_piece, DOCS_DATES), df.date_expiration_piece.isna())


@rule("KYC_REVUE_ECHUE")
def revue_echue(df, ctx: Ctx):
    periodes = ctx.controles["revue_kyc_mois"]
    # niveau de risque absent : on applique la périodicité la plus stricte
    mois = df._niveau_risque.map(periodes).fillna(min(periodes.values())).astype(int)
    limite = ctx.as_of - pd.to_timedelta(mois * 30.4375, unit="D")
    anomalies = df.date_dernier_kyc.isna() | (df.date_dernier_kyc < limite)
    valeur = fmt_date(df.date_dernier_kyc).fillna("jamais") + " (max " + mois.astype(str) + " mois)"
    return RuleOutput(pd.Series(True, index=df.index), anomalies.fillna(True), valeur)


@rule("KYC_RISQUE_VIDE")
def risque_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), ~isin(df._niveau_risque, RISQUES))


@rule("KYC_PEP_RISQUE")
def pep_risque(df, ctx: Ctx):
    pop = df._pp & df.is_pep.fillna(0).astype(int).eq(1)
    return RuleOutput(pop, ~eq(df._niveau_risque, "ELEVE"))


@rule("KYC_FATCA_VIDE")
def fatca_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df._fatca_statut))


@rule("KYC_FATCA_INDICE_US")
def fatca_indice_us(df, ctx: Ctx):
    indice = (eq(df._nationalite, "US") | eq(df._pays_residence, "US")
              | df._tel.str.match(r"^(\+1|001)").fillna(False).astype(bool))
    valeur = ("nat=" + df._nationalite.fillna("?") + " / rés=" + df._pays_residence.fillna("?")
              + " / FATCA=" + df._fatca_statut.fillna("vide"))
    return RuleOutput(indice, ~eq(df._fatca_statut, "US_PERSON"), valeur)


@rule("KYC_PROFESSION_VIDE")
def profession_vide(df, ctx: Ctx):
    return RuleOutput(df._pp, blank(df.profession))


@rule("KYC_NAT_RES_VIDE")
def nat_res_vide(df, ctx: Ctx):
    valeur = "nat=" + df._nationalite.fillna("vide") + " / rés=" + df._pays_residence.fillna("vide")
    return RuleOutput(pd.Series(True, index=df.index), blank(df._nationalite) | blank(df._pays_residence), valeur)


@rule("KYC_NAT_DOC")
def nat_doc(df, ctx: Ctx):
    pop = df._pp & filled(df._nationalite) & filled(df._type_piece)
    tn = eq(df._nationalite, "TN")
    bad = (tn & eq(df._pays_residence, "TN") & ~eq(df._type_piece, "CIN")) | (~tn & eq(df._type_piece, "CIN"))
    valeur = "nat=" + df._nationalite.fillna("") + " / pièce=" + df._type_piece.fillna("")
    return RuleOutput(pop, bad, valeur)


@rule("KYC_RES_DOC")
def res_doc(df, ctx: Ctx):
    pop = df._pp & filled(df._nationalite) & ~eq(df._nationalite, "TN") & eq(df._pays_residence, "TN")
    valeur = "nat=" + df._nationalite.fillna("") + " / pièce=" + df._type_piece.fillna("vide")
    return RuleOutput(pop, ~eq(df._type_piece, "CARTE_SEJOUR"), valeur)


@rule("KYC_RES_STATUT")
def res_statut(df, ctx: Ctx):
    pop = filled(df._pays_residence) & filled(df._statut_residence)
    bad = eq(df._pays_residence, "TN") != eq(df._statut_residence, "RESIDENT")
    valeur = "pays=" + df._pays_residence.fillna("") + " / statut=" + df._statut_residence.fillna("")
    return RuleOutput(pop, bad, valeur)
