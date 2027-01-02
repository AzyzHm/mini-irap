"""Report layout (one block list per page), exported to Word and PDF. No Streamlit here."""
import io
import re
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepInFrame, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from core.basemap import map_image
from core.colors import COLORS
from core.schema import REPORT_SECTIONS

# DejaVu ships with matplotlib and covers French characters
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
MARGIN = 1.6  # cm
LIMITS = (
    "Étoiles simplifiées : ce n’est pas une classification officielle iRAP.",
    "Occupants des véhicules seulement ; les problèmes piétons ne changent pas la note.",
    "Coûts indicatifs : un seul côté de la route, deux voies, certaines mesures sans prix.",
    "Document d’aide à la décision, à valider par un auditeur accrédité.",
)
SIMULATION_LIMIT = ("Après travaux : estimation, chaque mesure est supposée corriger entièrement le "
                    "défaut visé (double ligne : sens séparés par marquage ; gestion de la vitesse : "
                    "70 km/h respectés).")


def _clean(value):
    return re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(value))


def _number(value):
    """French style: 2 123 388 and 9,3."""
    if value is None:
        return "non chiffré"
    text = f"{value:,}".replace(",", "\u00a0").replace(".", ",")
    return text[:-2] if text.endswith(",0") else text


def stars_chart(before, after=None):
    figure = Figure(figsize=(7, 2.6), dpi=170)
    axes = figure.subplots()
    labels = [f"{r['etoiles']} ★" for r in before]
    series = [("Avant travaux", before, -0.2 if after else 0)]
    if after:
        series.append(("Après travaux (estimation)", after, 0.2))
    for name, rows, shift in series:
        bars = axes.bar([i + shift for i in range(5)], [r["pourcent"] for r in rows], width=0.38,
                        color=[COLORS[r["etoiles"]][0] for r in rows], edgecolor="black",
                        linewidth=0.5, hatch="///" if name.startswith("Après") else None,
                        label=name)
        axes.bar_label(bars, labels=[_number(r["pourcent"]) for r in rows], fontsize=6)
    axes.set_xticks(range(5), labels, fontsize=8)
    axes.set_ylabel("% des tronçons", fontsize=7)
    axes.tick_params(axis="y", labelsize=7)
    axes.spines[["top", "right"]].set_visible(False)
    axes.margins(y=0.15)
    if after:
        axes.legend(handles=[Patch(fc="white", ec="black", label="Avant travaux"),
                             Patch(fc="white", ec="black", hatch="///",
                                   label="Après travaux (estimation)")], fontsize=7, frameon=False)
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight")
    return buffer.getvalue()


def _paragraphs(text):
    return [("p", part.strip()) for part in text.split("\n") if part.strip()]


def _section(text, field):
    if not text.get(field):
        return []
    return [("h", REPORT_SECTIONS[field]), *_paragraphs(text[field])]


def _table(header, rows, shares):
    return ("table", ([header, *rows], shares))


def build_pages(facts, text, results):
    """The fixed report structure: one list of (kind, content) blocks per page.

    Facts saved by an older version have fewer keys, so the newer parts are optional.
    """
    text = text or {}
    simulation = facts.get("simulation_apres_travaux")
    after = simulation["repartition"] if simulation else None

    figures = [["Tronçons de 100 m", _number(facts["troncons"])],
               ["Longueur (km)", _number(facts["longueur_km"])],
               ["Routes", _number(facts["nombre_routes"])],
               ["3 étoiles ou plus (%)", _number(facts["pourcent_3_etoiles_ou_plus"])],
               [f"Cible {facts['cible_annee']} (%)", f"plus de {facts['cible_pourcent']}"],
               ["Données renseignées (%)", _number(facts["completude_moyenne_pourcent"])]]
    if simulation:
        figures.insert(4, ["3 étoiles ou plus après travaux, estimation (%)",
                           _number(simulation["pourcent_3_etoiles_ou_plus"])])
    header = ["Étoiles", "Tronçons", "%"]
    rows = [[r["etoiles"], _number(r["troncons"]), _number(r["pourcent"])] for r in facts["repartition"]]
    if after:
        header += ["Tronçons après", "% après"]
        for row, new in zip(rows, after):
            row += [_number(new["troncons"]), _number(new["pourcent"])]
    summary = [("title", "Rapport de sécurité routière"), *_section(text, "resume"),
               ("h", "Chiffres clés"), _table(["Indicateur", "Valeur"], figures, [3, 1]),
               _table(header, rows, [1] * len(header)),
               ("image", (stars_chart(facts["repartition"], after), 7))]

    zones = facts["zones_dangereuses"]
    map_page = [("h", "Carte"), ("image", (map_image(results, zones), 23))]

    diagnosis = [("h", "Zones dangereuses"), _table(
        ["N°", "Route", "PK (m)", "Étoiles", "Position", "Problèmes"],
        [[i, z["route"], _number(z["pk_m"]), z["etoiles"], f"{z['latitude']}, {z['longitude']}",
          z["problemes"]] for i, z in enumerate(zones, 1)], [0.6, 2.6, 0.9, 0.9, 1.7, 4.8])]
    if facts.get("routes_prioritaires"):
        diagnosis += [("h", "Routes prioritaires"), _table(
            ["Route", "Tronçons à 1-2 ★", "Part de la route (%)", "Problème principal", "Coût (TND)"],
            [[r["route"], f"{r['troncons_1_2_etoiles']} / {r['troncons']}",
              _number(r["pourcent_1_2_etoiles"]), r["probleme_principal"],
              _number(r["cout_chiffre_tnd"])] for r in facts["routes_prioritaires"]],
            [3, 1.3, 1.3, 3.8, 1.3])]
    diagnosis += _section(text, "analyse")

    gains = {e["mesure"]: e["troncons_atteignant_3_etoiles_avec_cette_seule_mesure"]
             for e in simulation["effet_par_mesure"]} if simulation else {}
    header = ["Mesure", "Tronçons", "Quantité", "Unité", "Coût (TND)"]
    rows = [[w["mesure"], _number(w["troncons"]), _number(w["quantite"]), w["unite"],
             _number(w["cout_tnd"])] for w in facts["travaux"]]
    shares = [4, 1.1, 1.1, 1.5, 1.4]
    if simulation:
        header.append("Passent à 3 ★ (seule)")
        for row in rows:
            row.append(gains.get(row[0], "sans effet"))
        shares.append(1.4)
    works = [("h", "Travaux proposés (tronçons à 1 et 2 étoiles)"), _table(header, rows, shares),
             ("p", f"Total chiffré : {_number(facts['cout_total_tnd'])} TND. "
                   f"Lignes sans prix : {_number(facts['lignes_sans_prix'])}."),
             *_section(text, "recommandations"), ("h", "Limites de l’analyse")]
    works += [("p", limit) for limit in LIMITS]
    if simulation:
        works.append(("p", SIMULATION_LIMIT))
    return [summary, map_page, diagnosis, works]


