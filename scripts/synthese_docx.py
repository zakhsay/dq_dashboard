"""Convertit docs/synthese_resultats.md en document Word (docs/synthese_resultats.docx) pour le rapport de stage.

Pandoc fait la conversion (titres, tableaux, figures) ; python-docx applique ensuite la mise en forme : A4, polices,
bordures et en-têtes de tableaux, largeur des figures, numéros de page.

Usage : python scripts/synthese_docx.py   (après scripts/figures_synthese.py)
"""
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "synthese_resultats.md"
OUT = ROOT / "docs" / "synthese_resultats.docx"

POLICE = "Calibri"
BLEU = RGBColor(0x1F, 0x3A, 0x5F)
GRIS = RGBColor(0x59, 0x59, 0x59)
FOND_ENTETE = "DCE6F2"
BORDURE = "A6A6A6"
LARGEUR_TEXTE = Cm(17)          # A4 (21 cm) moins deux marges de 2 cm


def pandoc():
    subprocess.run(["pandoc", SRC.name, "-f", "markdown", "-t", "docx", "-o", str(OUT), "-M", "lang=fr-FR",
                    "--resource-path", "."], cwd=SRC.parent, check=True)


def styles(doc):
    for nom in ("Normal", "Body Text", "First Paragraph", "Compact", "Block Text"):
        if nom in [s.name for s in doc.styles]:
            st = doc.styles[nom]
            st.font.name, st.font.size = POLICE, Pt(10.5)
            st.element.rPr.rFonts.set(qn("w:eastAsia"), POLICE)
    for nom, taille in (("Title", 20), ("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        if nom in [s.name for s in doc.styles]:
            st = doc.styles[nom]
            st.font.name, st.font.size, st.font.bold, st.font.color.rgb = POLICE, Pt(taille), True, BLEU
            st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(14), Pt(6)
            st.paragraph_format.keep_with_next = True
    if "Image Caption" in [s.name for s in doc.styles]:
        st = doc.styles["Image Caption"]
        st.font.name, st.font.size, st.font.italic, st.font.color.rgb = POLICE, Pt(9), True, GRIS
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st.paragraph_format.space_after = Pt(10)


def page(doc):
    for s in doc.sections:
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
        p = s.footer.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        for tag, texte in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = texte
            run._r.append(el)
        run.font.size, run.font.color.rgb = Pt(9), GRIS


def bordures(table):
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)
    b = OxmlElement("w:tblBorders")
    for cote in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{cote}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), BORDURE)
        b.append(el)
    tbl_pr.append(b)


def fond(cell, couleur):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), couleur)
    tc_pr.append(shd)


def largeurs(table):
    """Largeur des colonnes proportionnelle à la longueur du texte (bornée), sur toute la largeur de la page."""
    n = len(table.columns)
    # minimum : l'en-tête tient sur une ligne ; maximum : les colonnes de commentaire ne dévorent pas les autres
    poids = [max(min(max(len(row.cells[j].text) for row in table.rows), 60), len(table.rows[0].cells[j].text) + 4, 10)
             for j in range(n)]
    cols = [int(LARGEUR_TEXTE * w / sum(poids)) for w in poids]
    table.autofit = False
    grid = table._tbl.tblGrid.findall(qn("w:gridCol"))
    for j, w in enumerate(cols):
        grid[j].set(qn("w:w"), str(w // 635))          # EMU -> twips
        for row in table.rows:
            row.cells[j].width = w


def tableaux(doc):
    for table in doc.tables:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        bordures(table)
        largeurs(table)
        for i, row in enumerate(table.rows):
            tr_pr = row._tr.get_or_add_trPr()
            tr_pr.append(OxmlElement("w:cantSplit"))       # une ligne n'est jamais coupée entre deux pages
            if i == 0:
                # ligne d'en-tête répétée en haut de page si le tableau est coupé
                tr_pr.append(OxmlElement("w:tblHeader"))
            for cell in row.cells:
                if i == 0:
                    fond(cell, FOND_ENTETE)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(2)
                    for r in p.runs:
                        r.font.size = Pt(9)
                        r.font.name = POLICE
                        if i == 0:
                            r.font.bold = True


def figures(doc):
    for shape in doc.inline_shapes:
        if shape.width > LARGEUR_TEXTE:
            ratio = LARGEUR_TEXTE / shape.width
            shape.width, shape.height = LARGEUR_TEXTE, int(shape.height * ratio)
    for p in doc.paragraphs:
        if p._p.xpath(".//pic:pic"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True


def note_donnees_simulees(doc):
    """La première citation (avertissement « données simulées ») est mise en évidence par un fond gris clair."""
    for p in doc.paragraphs:
        if p.style.name == "Block Text" and p.text.startswith("Données simulées"):
            p_pr = p._p.get_or_add_pPr()
            shd = OxmlElement("w:shd")
            shd.set(qn("w:val"), "clear")
            shd.set(qn("w:color"), "auto")
            shd.set(qn("w:fill"), "F2F2F2")
            p_pr.append(shd)
            break


def fin_de_document(doc):
    """Word impose un paragraphe après un tableau final ; masqué, il ne crée plus de page blanche."""
    # derniers éléments de contenu, hors propriétés de section et signets laissés par pandoc
    contenu = [el for el in doc.element.body if el.tag not in (qn("w:sectPr"), qn("w:bookmarkEnd"))]
    dernier = contenu[-1]
    if dernier.tag == qn("w:tbl"):
        p = doc.add_paragraph()
    elif dernier.tag == qn("w:p") and not "".join(dernier.itertext()).strip():
        p = doc.paragraphs[-1]
    else:
        return
    p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(0)
    r_pr = OxmlElement("w:rPr")
    for tag in ("w:vanish", "w:sz"):
        el = OxmlElement(tag)
        if tag == "w:sz":
            el.set(qn("w:val"), "2")
        r_pr.append(el)
    p._p.get_or_add_pPr().append(r_pr)


def main():
    pandoc()
    doc = Document(OUT)
    styles(doc)
    page(doc)
    tableaux(doc)
    figures(doc)
    note_donnees_simulees(doc)
    fin_de_document(doc)
    doc.core_properties.title = "Synthèse des résultats — Qualité du référentiel client"
    doc.save(OUT)
    print(f"Document Word : {OUT}")


if __name__ == "__main__":
    main()
