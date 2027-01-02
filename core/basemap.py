"""Map of the rated segments on an OpenStreetMap background. No Streamlit here."""
import io
import math
from functools import lru_cache

import requests
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from PIL import Image

from core.colors import COLORS

TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
# required by the OpenStreetMap tile usage policy
HEADERS = {"User-Agent": "mini-irap/1.0 (+https://github.com/AzyzHm/mini-irap)"}
ATTRIBUTION = "© contributeurs OpenStreetMap"
SIZE_INCHES = (7.0, 9.0)  # portrait, fills an A4 page
MAX_ZOOM = 18
TARGET_PIXELS = 1400


def project(lon, lat):
    """Web Mercator position in [0, 1], y going south."""
    return (lon + 180) / 360, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2


@lru_cache(maxsize=256)
def fetch_tile(z, x, y):
    response = requests.get(TILE_URL.format(z=z, x=x, y=y), headers=HEADERS, timeout=5)
    response.raise_for_status()
    return Image.open(io.BytesIO(response.content)).convert("RGB")


def _frame(points):
    """Bounds around the points with a margin, in the proportions of the figure."""
    xs, ys = zip(*points)
    width, height = max(max(xs) - min(xs), 1e-5) * 1.1, max(max(ys) - min(ys), 1e-5) * 1.1
    ratio = SIZE_INCHES[0] / SIZE_INCHES[1]
    width, height = max(width, height * ratio), max(height, width / ratio)
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    return cx - width / 2, cx + width / 2, cy - height / 2, cy + height / 2


def background(left, right, top, bottom):
    """(image, extent) of the tiles covering the bounds, or None when offline."""
    zoom = max(0, min(MAX_ZOOM, math.floor(math.log2(TARGET_PIXELS / (256 * (right - left))))))
    n = 2 ** zoom
    columns = range(math.floor(left * n), math.floor(right * n) + 1)
    rows = range(math.floor(top * n), math.floor(bottom * n) + 1)
    image = Image.new("RGB", (256 * len(columns), 256 * len(rows)), "white")
    try:
        for i, x in enumerate(columns):
            for j, y in enumerate(rows):
                image.paste(fetch_tile(zoom, x % n, y), (256 * i, 256 * j))
    except (requests.RequestException, OSError):
        return None
    extent = (columns[0] / n, (columns[-1] + 1) / n, (rows[-1] + 1) / n, rows[0] / n)
    return image, extent


def map_image(results, zones=()):
    """PNG of the segments coloured by stars. zones: numbered as in the dangerous zones table."""
    lines = [[project(r.lon1, r.lat1), project(r.lon2, r.lat2)] for r in results.itertuples()]
    left, right, top, bottom = _frame([point for line in lines for point in line])
    figure = Figure(figsize=SIZE_INCHES, dpi=180)
    axes = figure.add_axes((0, 0, 1, 1))
    tiles = background(left, right, top, bottom)
    if tiles:
        axes.imshow(tiles[0], extent=tiles[1], alpha=0.8, interpolation="bilinear")
    else:
        axes.set_facecolor("#f4f4f4")
    colors = [COLORS[s][0] for s in results["etoiles"]]
    axes.add_collection(LineCollection(lines, colors="white", linewidths=5, capstyle="round"))
    axes.add_collection(LineCollection(lines, colors=colors, linewidths=3, capstyle="round"))
    for number, zone in enumerate(zones, 1):
        x, y = project(zone["longitude"], zone["latitude"])
        axes.annotate(str(number), (x, y), xytext=(7, 7), textcoords="offset points",
                      fontsize=7, fontweight="bold", ha="center", va="center",
                      bbox={"boxstyle": "circle", "fc": "white", "ec": "black"},
                      arrowprops={"arrowstyle": "-", "lw": 0.6})
    for stars, (color, _) in COLORS.items():
        axes.plot([], [], color=color, linewidth=3, label=f"{stars} ★")
    axes.legend(loc="upper right", fontsize=8)
    note = ATTRIBUTION if tiles else "Fond de carte indisponible (pas de connexion)"
    axes.text(0.995, 0.005, note, transform=axes.transAxes, ha="right", va="bottom",
              fontsize=6, bbox={"fc": "white", "ec": "none", "alpha": 0.8})
    axes.set_xlim(left, right)
    axes.set_ylim(bottom, top)
    axes.set_aspect("equal", adjustable="datalim")
    axes.set_xticks([])
    axes.set_yticks([])
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png")
    return buffer.getvalue()