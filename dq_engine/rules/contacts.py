"""Règles du domaine Contacts : téléphone, email, adresse."""
import pandas as pd

from .base import EMAIL, Ctx, RuleOutput, blank, eq, filled, match, rule, tel_normalise, tel_valide

TEL_FICTIFS = {"12345678", "87654321", "23456789", "98765432"}


@rule("CTC_TEL_VIDE")
def tel_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df._tel))


@rule("CTC_TEL_FORMAT")
def tel_format(df, ctx: Ctx):
    return RuleOutput(filled(df._tel), ~tel_valide(df._tel), df.telephone)


def est_fictif(tel: pd.Series) -> pd.Series:
    last8 = tel.str[-8:]
    repetitif = last8.str.fullmatch(r"(\d)\1{7}").fillna(False).astype(bool)
    return repetitif | last8.isin(TEL_FICTIFS).fillna(False).astype(bool)


@rule("CTC_TEL_FICTIF")
def tel_fictif(df, ctx: Ctx):
    return RuleOutput(filled(df._tel), est_fictif(df._tel), df.telephone)


@rule("CTC_TEL_PARTAGE")
def tel_partage(df, ctx: Ctx):
    norm = tel_normalise(df._tel)
    pop = norm.notna() & ~est_fictif(df._tel)  # les numéros fictifs relèvent de CTC_TEL_FICTIF
    nb = df.loc[pop].groupby(norm[pop])["client_id"].transform("nunique").reindex(df.index)
    anomalies = (nb > ctx.controles["tel_partage_max_clients"]).fillna(False)
    valeur = norm + " (" + nb.astype("Int64").astype("string") + " clients)"
    return RuleOutput(pop, anomalies, valeur)


@rule("CTC_EMAIL_VIDE")
def email_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df._email))


@rule("CTC_EMAIL_FORMAT")
def email_format(df, ctx: Ctx):
    return RuleOutput(filled(df._email), ~match(df._email, EMAIL), df.email)


@rule("CTC_EMAIL_JETABLE")
def email_jetable(df, ctx: Ctx):
    pop = match(df._email, EMAIL)
    domaine = df._email.str.split("@").str[-1]
    return RuleOutput(pop, domaine.isin(ctx.controles["domaines_email_jetables"]).fillna(False).astype(bool), df.email)


@rule("CTC_ADRESSE_VIDE")
def adresse_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df.adresse))


@rule("CTC_VILLE_VIDE")
def ville_vide(df, ctx: Ctx):
    return RuleOutput(pd.Series(True, index=df.index), blank(df.ville))


@rule("CTC_CP_FORMAT")
def cp_format(df, ctx: Ctx):
    pop = eq(df._pays_residence, "TN")
    return RuleOutput(pop, ~match(df.code_postal.astype("string").str.strip(), r"\d{4}"), df.code_postal)
