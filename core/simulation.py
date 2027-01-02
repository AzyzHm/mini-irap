"""Before/after estimate: apply the effect of each measure, then rate again. No Streamlit here."""
import pandas as pd

from core.countermeasures import choose_measures
from core.scoring import score_segment


def apply_measures(segment, keys, measures):
    """A copy of the segment as it would be after the works."""
    after = dict(segment)
    for key in keys:
        for field, value in measures[key].get("effect", {}).items():
            if isinstance(value, str):
                after[field] = value
            elif not pd.isna(after[field]):
                after[field] = min(after[field], value)
    return after


def simulate(results, scoring, config):
    """Works are applied to the 1 and 2 star segments only, as in the works plan."""
    measures = config["measures"]
    stars = results["etoiles"].copy()
    alone = {}  # measure key: [segments concerned, segments reaching 3 stars with it alone]
    for index, segment in zip(results.index, results.to_dict("records")):
        if segment["etoiles"] >= 3:
            continue
        keys = choose_measures(segment)
        stars[index] = score_segment(apply_measures(segment, keys, measures), scoring)["etoiles"]
        for key in keys:
            count = alone.setdefault(key, [0, 0])
            count[0] += 1
            one = apply_measures(segment, [key], measures)
            count[1] += score_segment(one, scoring)["etoiles"] >= 3

    effective = [{"mesure": measures[k]["label"], "troncons_concernes": int(n),
                  "troncons_atteignant_3_etoiles_avec_cette_seule_mesure": int(gain)}
                 for k, (n, gain) in alone.items() if measures[k].get("effect")]
    without = [measures[k]["label"] for k in alone if not measures[k].get("effect")]
    effective.sort(key=lambda e: -e["troncons_atteignant_3_etoiles_avec_cette_seule_mesure"])
    return stars, effective, without