"""Génération d'un référentiel client simulé : données propres, anomalies injectées et corrections datées.

Le référentiel « vu » à une date donnée (state) combine :
- les clients créés avant cette date (et non encore fusionnés s'il s'agit de doublons) ;
- pour chaque anomalie injectée, la valeur erronée tant que sa date de correction n'est pas atteinte.
Cela permet de rejouer l'historique mensuel et d'alimenter la page Évolution du tableau de bord.
"""
import re
import unicodedata
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .referentiels import (ACTIVITES, AGENCES, DOMAINES_EMAIL, DOMAINES_JETABLES, ETRANGERS, FORMES, NOMS,
                           PRENOMS_F, PRENOMS_M, PROFESSIONS, PROFESSIONS_PRO, RUES, TRE_PAYS, TRE_TEL,
                           VARIANTES_PRENOM)

COLS = ["client_id", "type_client", "segment", "agence_code", "date_creation", "civilite", "nom", "prenom", "sexe",
        "date_naissance", "raison_sociale", "forme_juridique", "nationalite", "pays_residence", "statut_residence",
        "type_piece", "num_piece", "date_expiration_piece", "telephone", "email", "adresse", "ville", "code_postal",
        "profession", "niveau_risque", "is_pep", "fatca_statut", "date_dernier_kyc"]
KYC_MOIS = {"FAIBLE": 36, "MOYEN": 24, "ELEVE": 12}
DEBUT_CREATION = pd.Timestamp("2008-01-01")
AGENCE_CAMPAGNE = "AG012"     # campagne de remédiation au T2 2026
AGENCE_DEGRADEE = "AG014"     # qualité de saisie en dégradation sur les nouveaux clients
D = pd.Timedelta


def agences_df() -> pd.DataFrame:
    return pd.DataFrame([a[:7] for a in AGENCES], columns=["agence_code", "agence_nom", "ville", "gouvernorat",
                                                           "region", "latitude", "longitude"])


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


class _R:
    """Raccourcis autour du générateur aléatoire numpy."""

    def __init__(self, seed):
        self.g = np.random.default_rng(seed)

    def pick(self, seq, p=None):
        if p is not None:
            p = np.asarray(p, dtype=float)
            p = p / p.sum()
        return seq[self.g.choice(len(seq), p=p)]

    def digits(self, n: int) -> str:
        return "".join(str(d) for d in self.g.integers(0, 10, n))

    def rand(self) -> float:
        return float(self.g.random())

    def days(self, lo: int, hi: int) -> pd.Timedelta:
        return D(days=int(self.g.integers(lo, hi + 1)))


def _tel_tn(r: _R, fixe=False) -> str:
    n8 = (r.pick(["71", "72", "73", "74", "75"]) + r.digits(6)) if fixe else (r.pick("2459") + r.digits(7))
    x = r.rand()  # variantes de saisie (à normaliser, mais valides)
    if x < .50:
        return "+216" + n8
    if x < .70:
        return n8
    if x < .85:
        return f"{n8[:2]} {n8[2:5]} {n8[5:]}"
    if x < .95:
        return f"+216 {n8[:2]} {n8[2:5]} {n8[5:]}"
    return "00216" + n8


def _tel_intl(r: _R, indicatif: str, longueur: int, prefixe: str) -> str:
    num = prefixe + r.digits(longueur - len(prefixe))
    return f"+{indicatif} {num}" if r.rand() < .5 else f"+{indicatif}{num}"


def _email(r: _R, prenom: str, nom: str) -> str:
    local = r.pick([f"{slug(prenom)}.{slug(nom)}", f"{slug(prenom)}{slug(nom)}", f"{slug(prenom)[0]}.{slug(nom)}"])
    if r.rand() < .4:
        local += str(r.g.integers(1, 99))
    e = f"{local}@{r.pick(DOMAINES_EMAIL)}"
    x = r.rand()  # variantes à normaliser
    if x < .04:
        return e.upper()
    if x < .07:
        return " " + e + " "
    return e