def _repeat_header(row):
    flag = OxmlElement("w:tblHeader")
    row._tr.get_or_add_trPr().append(flag)


def to_docx(pages):
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Cm(MARGIN))
    width = 21 - 2 * MARGIN
    document.styles["Normal"].font.size = Pt(9.5)
    for number, page in enumerate(pages):
        if number:
            document.paragraphs[-1].add_run().add_break(WD_BREAK.PAGE)
        for kind, content in page:
            if kind in ("title", "h"):
                document.add_heading(content, level=0 if kind == "title" else 1)
            elif kind == "p":
                document.add_paragraph(_clean(content))
            elif kind == "image":
                data, height = content
                picture = document.add_picture(io.BytesIO(data))
                # room is kept for the heading above the picture
                scale = min(Cm(width) / picture.width, Cm(height - 1) / picture.height)
                picture.width, picture.height = int(picture.width * scale), int(picture.height * scale)
            else:
                rows, shares = content
                table = document.add_table(rows=len(rows), cols=len(shares))
                table.style = "Light Grid Accent 1"
                table.autofit = False
                _repeat_header(table.rows[0])
                # Word reads cell widths, LibreOffice and Google Docs read the grid
                for column, share in zip(table.columns, shares):
                    column.width = Cm(width * share / sum(shares))
                for row, values in zip(table.rows, rows):
                    for cell, value, share in zip(row.cells, values, shares):
                        cell.width = Cm(width * share / sum(shares))
                        cell.text = _clean(value)
                        cell.paragraphs[0].paragraph_format.space_after = 0
                        cell.paragraphs[0].runs[0].font.size = Pt(8)
                document.add_paragraph().paragraph_format.space_after = 0
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _page_number(canvas, document):
    canvas.setFont("DejaVu", 8)
    canvas.drawCentredString(A4[0] / 2, 0.8 * cm, str(document.page))


def to_pdf(pages):
    pdfmetrics.registerFont(TTFont("DejaVu", FONTS / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONTS / "DejaVuSans-Bold.ttf"))
    styles = getSampleStyleSheet()
    for name, font in (("Title", "DejaVu-Bold"), ("Heading1", "DejaVu-Bold"), ("BodyText", "DejaVu")):
        styles[name].fontName = font
    styles["Heading1"].fontSize, styles["Heading1"].leading = 13, 17
    styles["BodyText"].fontSize, styles["BodyText"].leading = 9.5, 13
    small = styles["BodyText"].clone("small", fontSize=7, leading=9, spaceBefore=0)
    paragraph = lambda value, style: Paragraph(escape(_clean(value)), style)

    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=MARGIN * cm, rightMargin=MARGIN * cm,
                                 topMargin=MARGIN * cm, bottomMargin=MARGIN * cm)
    # the page frame keeps 6 points of padding on each side
    width, height = document.width - 12, document.height - 13
    story = []
    for number, page in enumerate(pages):
        flowables = []
        for kind, content in page:
            if kind in ("title", "h", "p"):
                style = {"title": "Title", "h": "Heading1", "p": "BodyText"}[kind]
                flowables.append(paragraph(content, styles[style]))
            elif kind == "image":
                data, max_height = content
                image = Image(io.BytesIO(data))
                image._restrictSize(width, max_height * cm)
                flowables.append(image)
            else:
                rows, shares = content
                table = Table([[paragraph(v, small) for v in row] for row in rows],
                              colWidths=[width * s / sum(shares) for s in shares], repeatRows=1)
                table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                           ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
                flowables += [table, Spacer(1, 0.25 * cm)]
        if number:
            story.append(PageBreak())
        # shrinks a page that is too full instead of spilling onto a mostly empty one
        story.append(KeepInFrame(width, height, flowables, mode="shrink"))
    document.build(story, onFirstPage=_page_number, onLaterPages=_page_number)
    return buffer.getvalue()