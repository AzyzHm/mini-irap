"""Download a Mapillary sequence and cut it into 100 m segments.

Example:  python -m core.mapillary --photo 1234567890 --route RN1 --limit 20 --out data/routes/rn1
Needs MAPILLARY_TOKEN in .env. --photo is the "Image key" of a photo. Add --here to start the segments at this photo.
"""
import argparse
import csv
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from dotenv import load_dotenv

from core.segments import build_segments

API = "https://graph.mapillary.com"
FIELDS = "id,captured_at,computed_geometry,geometry,is_pano"


class MapillaryError(RuntimeError):
    """Message shown to the user."""


def _get(path, **params):
    load_dotenv()
    token = os.getenv("MAPILLARY_TOKEN")
    if not token:
        raise MapillaryError("Jeton absent : ajoutez MAPILLARY_TOKEN dans le fichier .env.")
    try:
        # the token goes in a header, so it never appears in an address or a log
        response = requests.get(f"{API}/{path}", params=params, timeout=30,
                                headers={"Authorization": f"OAuth {token}"})
    except requests.RequestException:
        raise MapillaryError("Mapillary ne répond pas. Vérifiez la connexion.") from None
    if not response.ok:
        raise MapillaryError(f"Mapillary a refusé la demande (code {response.status_code}).")
    return response.json()


def sequence_of(photo_id):
    return _get(photo_id, fields="sequence")["sequence"]


def list_photos(sequence_id):
    """Every usable photo of a sequence, with its position and time."""
    ids = [item["id"] for item in _get("image_ids", sequence_id=sequence_id)["data"]]
    print(f"{len(ids)} photos dans la séquence, lecture des positions…", flush=True)
    with ThreadPoolExecutor(8) as pool:
        details = list(pool.map(lambda i: _get(i, fields=FIELDS), ids))
    photos = []
    for info in details:
        # the corrected position is better, but it does not always exist
        place = info.get("computed_geometry") or info.get("geometry")
        if info.get("is_pano") or not place:
            continue
        lon, lat = place["coordinates"]  # longitude comes first
        photos.append({"id": info["id"], "lat": lat, "lon": lon, "time": info["captured_at"]})
    return photos


def download(photo_id, path):
    address = _get(photo_id, fields="thumb_2048_url")["thumb_2048_url"]
    response = requests.get(address, timeout=60)
    response.raise_for_status()
    path.write_bytes(response.content)


def prepare(sequence_id, route, out, limit=None, first_photo=None):
    """first_photo: id of the photo where the first segment starts.

    Write <out>/segments.csv and <out>/photos/<id>.jpg. Returns (segments, gaps)."""
    photos = list_photos(sequence_id)
    if first_photo:
        begin = next((p["time"] for p in photos if p["id"] == first_photo), None)
        if begin is None:
            raise MapillaryError("La photo de départ est inutilisable, choisissez la suivante.")
        photos = [p for p in photos if p["time"] >= begin]
    segments, gaps = build_segments(photos, route)
    segments = segments[:limit]
    if not segments:
        raise MapillaryError("Aucun tronçon : la séquence est trop courte ou trop espacée.")
    last = segments[-1]["pk_debut"]
    gaps = [gap for gap in gaps if gap[0] <= last]
    print(f"Téléchargement de {len(segments)} photos…", flush=True)
    (out / "photos").mkdir(parents=True, exist_ok=True)
    for segment in segments:
        download(segment["photo"], out / "photos" / f"{segment['photo']}.jpg")
    with open(out / "segments.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(segments[0]))
        writer.writeheader()
        writer.writerows(segments)
    return segments, gaps


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--photo", help="id of any photo of the sequence")
    source.add_argument("--sequence", help="id of the sequence")
    p.add_argument("--here", action="store_true", help="start at the photo given with --photo")
    p.add_argument("--route", required=True)
    p.add_argument("--limit", type=int, help="maximum number of segments")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    if args.here and not args.photo:
        p.error("--here needs --photo")
    try:
        found, holes = prepare(args.sequence or sequence_of(args.photo), args.route, args.out,
                               args.limit, args.photo if args.here else None)
    except MapillaryError as error:
        raise SystemExit(str(error))
    print(f"{len(found)} tronçons enregistrés dans {args.out}")
    for pk, length in holes:
        print(f"Trou de {length} m après le PK {pk}")