def _build_clean(n: int, sim_end: pd.Timestamp, r: _R) -> pd.DataFrame:
    ag_codes = [a[0] for a in AGENCES]
    ag_w = [a[8] for a in AGENCES]
    ag_info = {a[0]: a for a in AGENCES}
    span = (sim_end - DEBUT_CREATION).days
    etr_codes = list(ETRANGERS)
    etr_w = [ETRANGERS[k][0] for k in etr_codes]
    rows = []
    for i in range(n):
        ag = r.pick(ag_codes, ag_w)
        a = ag_info[ag]
        creation = DEBUT_CREATION + D(days=int(r.g.beta(1.8, 1.0) * span))
        row = dict(client_id=f"C{i + 1:08d}", agence_code=ag, date_creation=creation, is_pep=0,
                   date_expiration_piece=pd.NaT)
        if r.rand() < .88:  # ------------------------------------------- personne physique
            row["type_client"] = "PP"
            row["segment"] = r.pick(["Particulier", "Premium", "Professionnel"], [75, 10, 15])
            sexe = "M" if r.rand() < .55 else "F"
            nat = "TN" if r.rand() < .88 else r.pick(etr_codes, etr_w)
            if nat == "TN":
                nom, prenom = r.pick(NOMS), r.pick(PRENOMS_M if sexe == "M" else PRENOMS_F)
                row.update(type_piece="CIN", num_piece=r.pick("01") + r.digits(7))
                if r.rand() < .92:
                    ville, cp = (a[2], a[7]) if r.rand() < .85 else r.pick([(x[2], x[7]) for x in AGENCES])
                    row.update(pays_residence="TN", statut_residence="RESIDENT", telephone=_tel_tn(r))
                else:  # Tunisien résident à l'étranger
                    pays = r.pick(list(TRE_PAYS))
                    ville, cp = r.pick(TRE_PAYS[pays])
                    tel = _tel_tn(r) if r.rand() < .6 else _tel_intl(r, *TRE_TEL[pays])
                    row.update(pays_residence=pays, statut_residence="NON_RESIDENT", telephone=tel)
            else:
                _, noms, pm, pf, villes, ind, lg, pre = ETRANGERS[nat]
                nom, prenom = r.pick(noms), r.pick(pm if sexe == "M" else pf)
                if r.rand() < .55:  # étranger résident en Tunisie
                    ville, cp = a[2], a[7]
                    row.update(pays_residence="TN", statut_residence="RESIDENT", type_piece="CARTE_SEJOUR",
                               num_piece="CS" + r.digits(7), telephone=_tel_tn(r),
                               date_expiration_piece=sim_end + r.days(30, 1500))
                else:
                    ville, cp = r.pick(villes)
                    row.update(pays_residence=nat, statut_residence="NON_RESIDENT", type_piece="PASSEPORT",
                               num_piece=r.pick(list("ABCEFGHKLMNPRSTXY")) + r.pick(list("ABCDEFGHJKLMNP"))
                               + r.digits(7), telephone=_tel_intl(r, ind, lg, pre),
                               date_expiration_piece=sim_end + r.days(60, 3000))
            civ = "M." if sexe == "M" else ("Mme" if r.rand() < .7 else "Mlle")
            # variantes de casse / espaces sur le nom (à normaliser)
            nom_saisi = nom.lower() if r.rand() < .04 else (f" {nom}  " if r.rand() < .03 else nom.upper())
            pro = PROFESSIONS_PRO if row["segment"] == "Professionnel" else PROFESSIONS
            risque = r.pick(["FAIBLE", "MOYEN", "ELEVE"], [70, 25, 5])
            if row["statut_residence"] == "NON_RESIDENT" and risque == "FAIBLE":
                risque = "MOYEN"
            if r.rand() < .012:
                row["is_pep"], risque = 1, "ELEVE"
            us = nat == "US" or row["pays_residence"] == "US"
            row.update(civilite=civ, nom=nom_saisi, prenom=prenom, sexe=sexe, nationalite=nat,
                       date_naissance=creation - D(days=int(r.g.uniform(18, 70) * 365.25)),
                       email=_email(r, prenom, nom), adresse=f"{r.g.integers(1, 250)} {r.pick(RUES)}",
                       ville=ville, code_postal=cp, profession=r.pick(pro), niveau_risque=risque,
                       fatca_statut="US_PERSON" if us else "NON_US")
        else:  # -------------------------------------------------------- personne morale
            nom = r.pick(NOMS)
            rs = f"{'Sté ' if r.rand() < .5 else ''}{nom} {r.pick(ACTIVITES)}"
            forme = r.pick(FORMES)
            row.update(type_client="PM", segment=r.pick(["PME", "Grande Entreprise"], [80, 20]),
                       raison_sociale=f"{rs} {forme}", forme_juridique=forme, nationalite="TN",
                       pays_residence="TN", statut_residence="RESIDENT", type_piece="MF",
                       num_piece=r.digits(7) + r.pick(list("ABCDEFGHJKLMNPQRSTVWXYZ")) + "/A/M/000",
                       telephone=_tel_tn(r, fixe=r.rand() < .7),
                       email=f"contact@{slug(nom)}{slug(r.pick(ACTIVITES))[:6]}.com.tn",
                       adresse=f"{r.g.integers(1, 250)} {r.pick(RUES)}", ville=a[2], code_postal=a[7],
                       niveau_risque=r.pick(["FAIBLE", "MOYEN", "ELEVE"], [50, 35, 15]), fatca_statut="NON_US")
        rows.append(row)
    return pd.DataFrame(rows).reindex(columns=COLS)


