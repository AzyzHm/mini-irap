"""Countermeasures and indicative costs per segment. No Streamlit here."""
import tomllib
from pathlib import Path

import pandas as pd

from core.scoring import FIXED_OBSTACLES, pedestrian_problems, roadside_problem

CONFIG_PATH = Path(__file__).parent.parent / "config" / "countermeasures.toml"
PLAN_COLUMNS = ["segment_id", "route", "pk_debut", "etoiles", "mesure", "quantite", "unite", "cout"]
UNITS = {"km": "km", "lane_km": "voie.km", "side_km": "km (un côté)", "unit": "unité"}
PEDESTRIAN_MEASURES = {"trottoir_absent": "trottoir", "trottoir_encombre": "degager_trottoir",
                       "passage_absent": "passage_pieton"}


def load_measures(path=CONFIG_PATH):
    with open(path, "rb") as file:
        return tomllib.load(file)


def choose_measures(segment):
    """Keys of the measures that answer the problems of one scored segment."""
    chosen = []
    roadside = roadside_problem(segment)
    if roadside == "extremite":
        chosen.append("traiter_extremite")
    elif roadside == "obstacle":
        fixed = segment["obstacle_type"] in FIXED_OBSTACLES
        chosen.append("glissiere" if fixed else "supprimer_obstacle")
    if segment["separation"] == "aucune":
        chosen.append("double_ligne")
        if segment["plafonne"] or segment["vitesse"] > 70:
            chosen.append("gestion_vitesse")
    if segment["accotement"] in ("absent", "non_revetu"):
        chosen.append("accotement")
    if segment["marquage"] in ("absent", "efface"):
        chosen.append("marquage")
    if segment["intersection"] in ("t", "x"):
        chosen.append(f"tourne_gauche_{segment['intersection']}")
    if segment["courbe"] == "oui":
        chosen.append("virage")
    pedestrians = pedestrian_problems(segment)
    chosen += [measure for problem, measure in PEDESTRIAN_MEASURES.items() if problem in pedestrians]
    return chosen


def to_plan_frame(records):
    """Stored works back to a table, unpriced rows as empty numbers."""
    return pd.DataFrame(records, columns=PLAN_COLUMNS).astype({"cout": "float"})


def build_plan(results, config=None):
    """One row per (segment, measure). cout is empty when Table 4 gives no price."""
    config = config or load_measures()
    base = config["assumptions"]
    quantities = {
        "km": base["segment_km"],
        "lane_km": base["segment_km"] * base["lanes"],
        "side_km": base["segment_km"] * base["sides"],
        "unit": 1,
    }
    rows = []
    for segment in results.to_dict("records"):
        for key in choose_measures(segment):
            measure = config["measures"][key]
            quantity = quantities[measure["per"]]
            price = measure.get("price")
            rows.append({
                **{column: segment[column] for column in PLAN_COLUMNS[:4]},
                "mesure": measure["label"],
                "quantite": quantity,
                "unite": UNITS[measure["per"]],
                "cout": None if price is None else round(price * quantity, 2),
            })
    return to_plan_frame(rows)


def summarize(plan):
    """Totals per measure, most expensive first. Unpriced measures stay empty."""
    grouped = plan.groupby(["mesure", "unite"], as_index=False).agg(
        troncons=("segment_id", "count"),
        quantite=("quantite", "sum"),
        cout=("cout", lambda costs: costs.sum(min_count=1)),
    )
    return grouped.sort_values("cout", ascending=False, na_position="last")