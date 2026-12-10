"""Tests unitaires des règles DQ : python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dq_engine.config import load_config, load_rules  # noqa: E402
from dq_engine.extract import prepare  # noqa: E402
from dq_engine.rules import REGISTRY, Ctx  # noqa: E402
from dq_engine.runner import update_registry  # noqa: E402

AS_OF = pd.Timestamp("2026-10-28")
CFG = load_config()


def client(**kw):
    base = dict(client_id="C1", type_client="PP", segment="Particulier", agence_code="AG001",
                date_creation="2020-01-01", civilite="M.", nom="TRABELSI", prenom="Mohamed", sexe="M",
                date_naissance="1985-05-12", raison_sociale=None, forme_juridique=None, nationalite="TN",
                pays_residence="TN", statut_residence="RESIDENT", type_piece="CIN", num_piece="01234567",
                date_expiration_piece=None, telephone="+21698123456", email="m.trabelsi@gmail.com",
                adresse="12 Rue Ibn Khaldoun", ville="Tunis", code_postal="1000", profession="Ingénieur",
                niveau_risque="FAIBLE", is_pep=0, fatca_statut="NON_US", date_dernier_kyc="2025-01-10")
    base.update(kw)
    return base


def check(rule_id, *rows):
    """Retourne (population, anomalies) sous forme de listes de booléens."""
    df = prepare(pd.DataFrame(list(rows)), AS_OF)
    out = REGISTRY[rule_id](df, Ctx(AS_OF, CFG["controles"]))
    pop = out.population.fillna(False).astype(bool)
    return pop.tolist(), (out.anomalies.fillna(False).astype(bool) & pop).tolist()


class TestReferentiel(unittest.TestCase):
    def test_toutes_les_regles_sont_implementees(self):
        rules = load_rules(CFG)
        self.assertEqual(set(rules.rule_id) - set(REGISTRY), set())
        self.assertEqual(set(REGISTRY) - set(rules.rule_id), set())

    def test_client_propre_sans_anomalie(self):
        df = prepare(pd.DataFrame([client()]), AS_OF)
        ctx = Ctx(AS_OF, CFG["controles"])
        for rid, fn in REGISTRY.items():
            out = fn(df, ctx)
            anom = (out.anomalies.fillna(False).astype(bool) & out.population.fillna(False).astype(bool))
            self.assertFalse(anom.any(), rid)


class TestContacts(unittest.TestCase):
    def test_tel_format(self):
        valides = ["+21698123456", "98 123 456", "0021698123456", "+216 71 234 567", "+33 612345678"]
        invalides = ["2145678", "981234567", "+216 9812", "9812345a"]
        _, anom = check("CTC_TEL_FORMAT", *[client(telephone=t) for t in valides + invalides])
        self.assertEqual(anom, [False] * len(valides) + [True] * len(invalides))

    def test_tel_vide_hors_population_format(self):
        pop, _ = check("CTC_TEL_FORMAT", client(telephone=None), client(telephone="  "))
        self.assertEqual(pop, [False, False])

    def test_tel_fictif(self):
        _, anom = check("CTC_TEL_FICTIF", client(telephone="99999999"), client(telephone="+216 12345678"),
                        client(telephone="+21698123456"))
        self.assertEqual(anom, [True, True, False])

    def test_tel_partage(self):
        rows = [client(client_id=f"C{i}", telephone=t) for i, t in
                enumerate(["+21671011000", "71011000", "71 011 000", "0021671011000", "+21698123456"])]
        _, anom = check("CTC_TEL_PARTAGE", *rows)
        self.assertEqual(anom, [True, True, True, True, False])

    def test_email(self):
        _, anom = check("CTC_EMAIL_FORMAT", client(email=" M.Trabelsi@Gmail.com "), client(email="a.gmail.com"),
                        client(email="a b@gmail.com"), client(email="contact@ste.com.tn"))
        self.assertEqual(anom, [False, True, True, False])
        _, anom = check("CTC_EMAIL_JETABLE", client(email="x@yopmail.com"), client(email="x@gmail.com"))
        self.assertEqual(anom, [True, False])

    def test_code_postal_residents_uniquement(self):
        pop, anom = check("CTC_CP_FORMAT", client(code_postal="20 80"),
                          client(pays_residence="FR", code_postal="75011"))
        self.assertEqual(pop, [True, False])
        self.assertEqual(anom, [True, False])


class TestIdentite(unittest.TestCase):
    def test_doublon_piece(self):
        _, anom = check("ID_DOUBLON_PIECE", client(client_id="C1"), client(client_id="C2", num_piece="0123 4567"),
                        client(client_id="C3", num_piece="11111111"))
        self.assertEqual(anom, [True, True, False])

    def test_doublon_probable(self):
        _, anom = check("ID_DOUBLON_PROBABLE",
                        client(client_id="C1"),
                        client(client_id="C2", prenom="Mohammed", num_piece="19999999"),
                        client(client_id="C3", nom="GHARBI", prenom="Sonia", num_piece="18888888"))
        self.assertEqual(anom, [True, True, False])

    def test_doublon_probable_exclut_meme_piece(self):
        _, anom = check("ID_DOUBLON_PROBABLE", client(client_id="C1"), client(client_id="C2", prenom="Mohammed"))
        self.assertEqual(anom, [False, False])

    def test_dnais_invalide(self):
        _, anom = check("ID_DNAIS_INVALIDE", client(date_naissance="2030-01-01"),
                        client(date_naissance="1890-01-01"), client())
        self.assertEqual(anom, [True, True, False])

    def test_sexe_civilite(self):
        _, anom = check("ID_SEXE_CIVILITE", client(sexe="F", civilite="M."), client(sexe="F", civilite="Mlle"))
        self.assertEqual(anom, [True, False])

    def test_nom_caracteres(self):
        _, anom = check("ID_NOM_CARACTERES", client(nom="SELLAMI3"), client(prenom="Am#ira"), client(nom="BEN ALI"))
        self.assertEqual(anom, [True, True, False])


class TestReglementaire(unittest.TestCase):
    def test_cin_format(self):
        _, anom = check("KYC_CIN_FORMAT", client(num_piece="1234567"), client(num_piece="0123456A"),
                        client(num_piece="01 234 567"))
        self.assertEqual(anom, [True, True, False])

    def test_mf_format(self):
        pm = dict(type_client="PM", type_piece="MF")
        _, anom = check("KYC_MF_FORMAT", client(**pm, num_piece="1234567A/A/M/000"),
                        client(**pm, num_piece="1234567B"), client(**pm, num_piece="MF1234567"))
        self.assertEqual(anom, [False, False, True])

    def test_piece_expiree(self):
        etr = dict(nationalite="FR", type_piece="CARTE_SEJOUR", num_piece="CS1234567")
        pop, anom = check("KYC_PIECE_EXPIREE", client(**etr, date_expiration_piece="2026-10-01"),
                          client(**etr, date_expiration_piece="2027-10-01"), client())
        self.assertEqual(pop, [True, True, False])
        self.assertEqual(anom, [True, False, False])

    def test_revue_kyc_selon_risque(self):
        _, anom = check("KYC_REVUE_ECHUE",
                        client(niveau_risque="FAIBLE", date_dernier_kyc="2024-01-01"),  # 34 mois < 36
                        client(niveau_risque="ELEVE", date_dernier_kyc="2025-06-01"),   # 17 mois > 12
                        client(niveau_risque=None, date_dernier_kyc="2026-01-01"),      # règle la plus stricte
                        client(date_dernier_kyc=None))
        self.assertEqual(anom, [False, True, False, True])

    def test_pep(self):
        pop, anom = check("KYC_PEP_RISQUE", client(is_pep=1, niveau_risque="MOYEN"),
                          client(is_pep=1, niveau_risque="ELEVE"), client())
        self.assertEqual(pop, [True, True, False])
        self.assertEqual(anom, [True, False, False])

    def test_fatca_indice_us(self):
        pop, anom = check("KYC_FATCA_INDICE_US", client(nationalite="US", fatca_statut="NON_US"),
                          client(telephone="+1 6175550100", fatca_statut="US_PERSON"), client())
        self.assertEqual(pop, [True, True, False])
        self.assertEqual(anom, [True, False, False])

    def test_coherence_nationalite_document(self):
        _, anom = check("KYC_NAT_DOC", client(type_piece="PASSEPORT"),
                        client(nationalite="FR", type_piece="CIN"),
                        client(pays_residence="FR", statut_residence="NON_RESIDENT", type_piece="PASSEPORT"))
        self.assertEqual(anom, [True, True, False])

    def test_etranger_resident_carte_sejour(self):
        pop, anom = check("KYC_RES_DOC", client(nationalite="FR", type_piece="PASSEPORT"),
                          client(nationalite="FR", type_piece="CARTE_SEJOUR"), client())
        self.assertEqual(pop, [True, True, False])
        self.assertEqual(anom, [True, False, False])

    def test_statut_residence(self):
        _, anom = check("KYC_RES_STATUT", client(statut_residence="NON_RESIDENT"),
                        client(pays_residence="FR", statut_residence="NON_RESIDENT"))
        self.assertEqual(anom, [True, False])


class TestRegistre(unittest.TestCase):
    def test_cycle_de_vie(self):
        det = lambda ids: pd.DataFrame({"rule_id": "R1", "client_id": ids, "agence_code": "AG001",
                                        "segment": "Particulier"})
        d1, d2, d3 = pd.Timestamp("2026-01-31"), pd.Timestamp("2026-02-28"), pd.Timestamp("2026-03-31")
        reg = update_registry(pd.DataFrame(), det(["A", "B"]), d1)
        reg = update_registry(reg, det(["B", "C"]), d2)
        reg = update_registry(reg, det(["A", "C"]), d3).set_index("client_id")
        self.assertEqual(reg.loc["B", "statut"], "CORRIGEE")
        self.assertEqual(reg.loc["B", "date_correction"], d3)
        self.assertEqual(reg.loc["A", "statut"], "OUVERTE")       # réouverte
        self.assertEqual(reg.loc["A", "date_premiere_detection"], d1)
        self.assertEqual(reg.loc["C", "nb_detections"], 2)


if __name__ == "__main__":
    unittest.main()


class TestCleaning(unittest.TestCase):
    def test_deduction_residence_ignore_pays_vide(self):
        from dq_engine.cleaning import build_corrections
        df = prepare(pd.DataFrame([client(client_id="C1", pays_residence=None),
                                   client(client_id="C2", num_piece="07654321", statut_residence="NON_RESIDENT")]),
                     AS_OF)
        res = build_corrections(df, CFG)
        res = res[res.type_correction == "DEDUCTION_RESIDENCE"]
        self.assertEqual(res.client_id.tolist(), ["C2"])
        self.assertEqual(res.valeur_proposee.tolist(), ["RESIDENT"])