def _vary_name(r: _R, s: str) -> str:
    s = s.strip()
    k = r.g.integers(0, 4)
    if k == 0 and " " in s:
        return s.replace(" ", "")
    if k == 1 and len(s) > 4:
        i = int(r.g.integers(1, len(s) - 2))
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if k == 2 and len(s) > 4:
        i = int(r.g.integers(1, len(s) - 1))
        return s[:i] + s[i] + s[i:]
    return s.title()


def _add_duplicates(c: pd.DataFrame, r: _R, sim_end: pd.Timestamp) -> pd.DataFrame:
    """Ajoute des doublons de clients PP : exacts (même pièce) et probables (identité proche, pièce différente)."""
    pp = c.index[c.type_client == "PP"]
    n_exact, n_prob = int(len(c) * .006), int(len(c) * .009)
    src = r.g.choice(pp, n_exact + n_prob, replace=False)
    ag_codes = [a[0] for a in AGENCES]
    rows = []
    for k, s in enumerate(src):
        row = c.loc[s].to_dict()
        row["client_id"] = f"C{len(c) + k + 1:08d}"
        row["date_creation"] = min(row["date_creation"] + r.days(30, 1500), sim_end)
        if r.rand() < .5:
            row["agence_code"] = r.pick(ag_codes)
        if k < n_exact:
            if r.rand() < .3:
                row["nom"] = _vary_name(r, row["nom"])
        else:
            if r.rand() < .5:
                row["nom"] = _vary_name(r, row["nom"])
            else:
                row["prenom"] = VARIANTES_PRENOM.get(row["prenom"], _vary_name(r, row["prenom"]))
            if row["type_piece"] == "CIN":
                row["num_piece"] = r.pick("01") + r.digits(7) if r.rand() < .7 else None
            else:
                row["num_piece"] = None
        if r.rand() < .5:
            row["telephone"] = _tel_tn(r)
        rows.append(row)
    return pd.concat([c, pd.DataFrame(rows)], ignore_index=True)


