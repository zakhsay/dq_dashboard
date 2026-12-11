"""Validation de la requête SQL de l'agent : portage à l'identique de n8n/code/valider_sql.js (mêmes cas de test)."""
import re

VUES = ("V_DQ_KPI_AGENCE", "V_DQ_REGLES")
MAX_LIGNES = 100
INTERDITS = (
    "INSERT", "UPDATE", "DELETE", "MERGE", "DROP", "ALTER", "CREATE", "TRUNCATE", "EXEC", "EXECUTE", "GRANT",
    "REVOKE", "DENY", "INTO", "OPENROWSET", "OPENQUERY", "OPENDATASOURCE", "BULK", "SHUTDOWN", "DBCC", "WAITFOR",
    "BACKUP", "RESTORE", "KILL", "DECLARE", "SET", "USE", "UNION", "INFORMATION_SCHEMA",
)


def _refus(motif: str) -> dict:
    return {"ok": False, "motif": motif}


def valider_requete(brute) -> dict:
    sql = re.sub(r";+\s*$", "", str(brute or "").strip()).strip()
    if not sql:
        return _refus("requête vide")
    if len(sql) > 2000:
        return _refus("requête trop longue")
    if re.search(r"--|/\*|\*/", sql):
        return _refus("les commentaires SQL ne sont pas autorisés")

    sans_litteraux = re.sub(r"N?'(?:[^']|'')*'", "''", sql)
    if "'" in sans_litteraux.replace("''", ""):
        return _refus("chaîne de caractères non fermée")
    if ";" in sans_litteraux:
        return _refus("une seule instruction est autorisée")
    if not re.match(r"SELECT\b", sans_litteraux, re.I):
        return _refus("seules les requêtes SELECT sont autorisées")
    for mot in INTERDITS:
        if re.search(rf"\b{mot}\b", sans_litteraux, re.I | re.A):
            return _refus(f"mot-clé interdit : {mot}")
    if re.search(r"@@|\bsys\.|\bxp_|\bsp_", sans_litteraux, re.I):
        return _refus("objet système interdit")
    objet = re.search(r"(?<!\w)(REF_|DQ_|DIM_)\w+", sans_litteraux, re.I)
    if objet:
        return _refus(f"objet non autorisé : {objet.group(0)}")

    sources = [m.replace("[", "").replace("]", "").split(".")[-1].upper()
               for m in re.findall(r"\b(?:FROM|JOIN)\s+([\[\]\w.]+)", sans_litteraux, re.I)]
    if not sources:
        return _refus("aucune vue interrogée")
    autres = [s for s in sources if s not in VUES]
    if autres:
        return _refus(f"seules les vues {' et '.join(VUES)} sont autorisées (reçu : {', '.join(autres)})")

    limit = re.search(r"\bLIMIT\s+(\d+)\s*$", sans_litteraux, re.I)
    if limit:
        sql = re.sub(r"\bLIMIT\s+\d+\s*$", "", sql, flags=re.I).strip()
    top = re.match(r"SELECT\s+(?:DISTINCT\s+)?TOP\s*\(?\s*(\d+)", sans_litteraux, re.I)
    if top:
        if int(top.group(1)) > MAX_LIGNES:
            sql = re.sub(r"(\bTOP\s*\(?\s*)\d+", rf"\g<1>{MAX_LIGNES}", sql, count=1, flags=re.I)
    else:
        n = min(int(limit.group(1)) if limit else MAX_LIGNES, MAX_LIGNES)
        sql = re.sub(r"^SELECT\s+(DISTINCT\s+)?",
                     lambda m: f"SELECT {'DISTINCT ' if m.group(1) else ''}TOP {n} ", sql, count=1, flags=re.I)
    return {"ok": True, "requete": sql, "vues": ";".join(dict.fromkeys(sources))}
