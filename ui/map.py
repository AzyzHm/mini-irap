"""Folium map of the scored segments."""
import html

import folium

# stars: (colour, meaning)
COLORS = {
    1: ("#000000", "Risque élevé"),
    2: ("#d7191c", "Risque moyen à élevé"),
    3: ("#f28c28", "Risque moyen"),
    4: ("#f2d200", "Risque faible à moyen"),
    5: ("#1a9641", "Risque faible"),
}


def _safe(text):
    """Route names and values come from the file: never let them act as code."""
    text = html.escape(str(text))
    for char, entity in (("`", "&#96;"), ("$", "&#36;"), ("\\", "&#92;")):
        text = text.replace(char, entity)
    return text


def build_map(results):
    road_map = folium.Map(tiles="OpenStreetMap")
    points = []
    for row in results.itertuples():
        line = [(row.lat1, row.lon1), (row.lat2, row.lon2)]
        points += line
        label = f"{_safe(row.route)}, PK {row.pk_debut:.0f} m : {row.etoiles} étoile(s)"
        details = (f"<b>{label}</b><br>Score : {row.score}<br>"
                   f"{_safe(row.problemes) or 'Aucun problème noté'}")
        folium.PolyLine(line, color=COLORS[row.etoiles][0], weight=6, opacity=0.9,
                        tooltip=label, popup=folium.Popup(details, max_width=300)).add_to(road_map)
    road_map.fit_bounds([[min(p[0] for p in points), min(p[1] for p in points)],
                         [max(p[0] for p in points), max(p[1] for p in points)]])
    return road_map