# --------------------------------------------------------------------------- injection d'anomalies
def _specs(sim_first, sim_end):
    """(code, taux de base, colonnes modifiées, éligibilité, mutation)."""
    def const(v):
        return lambda c, r: [v] * len(c)

    def choose(vals):
        return lambda c, r: [r.pick(vals) for _ in range(len(c))]

    def generate_one(*fns):
        """Valeur aléatoire produite par l'un des générateurs (évite les fausses collisions)."""
        return lambda c, r: [r.pick(fns)(r) for _ in range(len(c))]

    def nom_car(c, r):
        return [n + str(r.g.integers(0, 10)) if r.rand() < .5 else n[:2] + r.pick("#@_") + n[3:]
                for n in c.nom.astype(str)]

    def dnais_inv(c, r):
        return [pd.Timestamp("2027-01-01") + r.days(0, 3000) if r.rand() < .5
                else pd.Timestamp("1880-01-01") + r.days(0, 7000) for _ in range(len(c))]

    def civ_inv(c, r):
        return ["Mme" if v == "M." else "M." for v in c.civilite]

    def passport(c, r):
        return [r.pick(list("ABCEFGHKLMNP")) + r.pick(list("ABCDEFGH")) + r.digits(7) for _ in range(len(c))]

    def expiree(c, r):
        span = (sim_end - sim_first).days + 365 - 10
        return [sim_first - D(days=365) + r.days(0, span) for _ in range(len(c))]

    def flip_statut(c, r):
        return ["NON_RESIDENT" if v == "RESIDENT" else "RESIDENT" for v in c.statut_residence]

    def tel_partage(c, r):
        return [f"+21671{int(a[2:]):02d}1000" for a in c.agence_code]

    def email_fmt(c, r):
        out = []
        for e in c.email.astype(str):
            loc, _, dom = e.strip().lower().partition("@")
            out.append(r.pick([f"{loc}.{dom}", f"{loc}@", f"{loc[:3]} {loc[3:]}@{dom}", f"@{dom}",
                               f"{loc}@{dom.split('.')[0]}"]))
        return out

    def email_jet(c, r):
        return [e.strip().lower().split("@")[0] + "@" + r.pick(DOMAINES_JETABLES) for e in c.email.astype(str)]

    def nat_res(c, r):
        return {"nationalite": [None] * len(c)} if r.rand() < .7 else {"pays_residence": [None] * len(c)}

    def nat_doc(c, r):
        return {"type_piece": ["PASSEPORT"] * len(c), "num_piece": passport(c, r),
                "date_expiration_piece": [sim_end + r.days(100, 2000) for _ in range(len(c))]}

    def res_doc(c, r):
        return {"type_piece": ["PASSEPORT"] * len(c), "num_piece": passport(c, r)}

    PP = lambda c: c.type_client.eq("PP")
    PM = lambda c: c.type_client.eq("PM")
    ALL = lambda c: pd.Series(True, index=c.index)
    PIECE = lambda t: (lambda c: c.type_piece.eq(t))
    DOCDATE = lambda c: c.type_piece.isin(["PASSEPORT", "CARTE_SEJOUR"])
    TN_RES = lambda c: c.pays_residence.eq("TN")
    return [
        ("nom_vide", .004, ["nom"], PP, const(None)),
        ("prenom_vide", .006, ["prenom"], PP, const(None)),
        ("dnais_vide", .012, ["date_naissance"], PP, const(pd.NaT)),
        ("dnais_invalide", .004, ["date_naissance"], PP, dnais_inv),
        ("nom_caracteres", .008, ["nom"], PP, nom_car),
        ("sexe_civilite", .015, ["civilite"], PP, civ_inv),
        ("rs_vide", .012, ["raison_sociale"], PM, const(None)),
        ("piece_vide", .010, ["num_piece"], ALL, const(None)),
        ("cin_format", .020, ["num_piece"], PIECE("CIN"),
         generate_one(lambda r: r.digits(7), lambda r: "1" + r.digits(8), lambda r: r.digits(7) + "A",
                      lambda r: "0" + r.digits(5))),
        ("passeport_format", .050, ["num_piece"], PIECE("PASSEPORT"),
         generate_one(lambda r: "P" + r.digits(2), lambda r: "AB-" + r.digits(5), lambda r: r.digits(4),
                      lambda r: "".join(r.pick(list("ABCDEFGHKLMNP")) for _ in range(8)))),
        ("mf_format", .060, ["num_piece"], PIECE("MF"),
         generate_one(lambda r: r.digits(7), lambda r: r.digits(8) + "A", lambda r: r.digits(7) + "-A",
                      lambda r: "MF" + r.digits(7))),
        ("piece_expiree", .15, ["date_expiration_piece"], DOCDATE, expiree),
        ("expiration_vide", .060, ["date_expiration_piece"], DOCDATE, const(pd.NaT)),
        ("risque_vide", .012, ["niveau_risque"], ALL, choose([None, "INCONNU"])),
        ("pep_risque", .20, ["niveau_risque"], lambda c: c.is_pep.eq(1), choose(["FAIBLE", "MOYEN"])),
        ("fatca_vide", .040, ["fatca_statut"], ALL, const(None)),
        ("fatca_us", .20, ["fatca_statut"], lambda c: c.nationalite.eq("US") | c.pays_residence.eq("US"),
         const("NON_US")),
        ("profession_vide", .070, ["profession"], PP, const(None)),
        ("nat_res_vide", .008, ["nationalite", "pays_residence"], PP, nat_res),
        ("nat_doc", .010, ["type_piece", "num_piece", "date_expiration_piece"],
         lambda c: PP(c) & c.nationalite.eq("TN") & TN_RES(c), nat_doc),
        ("res_doc", .10, ["type_piece", "num_piece"], lambda c: PP(c) & ~c.nationalite.eq("TN") & TN_RES(c), res_doc),
        ("res_statut", .012, ["statut_residence"], ALL, flip_statut),
        ("tel_vide", .035, ["telephone"], ALL, const(None)),
        ("tel_format", .025, ["telephone"], ALL,
         choose(["2145678", "981234567", "98-12-34", "+216 9812", "71 23 45", "9812345a"])),
        ("tel_fictif", .010, ["telephone"], ALL,
         choose(["00000000", "11111111", "12345678", "99999999", "22222222", "+216 98 765 432"])),
        ("tel_partage", .006, ["telephone"], ALL, tel_partage),
        ("email_vide", .12, ["email"], ALL, const(None)),
        ("email_format", .020, ["email"], ALL, email_fmt),
        ("email_jetable", .005, ["email"], ALL, email_jet),
        ("adresse_vide", .020, ["adresse"], ALL, const(None)),
        ("ville_vide", .015, ["ville"], ALL, const(None)),
        ("cp_format", .030, ["code_postal"], TN_RES, choose(["20 80", "123", "ABCD", "10000", None])),
    ]


