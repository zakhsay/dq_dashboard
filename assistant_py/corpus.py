"""Découpage du corpus : portage de n8n/code/decouper_sections.js, puis découpage récursif (~500 tokens).

Le découpeur récursif reproduit celui de n8n (LangChain RecursiveCharacterTextSplitter) : séparateurs essayés dans
l'ordre « paragraphe, ligne, espace, caractère », morceaux de CHUNK_SIZE caractères au plus, chevauchement CHUNK_OVERLAP.
"""
import re
from pathlib import Path

from .config import CHUNK_OVERLAP, CHUNK_SIZE, ROOT

DOSSIER = ROOT / "rag_docs"
SEPARATEURS = ["\n\n", "\n", " ", ""]


def lire_en_tete(texte: str):
    m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---\r?\n", texte)
    if not m:
        return {}, texte
    meta = {}
    for ligne in m.group(1).splitlines():
        kv = re.match(r"^(\w+)\s*:\s*(.*)$", ligne)
        if kv:
            meta[kv.group(1)] = kv.group(2).strip()
    return meta, texte[m.end():]


def decouper_sections(texte: str, source: str) -> list[dict]:
    meta, corps = lire_en_tete(texte)
    titre = meta.get("titre", source)
    chemin: list[str] = []
    contenu: list[str] = []
    sections = []

    def emettre():
        c = "\n".join(contenu).strip()
        if c:
            section = " > ".join(x for x in chemin if x) or "Introduction"
            sections.append({"texte": f"{titre} — {section}\n\n{c}", "source": source, "titre": titre,
                             "section": section, "domaine": meta.get("domaine", ""),
                             "version": meta.get("version", ""), "date": meta.get("date", "")})
        contenu.clear()

    for ligne in corps.splitlines():
        h = re.match(r"^(#{1,3})\s+(.*)$", ligne)
        if not h:
            contenu.append(ligne)
            continue
        emettre()
        niveau, libelle = len(h.group(1)), h.group(2).strip()
        if niveau == 1:
            titre, chemin = libelle, []
        elif niveau == 2:
            chemin = [libelle]
        else:
            chemin = (chemin[:1] or [""]) + [libelle]
    emettre()
    return sections


def _fusionner(morceaux: list[str], sep: str) -> list[str]:
    docs, courant, taille = [], [], 0
    for m in morceaux:
        if taille + len(m) + (len(sep) if courant else 0) > CHUNK_SIZE and courant:
            docs.append(sep.join(courant).strip())
            while courant and (taille > CHUNK_OVERLAP or taille + len(m) + len(sep) > CHUNK_SIZE):
                taille -= len(courant[0]) + (len(sep) if len(courant) > 1 else 0)
                courant.pop(0)
        courant.append(m)
        taille += len(m) + (len(sep) if len(courant) > 1 else 0)
    if courant:
        docs.append(sep.join(courant).strip())
    return [d for d in docs if d]


def decoupage_recursif(texte: str, separateurs=SEPARATEURS) -> list[str]:
    if len(texte) <= CHUNK_SIZE:
        return [texte]
    sep = next((s for s in separateurs if s == "" or s in texte), "")
    reste = separateurs[separateurs.index(sep) + 1:] if sep else []
    parties = texte.split(sep) if sep else list(texte)
    resultat, bons = [], []
    for p in parties:
        if len(p) <= CHUNK_SIZE:
            bons.append(p)
        else:
            if bons:
                resultat += _fusionner(bons, sep)
                bons = []
            resultat += decoupage_recursif(p, reste) if reste else [p]
    if bons:
        resultat += _fusionner(bons, sep)
    return resultat


def morceaux(dossier: Path = DOSSIER) -> list[dict]:
    """Tous les morceaux du corpus avec leurs métadonnées (équivalent des nœuds Code + chargeur + découpeur de W1)."""
    sortie = []
    for f in sorted(dossier.glob("*.md")):
        for s in decouper_sections(f.read_text(encoding="utf-8"), f.name):
            meta = {k: v for k, v in s.items() if k != "texte"}
            for i, m in enumerate(decoupage_recursif(s["texte"])):
                sortie.append({"texte": m, **meta, "morceau": i})
    return sortie
