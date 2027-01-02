"""Every number of the report is computed here. No Streamlit, no AI."""
import re

import pandas as pd

from core.countermeasures import load_measures, summarize
from core.scoring import load_config
from core.simulation import simulate

TOP_ZONES = 10
TOP_ROUTES = 5
HIGH_SPEED = 70


def _pct(part, whole):
    return round(100 * int(part) / int(whole), 1) if whole else 0.0


def _split(column):
    """One set of problems per segment, without the obstacle type in brackets."""
    return [[re.sub(r" \([^)]*\)$", "", p) for p in text.split(" ; ")] for text in column if text]


def _count_problems(column, segments=None):
    flat = pd.Series([p for found in _split(column) for p in found], dtype=object)
    return [{"probleme": name, "troncons": int(count),
             **({} if segments is None else {"pourcent": _pct(count, segments)})}
            for name, count in flat.value_counts().items()]


def _combinations(column, segments, top=3):
    combos = pd.Series([" + ".join(sorted(f)) for f in _split(column) if len(f) > 1], dtype=object)
    return [{"problemes": name, "troncons": int(count), "pourcent": _pct(count, segments)}
            for name, count in combos.value_counts().head(top).items()]


def _group(results):
    bad = int((results["etoiles"] < 3).sum())
    return {"troncons": len(results), "troncons_1_2_etoiles": bad,
            "pourcent_1_2_etoiles": _pct(bad, len(results))}


def _priority_routes(results, plan):
    rows = []
    for name, route in results.groupby("route"):
        bad = route[route["etoiles"] < 3]
        if bad.empty:
            continue
        problems = _count_problems(bad["problemes"])
        rows.append({
            "route": str(name), "troncons": len(route), "troncons_1_2_etoiles": len(bad),
            "pourcent_1_2_etoiles": _pct(len(bad), len(route)),
            "probleme_principal": problems[0]["probleme"] if problems else "",
            "cout_chiffre_tnd": round(float(plan.loc[plan["route"] == name, "cout"].sum())),
        })
    rows.sort(key=lambda r: (-r["troncons_1_2_etoiles"], -r["pourcent_1_2_etoiles"], r["route"]))
    return rows[:TOP_ROUTES]


def _distribution(stars):
    counts = stars.value_counts()
    return [{"etoiles": s, "troncons": int(counts.get(s, 0)),
             "pourcent": _pct(counts.get(s, 0), len(stars))} for s in range(1, 6)]


def build_facts(results, plan, scoring=None, measures=None):
    """results: all segments. plan: the works to report."""
    scoring = scoring or load_config()
    measures = measures or load_measures()
    total = len(results)
    bad = results[results["etoiles"] < 3]
    worst = bad.sort_values(["etoiles", "score"]).head(TOP_ZONES)
    speed = results[["limite", "v85"]].astype(float).max(axis=1)
    cost_total = float(plan["cout"].sum())
    routes = _priority_routes(results, plan)
    after, effects, without = simulate(results, scoring, measures)

    works = [{
        "mesure": row.mesure, "troncons": int(row.troncons),
        "quantite": round(float(row.quantite), 1), "unite": row.unite,
        "cout_tnd": None if pd.isna(row.cout) else round(float(row.cout)),
        "part_du_cout_pourcent": None if pd.isna(row.cout) or not cost_total
        else _pct(row.cout, cost_total),
        "cout_par_troncon_tnd": None if pd.isna(row.cout) else round(float(row.cout) / row.troncons),
    } for row in summarize(plan).itertuples()]

    return {
        "troncons": total,
        "longueur_troncon_m": 100,
        "longueur_km": round(total / 10, 1),
        "nombre_routes": int(results["route"].nunique()),
        "repartition": _distribution(results["etoiles"]),
        "pourcent_3_etoiles_ou_plus": _pct((results["etoiles"] >= 3).sum(), total),
        "cible_pourcent": 75,
        "cible_annee": 2030,
        "completude_moyenne_pourcent": round(float(results["completude"].mean()), 1),
        "troncons_1_2_etoiles": len(bad),
        "longueur_1_2_etoiles_km": round(len(bad) / 10, 1),
        "zones_dangereuses": [{
            "route": str(row.route), "pk_m": int(row.pk_debut), "etoiles": int(row.etoiles),
            "score": float(row.score), "latitude": round(float(row.lat1), 6),
            "longitude": round(float(row.lon1), 6), "problemes": row.problemes,
        } for row in worst.itertuples()],
        "problemes": _count_problems(results["problemes"]),
        "problemes_troncons_1_2_etoiles": _count_problems(bad["problemes"], len(bad)),
        "combinaisons_frequentes_1_2_etoiles": _combinations(bad["problemes"], len(bad)),
        "problemes_pietons": _count_problems(results["problemes_pietons"]),
        "routes_prioritaires": routes,
        "part_des_troncons_1_2_etoiles_sur_ces_routes_pourcent":
            _pct(sum(r["troncons_1_2_etoiles"] for r in routes), len(bad)),
        "vitesse": {
            "seuil_kmh": HIGH_SPEED,
            "au_dessus_du_seuil": _group(results[speed > HIGH_SPEED]),
            "au_seuil_ou_moins": _group(results[speed <= HIGH_SPEED]),
            "troncons_plafonnes_a_2_etoiles": int(results["plafonne"].sum()),
        },
        "milieu": {name: _group(results[results["milieu"] == name]) for name in ("urbain", "rural")},
        "travaux": works,
        "cout_total_tnd": round(cost_total),
        "lignes_sans_prix": int(plan["cout"].isna().sum()),
        "simulation_apres_travaux": {
            "nature": "estimation simplifiée, effets des mesures supposés",
            "repartition": _distribution(after),
            "pourcent_3_etoiles_ou_plus": _pct((after >= 3).sum(), total),
            "cible_atteinte": bool((after >= 3).sum() * 100 > 75 * total),
            "troncons_restant_a_1_2_etoiles": int((after < 3).sum()),
            "effet_par_mesure": effects,
            "mesures_sans_effet_sur_la_note": without,
        },
    }