@dataclass
class SimData:
    clean: pd.DataFrame
    dirty: pd.DataFrame
    anom: pd.DataFrame          # bool : colonne en anomalie
    fix: pd.DataFrame           # date de correction de l'anomalie (NaT = jamais)
    suppression: pd.Series      # date de fusion d'un doublon (NaT = jamais)
    kyc_u: np.ndarray           # position dans le cycle de revue KYC
    kyc_stale: np.ndarray       # revue KYC bloquée
    kyc_frozen: pd.Series       # date de dernière revue si bloquée
    kyc_fix: pd.Series          # date de reprise des revues

    def state(self, as_of) -> pd.DataFrame:
        as_of = pd.Timestamp(as_of)
        visible = (self.clean.date_creation <= as_of) & (self.suppression.isna() | (self.suppression > as_of))
        st = self.clean.copy()
        for col in self.anom.columns:
            active = self.anom[col] & (self.fix[col].isna() | (self.fix[col] > as_of))
            if active.any():
                st.loc[active, col] = self.dirty.loc[active, col]
        periode = self.clean.niveau_risque.map(KYC_MOIS).fillna(12).to_numpy() * 30.4375 * 0.85
        dyn = pd.Series(as_of - pd.to_timedelta(self.kyc_u * periode, unit="D"), index=st.index)
        dyn = dyn.where(dyn >= self.clean.date_creation, self.clean.date_creation).dt.normalize()
        stale = self.kyc_stale & (self.kyc_fix.isna() | (self.kyc_fix > as_of)).to_numpy()
        st["date_dernier_kyc"] = dyn.where(~stale, self.kyc_frozen)
        return st.loc[visible, COLS].reset_index(drop=True)


