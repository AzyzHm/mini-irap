"""Turn a list of located photos into 100 m segments. No network and no Streamlit here."""
import math

LENGTH = 100            # metres
SHORTEST, LONGEST = 80, 120
CURVE_DEGREES = 10
MIN_MOVE = 3            # smaller moves are GPS noise (car stopped)


def metres(a, b):
    """Haversine distance between two photos."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 2 * 6371000 * math.asin(math.sqrt(h))


def bearing(a, b):
    """Direction from a to b, in degrees."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    y = math.sin(lon2 - lon1) * math.cos(lat2)
    x = math.cos(lat1) * math.sin(lat2) - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1)
    return math.degrees(math.atan2(y, x))


def _curve(start, middle, end):
    turn = abs((bearing(middle, end) - bearing(start, middle) + 180) % 360 - 180)
    return "oui" if turn > CURVE_DEGREES else "non"


def _moving(photos):
    """Without the photos taken while the car was stopped."""
    kept = photos[:1]
    for photo in photos[1:]:
        if metres(kept[-1], photo) >= MIN_MOVE:
            kept.append(photo)
    return kept


def build_segments(photos, route):
    """photos: [{"id", "lat", "lon", "time"}], one single drive.

    Returns (segments, gaps). Each segment starts at a photo and ends at the photo closest
    to 100 m further. gaps: [(pk, metres)] where the photos are too far apart.
    """
    photos = _moving(sorted(photos, key=lambda p: p["time"]))
    segments, gaps, pk, i = [], [], 0, 0
    while i < len(photos) - 1:
        j, length = i + 1, metres(photos[i], photos[i + 1])
        while j + 1 < len(photos):
            longer = length + metres(photos[j], photos[j + 1])
            if abs(longer - LENGTH) > abs(length - LENGTH):
                break
            j, length = j + 1, longer
        start, end, middle = photos[i], photos[j], (i + j) // 2
        if SHORTEST <= length <= LONGEST:
            segments.append({
                "segment_id": len(segments) + 1, "route": route, "pk_debut": round(pk),
                "lat1": start["lat"], "lon1": start["lon"], "lat2": end["lat"], "lon2": end["lon"],
                # without a photo in between, the curve cannot be measured
                "courbe": _curve(start, photos[middle], end) if middle > i else "inconnu",
                "photo": start["id"],
            })
        elif length > LONGEST:
            gaps.append((round(pk), round(length)))
        pk, i = pk + length, j
    return segments, gaps