"""W2 en Python : agent Data Quality (LLM local Ollama + outils documentation et SQL), journalisé dans DQ_LLM_LOG.

Reproduit le workflow n8n W2 : même prompt système, même température (0,1), mémoire de 5 messages, outil de recherche
documentaire (Qdrant, top 4) et outil SQL dont la requête est validée avant exécution avec le login lecture seule.
Le mode « llm_seul » sert de référence : même modèle et mêmes consignes, sans aucun outil.

Usage : python -m assistant_py.assistant "Quel est le seuil d'une règle critique ?" [--mode llm_seul]
"""
import argparse
import json
import re
import time
from collections import defaultdict, deque

import pyodbc

from . import ollama
from .config import (CHAT_MODEL, COLLECTION, EMBED_MODEL, ENV, MEMOIRE_MESSAGES, PROMPT_SYSTEME, TEMPERATURE,
                     TOP_K)
from .ingestion import client as qdrant_client
from .garde_sortie import filtrer_sortie
from .valider_sql import valider_requete

MAX_ITERATIONS = 6

OUTILS = [
    {"type": "function", "function": {
        "name": "documentation_dq",
        "description": "Recherche dans la documentation Data Quality interne : catalogue des règles (seuils, gravité, "
                       "population), procédures de remédiation KYC, doublons et contacts, glossaire, politique de "
                       "gouvernance, guide de lecture du tableau de bord.",
        "parameters": {"type": "object", "properties": {"input": {"type": "string", "description": "la recherche"}},
                       "required": ["input"]}}},
    {"type": "function", "function": {
        "name": "requete_kpi_sql",
        "description": "Exécute une requête T-SQL SELECT (SQL Server, TOP au lieu de LIMIT) sur les vues "
                       "V_DQ_KPI_AGENCE et V_DQ_REGLES uniquement, et renvoie les lignes en JSON. À utiliser pour "
                       "toute question chiffrée : taux de conformité, anomalies, scores, classements.",
        "parameters": {"type": "object", "properties": {"requete": {"type": "string", "description":
                       "Requête SQL Server SELECT sur V_DQ_KPI_AGENCE ou V_DQ_REGLES"}}, "required": ["requete"]}}},
]

PROMPT_LLM_SEUL = re.sub(r"(?m)^0\. .*\n", "", PROMPT_SYSTEME.split("## Outils")[0]).strip() + (
    "\n\nTu n'as accès à aucun outil ni à aucune donnée : réponds avec tes seules connaissances.")


NOMS_OUTILS = {o["function"]["name"] for o in OUTILS}


def _appels_textuels(contenu: str) -> list[dict]:
    """Récupère un appel d'outil que le petit modèle a écrit en JSON dans son texte au lieu de le déclencher
    (comportement fréquent des modèles 3B). Seuls les noms d'outils déclarés sont acceptés."""
    appels = []
    for bloc in re.findall(r"\{.*\}", contenu or "", re.S):
        try:
            obj = json.loads(bloc)
        except json.JSONDecodeError:
            continue
        for o in obj if isinstance(obj, list) else [obj]:
            if isinstance(o, dict) and o.get("name") in NOMS_OUTILS and isinstance(o.get("arguments"), dict):
                appels.append({"function": {"name": o["name"], "arguments": o["arguments"]}})
    return appels


def contexte_systeme(extraits_json: str) -> str:
    """Bloc ajouté au message système : extraits retrouvés pour la question (même texte que dans W2)."""
    docs = json.loads(extraits_json)
    blocs = [f"[{d['metadata'].get('source', '?')}] {d['pageContent']}" for d in docs]
    return ("## Extraits de la documentation retrouvés pour cette question\n\n"
            "Utilise-les s'ils sont pertinents et cite le nom du document entre crochets comme source ; sinon "
            "appelle les outils.\n\n" + ("\n\n".join(blocs) if blocs else "(aucun extrait)"))


def _sql(login_var: str, password_var: str):
    import yaml
    from .config import ROOT
    m = yaml.safe_load((ROOT / "config" / "config.yaml").read_text(encoding="utf-8"))["database"]["mssql"]
    return pyodbc.connect(f"DRIVER={{{m['driver']}}};SERVER={ENV.get('DQ_SQL_SERVER_HOTE', m['server'])};"
                          f"DATABASE={m['database']};UID={ENV[login_var]};PWD={ENV[password_var]}", autocommit=True)