def generate(n_clients: int, sim_first, sim_end, seed: int = 42) -> SimData:
    sim_first, sim_end = pd.Timestamp(sim_first), pd.Timestamp(sim_end)
    r = _R(seed)
    clean = _add_duplicates(_build_clean(n_clients, sim_end, r), r, sim_end)
    n = len(clean)

    facteur = clean.agence_code.map({a[0]: a[9] for a in AGENCES}).to_numpy()
    p_fix = np.clip(0.8 - 0.2 * (facteur - 1), 0.35, 0.85)
    degradee = clean.agence_code.eq(AGENCE_DEGRADEE).to_numpy()
    campagne = clean.agence_code.eq(AGENCE_CAMPAGNE).to_numpy()
    p_fix[degradee] = 0.30
    p_fix[campagne] = 0.85
    creation = clean.date_creation
    mult = np.where(creation < pd.Timestamp("2016-01-01"), 1.6, 1.0)
    nouveaux = (creation >= sim_first).to_numpy()
    mult = np.where(nouveaux, np.where(degradee, 1.8, 0.6), mult)
    base_fix = creation.where(creation > sim_first - D(days=120), sim_first - D(days=120))

    def fix_dates(mask: np.ndarray, start: pd.Series) -> pd.Series:
        out = pd.Series(pd.NaT, index=clean.index, dtype="datetime64[ns]")
        fixed = mask & (r.g.random(n) < p_fix)
        normal = start + pd.Series(pd.to_timedelta(r.g.integers(20, 600, n), unit="D"), index=clean.index)
        # campagne de remédiation : corrections concentrées entre avril et juin 2026
        camp_date = pd.Timestamp("2026-04-01") + pd.Series(pd.to_timedelta(r.g.integers(0, 91, n), unit="D"),
                                                           index=clean.index)
        planned = normal.where(~campagne | (camp_date <= start), camp_date)
        out[fixed] = planned[fixed]
        return out

    dirty = clean.copy()
    anom_cols = sorted({c for s in _specs(sim_first, sim_end) for c in s[2]})
    anom = pd.DataFrame(False, index=clean.index, columns=anom_cols)
    fix = pd.DataFrame(pd.NaT, index=clean.index, columns=anom_cols, dtype="datetime64[ns]")

    for code, rate, cols, elig, mutate in _specs(sim_first, sim_end):
        proba = np.minimum(rate * facteur * mult, 0.9)
        chosen = (elig(clean).fillna(False).to_numpy() & (r.g.random(n) < proba)
                  & ~anom[cols].any(axis=1).to_numpy())
        if not chosen.any():
            continue
        idx = clean.index[chosen]
        vals = mutate(clean.loc[idx], r)
        if not isinstance(vals, dict):
            vals = {cols[0]: vals}
        if code == "piece_expiree":
            start = pd.Series(pd.to_datetime(vals[cols[0]]), index=idx).reindex(clean.index)
            start = start.fillna(base_fix) + D(days=1)
        else:
            start = base_fix
        f = fix_dates(chosen, start)
        for col, v in vals.items():
            dirty.loc[idx, col] = v
            anom.loc[idx, col] = True
            fix.loc[idx, col] = f[idx]

    # Doublons ajoutés : fusion (suppression) éventuelle après création
    is_dup = clean.client_id.str[1:].astype(int).to_numpy() > n_clients
    suppression = fix_dates(is_dup, creation.where(creation > sim_first - D(days=120), sim_first - D(days=120)))

    # Revues KYC bloquées : anciennes ou qui deviennent échues pendant la période simulée
    periode = clean.niveau_risque.map(KYC_MOIS).to_numpy() * 30.4375
    kyc_stale = r.g.random(n) < np.minimum(.07 * facteur * mult, 0.9)
    old = r.g.random(n) < .5
    offset = np.where(old, -periode - r.g.integers(30, 540, n), -periode + r.g.integers(0, 330, n))
    frozen = sim_first + pd.to_timedelta(offset, unit="D")
    frozen = pd.Series(frozen, index=clean.index).where(lambda s: s > creation, creation).dt.normalize()
    kyc_fix = fix_dates(kyc_stale, base_fix)

    return SimData(clean=clean, dirty=dirty, anom=anom, fix=fix, suppression=suppression,
                   kyc_u=r.g.random(n), kyc_stale=kyc_stale, kyc_frozen=frozen, kyc_fix=kyc_fix)
