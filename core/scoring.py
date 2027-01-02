"""Star rating per segment (vehicle occupants). No Streamlit here."""
import tomllib
from pathlib import Path

import pandas as pd

from core.schema import COLUMNS

CONFIG_PATH = Path(__file__).parent.parent / "config" / "scoring.toml"

# columns that count for data completeness
SCORED = ("obstacle_distance", "glissiere", "accotement", "separation",
          "marquage", "intersection", "courbe")

# (column, value): problem shown to the user
LABELS = {
    ("separation", "aucune"): "Aucune séparation des sens",
    ("separation", "marquage"): "Sens séparés par le marquage seul",
    ("accotement", "absent"): "Accotement absent",
    ("accotement", "non_revetu"): "Accotement non revêtu",
    ("marquage", "absent"): "Marquage absent",
    ("marquage", "efface"): "Marquage effacé",
    ("intersection", "x"): "Intersection en X",
    ("intersection", "t"): "Intersection en T",
    ("intersection", "giratoire"): "Giratoire",
}


def load_config(path=CONFIG_PATH):
    with open(path, "rb") as file:
        return tomllib.load(file)


FIXED_OBSTACLES = ("fosse", "ouvrage")  # cannot be removed, only protected


def roadside_problem(segment):
    """"extremite", "obstacle" or None. A dangerous guardrail end comes first."""
    if segment["glissiere"] == "extremite_dangereuse":
        return "extremite"
    if segment["glissiere"] == "absente" and segment["obstacle_distance"] == "moins_5m":
        return "obstacle"
    return None


def pedestrian_problems(segment):
    """{code: label}, only where pedestrians are present."""
    found = {}
    if segment["pietons"] == "oui":
        if segment["trottoir"] == "absent":
            found["trottoir_absent"] = "Trottoir absent"
        elif segment["trottoir"] == "encombre":
            found["trottoir_encombre"] = "Trottoir encombré"
        if segment["passage_pieton"] == "non":
            found["passage_absent"] = "Pas de passage piéton"
    return found


def to_results_frame(records):
    """Stored segments back to a table, columns in the CSV order."""
    frame = pd.DataFrame(records)
    return frame[[*COLUMNS, *(c for c in frame.columns if c not in COLUMNS)]]


def score_segment(segment, config):
    points = config["penalties"]
    total, problems = 0, []

    # Guardrail or obstacle: only the first match counts
    roadside = roadside_problem(segment)
    if roadside == "extremite":
        total += points["glissiere_extremite_dangereuse"]
        problems.append("Extrémité de glissière dangereuse")
    elif roadside == "obstacle":
        total += points["obstacle_proche_sans_glissiere"]
        if segment["obstacle_type"] in FIXED_OBSTACLES:
            total += points["bonus_fosse_ou_ouvrage"]
        problems.append(f"Obstacle à moins de 5 m sans glissière ({segment['obstacle_type']})")

    for column in ("separation", "accotement", "marquage", "intersection"):
        value = segment[column]
        if value in points[column]:
            total += points[column][value]
            problems.append(LABELS[column, value])
    if segment["courbe"] == "oui":
        total += points["courbe"]
        problems.append("Virage")

    speed = segment["limite"]
    if not pd.isna(segment["v85"]):
        speed = max(speed, segment["v85"])
    rule = config["speed"]
    if speed <= rule["low_max"]:
        factor = rule["low_factor"]
    elif speed <= rule["mid_max"]:
        factor = rule["mid_factor"]
    else:
        factor = rule["high_factor"]
    score = round(max(0, 100 - total * factor), 1)

    stars = 1
    for rating, minimum in config["stars"].items():
        if score >= minimum:
            stars = max(stars, int(rating))
    cap = config["cap"]
    capped = (segment["separation"] == "aucune" and speed > cap["speed_above"]
              and stars > cap["max_stars"])
    if capped:
        stars = cap["max_stars"]

    # Pedestrian problems are listed but do not change the score
    known = sum(segment[column] != "inconnu" for column in SCORED)
    return {
        "vitesse": speed,
        "score": score,
        "etoiles": stars,
        "plafonne": capped,
        "completude": round(100 * known / len(SCORED)),
        "problemes": " ; ".join(problems),
        "problemes_pietons": " ; ".join(pedestrian_problems(segment).values()),
    }


def score_segments(segments, config=None):
    """Return a copy of the segment table with the score columns added."""
    config = config or load_config()
    scores = [score_segment(row, config) for row in segments.to_dict("records")]
    return segments.join(pd.DataFrame(scores, index=segments.index))