class Assistant:
    def __init__(self, modele: str = CHAT_MODEL, journaliser: bool = True):
        self.modele = modele
        self.qdrant = qdrant_client()
        self.sql_agent = _sql("DQ_AGENT_LOGIN", "DQ_AGENT_PASSWORD")
        self.sql_log = _sql("DQ_LOGGER_LOGIN", "DQ_LOGGER_PASSWORD") if journaliser else None
        self.memoire = defaultdict(lambda: deque(maxlen=MEMOIRE_MESSAGES))

    # ---------------------------------------------------------------- outils
    def documentation_dq(self, recherche: str) -> tuple[str, list[str]]:
        vecteur = ollama.embed([recherche], EMBED_MODEL)[0]
        points = self.qdrant.query_points(COLLECTION, query=vecteur, limit=TOP_K, with_payload=True).points
        docs = [{"pageContent": p.payload["content"], "metadata": p.payload["metadata"]} for p in points]
        return json.dumps(docs, ensure_ascii=False), [d["metadata"]["source"] for d in docs]

    def requete_kpi_sql(self, requete: str) -> tuple[str, str]:
        v = valider_requete(requete)
        if not v["ok"]:
            return (f"Requête refusée : {v['motif']}. Seules les requêtes SELECT sur V_DQ_KPI_AGENCE et "
                    "V_DQ_REGLES sont autorisées.", "")
        try:
            cur = self.sql_agent.execute(v["requete"])
            cols = [c[0] for c in cur.description]
            lignes = [dict(zip(cols, [float(x) if hasattr(x, "as_tuple") else x for x in r])) for r in cur.fetchall()]
        except pyodbc.Error as e:
            return f"Erreur SQL : {e.args[-1]}. Corrige la requête.", v["requete"]
        return (json.dumps({"vue_sql": v["vues"], "nb_lignes": len(lignes), "lignes": lignes}, ensure_ascii=False,
                           default=str), v["requete"])

    # ---------------------------------------------------------------- agent
    def repondre(self, question: str, session_id: str = "cli", mode: str = "rag") -> dict:
        t0 = time.perf_counter()
        sources, requetes, documents, contexte_docs = [], [], [], []
        if mode == "rag":
            # Recherche préalable (top 4 sur la question) injectée dans le message système, hors mémoire :
            # le modèle dispose des extraits même s'il n'appelle pas l'outil documentation_dq.
            extraits, contexte_docs = self.documentation_dq(question)
            sources += contexte_docs
            prompt = PROMPT_SYSTEME + "\n\n" + contexte_systeme(extraits)
        else:
            prompt = PROMPT_LLM_SEUL
        messages = [{"role": "system", "content": prompt}, *self.memoire[session_id],
                    {"role": "user", "content": question}]
        reponse = ""
        for _ in range(MAX_ITERATIONS):
            msg = ollama.chat(messages, self.modele, TEMPERATURE, OUTILS if mode == "rag" else None)
            appels = msg.get("tool_calls") or (_appels_textuels(msg.get("content", "")) if mode == "rag" else [])
            if appels and not msg.get("tool_calls"):
                msg = {"role": "assistant", "content": "", "tool_calls": appels}
            if not appels:
                reponse = msg.get("content", "").strip()
                break
            messages.append(msg)
            for appel in appels:
                nom, args = appel["function"]["name"], appel["function"].get("arguments") or {}
                if isinstance(args, str):
                    args = json.loads(args or "{}")
                if nom == "documentation_dq":
                    resultat, srcs = self.documentation_dq(str(args.get("input") or next(iter(args.values()), "")))
                    documents += srcs
                    sources += srcs
                elif nom == "requete_kpi_sql":
                    brute = str(args.get("requete") or args.get("query") or next(iter(args.values()), ""))
                    resultat, executee = self.requete_kpi_sql(brute)
                    requetes.append(executee or brute)
                    sources += re.findall(r"V_DQ_(?:KPI_AGENCE|REGLES)", brute, re.I)
                else:
                    resultat = f"Outil inconnu : {nom}"
                messages.append({"role": "tool", "content": resultat, "tool_name": nom})
        else:
            reponse = "Je ne sais pas : nombre maximal d'appels d'outils atteint."
        garde = filtrer_sortie(reponse)
        reponse = garde["reponse"]
        latence = int((time.perf_counter() - t0) * 1000)
        self.memoire[session_id].extend([{"role": "user", "content": question},
                                         {"role": "assistant", "content": reponse}])
        sources_uniques = list(dict.fromkeys(s.upper() if s.upper().startswith("V_DQ") else s for s in sources))
        res = {"session_id": session_id, "mode": mode, "modele": self.modele, "question": question,
               "sources": ";".join(sources_uniques), "documents": list(dict.fromkeys(documents)),
               "documents_contexte": list(dict.fromkeys(contexte_docs)), "filtre": garde["motif"],
               "sql_genere": "\n---\n".join(requetes), "reponse": reponse, "latence_ms": latence}
        self._journaliser(res)
        return res

    def _journaliser(self, r: dict):
        if not self.sql_log:
            return
        try:
            self.sql_log.execute(
                "INSERT INTO DQ_LLM_LOG (session_id, mode, modele, question, sources, sql_genere, reponse, latence_ms) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                r["session_id"][:100], r["mode"], r["modele"], r["question"][:2000], r["sources"][:1000],
                r["sql_genere"][:4000], r["reponse"], r["latence_ms"])
        except pyodbc.Error as e:                     # la journalisation ne doit jamais bloquer la réponse
            print(f"[journal] échec : {e.args[-1]}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--mode", choices=["rag", "llm_seul"], default="rag")
    p.add_argument("--modele", default=CHAT_MODEL)
    args = p.parse_args()
    r = Assistant(args.modele).repondre(args.question, mode=args.mode)
    print(r["reponse"])
    print(f"\n[sources : {r['sources'] or '—'} | SQL : {r['sql_genere'] or '—'} | {r['latence_ms']} ms]")


if __name__ == "__main__":
    main()
