"""Generate a synthetic test CSV: real road coordinates (OpenStreetMap), random attributes.

Install:  pip install requests folium
Example:  python generate_csv.py --city "Sousse, Tunisia" --radius 2000
"""
import argparse
import csv
import math
import random

import requests

CITY = "Ben Arous, Tunisia"
RADIUS = 2000  # metres around the city centre
ROAD_TYPES = "motorway|trunk|primary|secondary|tertiary"
HEADERS = {"User-Agent": "mini-irap-student-project"}
NOMINATIM = "https://nominatim.openstreetmap.org/search"
OVERPASS = "https://overpass-api.de/api/interpreter"
COLUMNS = ("segment_id route pk_debut lat1 lon1 lat2 lon2 obstacle_distance obstacle_type "
           "glissiere accotement separation marquage intersection courbe milieu trottoir "
           "passage_pieton pietons limite v85").split()


def fetch_ways(city, radius):
    """Return the named roads around the city centre, from OpenStreetMap."""
    r = requests.get(NOMINATIM, params={"q": city, "format": "json", "limit": 1},
                     headers=HEADERS, timeout=30)
    r.raise_for_status()
    if not r.json():
        raise SystemExit(f"City not found: {city}")
    lat, lon = r.json()[0]["lat"], r.json()[0]["lon"]
    query = (f'[out:json][timeout:60];way(around:{radius},{lat},{lon})'
             f'["highway"~"^({ROAD_TYPES})$"];out geom;')
    r = requests.post(OVERPASS, data={"data": query}, headers=HEADERS, timeout=90)
    r.raise_for_status()
    return r.json()["elements"]


def build_roads(ways):
    """Group ways by road name and join the pieces that touch end to end."""
    groups = {}
    for way in sorted(ways, key=lambda w: w["id"]):
        tags = way.get("tags", {})
        name = tags.get("ref") or tags.get("name:fr") or tags.get("name")
        if name:
            groups.setdefault(name, []).append([(p["lat"], p["lon"]) for p in way["geometry"]])
    roads = []
    for name, pieces in sorted(groups.items()):
        chains = []
        while pieces:
            chain = pieces.pop(0)
            joined = True
            while joined:
                joined = False
                for i, p in enumerate(pieces):
                    if chain[-1] == p[0]:
                        chain = chain + p[1:]
                    elif chain[0] == p[-1]:
                        chain = p + chain[1:]
                    elif chain[-1] == p[-1]:
                        chain = chain + p[::-1][1:]
                    elif chain[0] == p[0]:
                        chain = p[::-1] + chain[1:]
                    else:
                        continue
                    pieces.pop(i)
                    joined = True
                    break
            chains.append(chain)
        for n, chain in enumerate(chains, 1):
            roads.append((name if len(chains) == 1 else f"{name} ({n})", chain))
    return roads


def metres(a, b):
    """Haversine distance between two (lat, lon) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(h))


def bearing(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    y = math.sin(lon2 - lon1) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return math.degrees(math.atan2(y, x))


def point_at(points, cumulative, d):
    """Interpolate the position d metres along the route."""
    for i in range(1, len(points)):
        if cumulative[i] >= d:
            span = cumulative[i] - cumulative[i - 1]
            f = (d - cumulative[i - 1]) / span if span else 0
            a, b = points[i - 1], points[i]
            return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
    return points[-1]


def pick(weights):
    return random.choices(list(weights), weights=list(weights.values()))[0]


def attributes(urban, curve, unknown_rate):
    distance = pick({"moins_5m": 5, "5m_ou_plus": 3, "aucun": 2})
    limit = 50 if urban else 90
    row = {
        "obstacle_distance": distance,
        "obstacle_type": "aucun" if distance == "aucun" else pick(
            {"poteau": 4, "arbre": 3, "fosse": 1, "ouvrage": 1, "autre": 1}),
        "glissiere": pick({"absente": 8, "correcte": 1, "extremite_dangereuse": 1}),
        "accotement": pick({"revetu": 3, "non_revetu": 5, "absent": 2}),
        "separation": pick({"marquage": 7, "aucune": 2, "tpc_ou_barriere": 1}),
        "marquage": pick({"visible": 6, "efface": 3, "absent": 1}),
        "intersection": pick({"aucune": 90, "t": 6, "x": 3, "giratoire": 1}),
        "courbe": "oui" if curve else "non",
        "milieu": "urbain" if urban else "rural",
        "trottoir": pick({"present": 3, "encombre": 4, "absent": 3} if urban
                         else {"absent": 95, "present": 5}),
        "passage_pieton": pick({"oui": 2, "non": 8} if urban else {"non": 98, "oui": 2}),
        "pietons": pick({"oui": 6, "non": 4} if urban else {"oui": 5, "non": 95}),
    }
    for key in row:
        if key not in ("milieu", "courbe", "obstacle_type") and random.random() < unknown_rate:
            row[key] = "inconnu"
    if row["obstacle_distance"] == "inconnu":
        row["obstacle_type"] = "inconnu"
    row["limite"] = limit
    row["v85"] = "" if random.random() < 0.2 else limit + random.randint(-10, 10)
    return row


def build_rows(roads, unknown_rate=0.03):
    rows = []
    for name, points in roads:
        cumulative = [0.0]
        for a, b in zip(points, points[1:]):
            cumulative.append(cumulative[-1] + metres(a, b))
        for i in range(int(cumulative[-1] // 100)):  # shorter leftovers are dropped
            start, mid, end = (point_at(points, cumulative, i * 100 + d) for d in (0, 50, 100))
            turn = abs((bearing(mid, end) - bearing(start, mid) + 180) % 360 - 180)
            rows.append({"segment_id": len(rows) + 1, "route": name, "pk_debut": i * 100,
                         "lat1": f"{start[0]:.6f}", "lon1": f"{start[1]:.6f}",
                         "lat2": f"{end[0]:.6f}", "lon2": f"{end[1]:.6f}",
                         **attributes(True, turn > 10, unknown_rate)})
    return rows


def save_map(rows, path):
    import folium
    m = folium.Map(location=(float(rows[0]["lat1"]), float(rows[0]["lon1"])), zoom_start=14)
    for r in rows:
        folium.PolyLine([(float(r["lat1"]), float(r["lon1"])), (float(r["lat2"]), float(r["lon2"]))],
                        weight=5, tooltip=f"{r['route']}, {r['pk_debut']} m").add_to(m)
    m.save(path)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--city", default=CITY)
    p.add_argument("--radius", type=int, default=RADIUS)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="synthetic_data.csv")
    args = p.parse_args()

    random.seed(args.seed)
    rows = build_rows(build_roads(fetch_ways(args.city, args.radius)))
    if not rows:
        raise SystemExit("No named road of 100 m or more found. Try a larger --radius.")
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    save_map(rows, "route_check.html")
    roads = len({r["route"] for r in rows})
    print(f"{len(rows)} segments on {roads} roads written to {args.out}. Check route_check.html.")