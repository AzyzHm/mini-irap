"""Countermeasures and indicative costs per segment. No Streamlit here."""
import tomllib
from pathlib import Path

import pandas as pd

CONFIG_PATH = Path(__file__).parent.parent / "config" / "countermeasures.toml"
PLAN_COLUMNS = ["segment_id", "route", "pk_debut", "etoiles", "mesure", "quantite", "unite", "cout"]
UNITS = {"km": "km", "lane_km": "voie.km", "side_km": "km (un côté)", "unit": "unité"}


def load_measures(path=CONFIG_PATH):
    with open(path, "rb") as file:
        return tomllib.load(file)


def choose_measures(segment):
    """Keys of the measures that answer the problems of one scored segment."""
    chosen = []
    if segment["glissiere"] == "extremite_dangereuse":
        chosen.append("traiter_extremite")
    elif segment["glissiere"] == "absente" and segment["obstacle_distance"] == "moins_5m":
        # ditches and structures cannot be removed: protect them
        fixed = segment["obstacle_type"] in ("fosse", "ouvrage")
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
    if segment["pietons"] == "oui":
        if segment["trottoir"] == "absent":
            chosen.append("trottoir")
        elif segment["trottoir"] == "encombre":
            chosen.append("degager_trottoir")
        if segment["passage_pieton"] == "non":
            chosen.append("passage_pieton")
    return chosen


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
    return pd.DataFrame(rows, columns=PLAN_COLUMNS).astype({"cout": "float"})


def summarize(plan):
    """Totals per measure, most expensive first. Unpriced measures stay empty."""
    grouped = plan.groupby(["mesure", "unite"], as_index=False).agg(
        troncons=("segment_id", "count"),
        quantite=("quantite", "sum"),
        cout=("cout", lambda costs: costs.sum(min_count=1)),
    )
    return grouped.sort_values("cout", ascending=False, na_position="last")