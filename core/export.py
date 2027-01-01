"""Report layout, exported to Word and PDF. No Streamlit here."""
import io
import math
import re
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from docx import Document
from docx.shared import Cm
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.colors import COLORS

# DejaVu ships with matplotlib and covers French characters
FONTS = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
LIMITS = (
    "Étoiles simplifiées : ce n’est pas une classification officielle iRAP.",
    "Occupants des véhicules seulement ; les problèmes piétons ne changent pas la note.",
    "Coûts indicatifs : un seul côté de la route, deux voies, certaines mesures sans prix.",
    "Document d’aide à la décision, à valider par un auditeur accrédité.",
)


def _clean(value):
    return re.sub(r"[\x00-\x08\x0b-\x1f]", "", str(value))


def map_image(results):
    """Route drawing coloured by stars, without background map (works offline)."""
    figure = Figure(figsize=(7, 5), dpi=150)
    axes = figure.subplots()
    lines = [[(r.lon1, r.lat1), (r.lon2, r.lat2)] for r in results.itertuples()]
    axes.add_collection(LineCollection(lines, colors=[COLORS[s][0] for s in results["etoiles"]],
                                       linewidths=2.5))
    axes.autoscale()
    axes.set_aspect(1 / math.cos(math.radians(results["lat1"].mean())), adjustable="datalim")
    for stars, (color, _) in COLORS.items():
        axes.plot([], [], color=color, label=f"{stars} ★")
    axes.legend(loc="best", fontsize=7)
    axes.tick_params(labelsize=6)
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", bbox_inches="tight")
    return buffer.getvalue()


def build_blocks(facts, text, results):
    """The fixed report structure: (kind, content) pairs."""
    text = text or {}
    cost = lambda value: "non chiffré" if value is None else str(value)
    blocks = [("title", "Rapport de sécurité routière")]
    if text:
        blocks += [("h", "Résumé"), ("p", text["resume"])]
    blocks += [
        ("h", "Chiffres clés"),
        ("table", [["Indicateur", "Valeur"],
                   ["Tronçons de 100 m", facts["troncons"]],
                   ["Longueur (km)", facts["longueur_km"]],
                   ["Routes", facts["nombre_routes"]],
                   ["3 étoiles ou plus (%)", facts["pourcent_3_etoiles_ou_plus"]],
                   [f"Cible {facts['cible_annee']} (%)", facts["cible_pourcent"]],
                   ["Données renseignées (%)", facts["completude_moyenne_pourcent"]]]),
        ("table", [["Étoiles", "Tronçons", "%"]] +
                  [[r["etoiles"], r["troncons"], r["pourcent"]] for r in facts["repartition"]]),
        ("h", "Carte"),
        ("image", map_image(results)),
        ("h", "Zones dangereuses"),
        ("table", [["Route", "PK (m)", "Étoiles", "Position", "Problèmes"]] +
                  [[z["route"], z["pk_m"], z["etoiles"], f"{z['latitude']}, {z['longitude']}",
                    z["problemes"]] for z in facts["zones_dangereuses"]]),
    ]
    if text:
        blocks += [("p", text["analyse"])]
    blocks += [
        ("h", "Travaux proposés (tronçons à 1 et 2 étoiles)"),
        ("table", [["Mesure", "Tronçons", "Quantité", "Unité", "Coût (TND)"]] +
                  [[w["mesure"], w["troncons"], w["quantite"], w["unite"], cost(w["cout_tnd"])]
                   for w in facts["travaux"]]),
        ("p", f"Total chiffré : {facts['cout_total_tnd']} TND. "
              f"Lignes sans prix : {facts['lignes_sans_prix']}."),
    ]
    if text:
        blocks += [("h", "Recommandations"), ("p", text["recommandations"])]
    blocks += [("h", "Limites de l’analyse")] + [("p", limit) for limit in LIMITS]
    return blocks


def to_docx(blocks):
    document = Document()
    for kind, content in blocks:
        if kind in ("title", "h"):
            document.add_heading(content, level=0 if kind == "title" else 1)
        elif kind == "p":
            document.add_paragraph(_clean(content))
        elif kind == "image":
            document.add_picture(io.BytesIO(content), width=Cm(15))
        else:
            table = document.add_table(rows=len(content), cols=len(content[0]))
            table.style = "Light Grid Accent 1"
            for row, values in zip(table.rows, content):
                for cell, value in zip(row.cells, values):
                    cell.text = _clean(value)
            document.add_paragraph()
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def to_pdf(blocks):
    pdfmetrics.registerFont(TTFont("DejaVu", FONTS / "DejaVuSans.ttf"))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", FONTS / "DejaVuSans-Bold.ttf"))
    styles = getSampleStyleSheet()
    for name, font in (("Title", "DejaVu-Bold"), ("Heading1", "DejaVu-Bold"), ("BodyText", "DejaVu")):
        styles[name].fontName = font
    small = styles["BodyText"].clone("small", fontSize=7, leading=9)
    paragraph = lambda value, style: Paragraph(escape(_clean(value)), style)

    buffer = io.BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm)
    story = []
    for kind, content in blocks:
        if kind in ("title", "h", "p"):
            style = {"title": "Title", "h": "Heading1", "p": "BodyText"}[kind]
            story.append(paragraph(content, styles[style]))
        elif kind == "image":
            image = Image(io.BytesIO(content))
            image._restrictSize(document.width, 12 * cm)
            story.append(image)
        else:
            # the last column holds the longest text in the zones table
            shares = [3, 1, 1, 2.5, 4] if len(content[0]) == 5 else [1] * len(content[0])
            widths = [document.width * s / sum(shares) for s in shares]
            table = Table([[paragraph(v, small) for v in row] for row in content],
                          colWidths=widths, repeatRows=1)
            table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                                       ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                                       ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story += [table, Spacer(1, 0.3 * cm)]
    document.build(story)
    return buffer.getvalue()