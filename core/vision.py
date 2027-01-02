"""Send road photos to Gemini and read back the attributes. No Streamlit here.

Example:  python -m core.vision data/routes/rn1/photos --out data/routes/rn1/reponses
Needs GEMINI_API_KEY in .env.
"""
import argparse
import csv
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from core.report import DEFAULT_MODEL
from core.schema import CATEGORIES, UNKNOWN

PROMPT_PATH = Path(__file__).parent.parent / "validation" / "test_prompt" / "prompt_gemini.txt"


class VisionError(RuntimeError):
    """Message shown to the user."""


def parse_answer(text):
    """Keep only allowed values. Anything else becomes "inconnu"."""
    try:
        answer = json.loads(text)
    except (TypeError, ValueError):
        raise VisionError("Réponse illisible de Gemini.") from None
    if not isinstance(answer, dict):
        raise VisionError("Réponse illisible de Gemini.")
    result = {}
    for column, allowed in CATEGORIES.items():
        value = str(answer.get(column, UNKNOWN)).strip().lower()
        result[column] = value if value in allowed else UNKNOWN
    if result["obstacle_distance"] == "aucun":
        result["obstacle_type"] = "aucun"
    return result


def make_client():
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise VisionError("Clé absente : ajoutez GEMINI_API_KEY dans le fichier .env.")
    return genai.Client(api_key=key)


def analyse_photo(path, client):
    """Returns (attributes, original answer) for one JPEG photo."""
    load_dotenv()
    photo = types.Part.from_bytes(data=Path(path).read_bytes(), mime_type="image/jpeg")
    try:
        response = client.models.generate_content(
            model=os.getenv("GEMINI_MODEL") or DEFAULT_MODEL,
            contents=[photo, PROMPT_PATH.read_text(encoding="utf-8")],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    except Exception as error:  # network, quota, wrong key...
        raise VisionError(f"Gemini n’a pas répondu : {error}") from None
    return parse_answer(response.text), response.text


def analyse_folder(folder, out, client=None):
    """Write <out>/reponses.csv and the original answers in <out>/brut/.

    Returns the photos that failed: [(name, message)]."""
    photos = sorted(Path(folder).glob("*.jpg"))
    if not photos:
        raise VisionError("Aucune photo .jpg dans ce dossier.")
    client = client or make_client()
    out = Path(out)
    (out / "brut").mkdir(parents=True, exist_ok=True)
    failed = []
    with open(out / "reponses.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["photo", *CATEGORIES])
        writer.writeheader()
        for photo in photos:
            try:
                attributes, original = analyse_photo(photo, client)
            except VisionError as error:
                failed.append((photo.name, str(error)))
                continue
            (out / "brut" / f"{photo.stem}.json").write_text(original, encoding="utf-8")
            writer.writerow({"photo": photo.name, **attributes})
    return failed


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="folder of .jpg photos")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        errors = analyse_folder(args.folder, args.out)
    except VisionError as error:
        raise SystemExit(str(error))
    for name, message in errors:
        print(f"{name} : {message}")
    print(f"Terminé, {len(errors)} photo(s) en échec. Résultat : {args.out / 'reponses.csv'}")
