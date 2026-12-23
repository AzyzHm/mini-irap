"""Read and check a segment CSV. No Streamlit here."""
import csv
import io
import math
from dataclasses import dataclass

import pandas as pd

from core.schema import CATEGORIES, COLUMNS, NUMBERS, OPTIONAL, UNKNOWN

MAX_BYTES = 2 * 1024 * 1024


@dataclass
class Error:
    line: int | None  # line in the file, None for a file-level problem
    column: str
    message: str


@dataclass
class Result:
    data: pd.DataFrame | None  # None as soon as there is one error
    errors: list[Error]
    ignored_columns: list[str]


def _fail(message, column=""):
    return Result(None, [Error(None, column, message)], [])


def _number(column, value):
    low, high = NUMBERS[column]
    try:
        number = float(value)
    except ValueError:
        return None, "nombre attendu (point décimal)"
    if not math.isfinite(number) or number < low or (high is not None and number > high):
        limits = f"entre {low} et {high}" if high is not None else f"au moins {low}"
        return None, f"valeur hors limites ({limits})"
    if column == "segment_id":
        if not number.is_integer():
            return None, "nombre entier attendu"
        number = int(number)
    return number, None


def validate_csv(content: bytes) -> Result:
    if len(content) > MAX_BYTES:
        return _fail("Fichier trop volumineux (2 Mo maximum).")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return _fail("Encodage illisible. Enregistrez le fichier en CSV UTF-8.")
    if not text.strip():
        return _fail("Le fichier est vide.")

    header_line = text.splitlines()[0]
    separator = ";" if header_line.count(";") > header_line.count(",") else ","
    try:
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=separator, strict=True))
    except csv.Error as exc:
        return _fail(f"CSV mal formé : {exc}")

    header = [name.strip() for name in rows[0]]
    if len(set(header)) != len(header):
        return _fail("Une colonne apparaît deux fois dans l’en-tête.")
    missing = [c for c in COLUMNS if c not in header]
    if missing:
        return _fail("Colonnes manquantes : " + ", ".join(missing))

    errors, records, seen_ids = [], [], set()
    for line, values in enumerate(rows[1:], start=2):
        if not any(v.strip() for v in values):
            continue
        if len(values) != len(header):
            errors.append(Error(line, "", f"{len(values)} valeurs au lieu de {len(header)}"))
            continue
        raw = {name: value.strip() for name, value in zip(header, values)}
        record = {}
        for column in COLUMNS:
            value = raw[column]
            if not value:
                if column in OPTIONAL:
                    record[column] = None
                else:
                    errors.append(Error(line, column, "valeur vide"))
            elif column in NUMBERS:
                record[column], problem = _number(column, value)
                if problem:
                    errors.append(Error(line, column, f"« {value} » : {problem}"))
            elif column in CATEGORIES:
                record[column] = value.lower()
                allowed = (*CATEGORIES[column], UNKNOWN)
                if record[column] not in allowed:
                    errors.append(Error(line, column,
                                        f"« {value} » non autorisé. Valeurs : {', '.join(allowed)}"))
            else:
                record[column] = value
        if record.get("obstacle_distance") == "aucun" and record.get("obstacle_type") != "aucun":
            errors.append(Error(line, "obstacle_type",
                                "doit être « aucun » quand obstacle_distance vaut « aucun »"))
        segment_id = record.get("segment_id")
        if segment_id is not None:
            if segment_id in seen_ids:
                errors.append(Error(line, "segment_id", f"identifiant {segment_id} en double"))
            seen_ids.add(segment_id)
        records.append(record)

    ignored = [c for c in header if c not in COLUMNS]
    if not records and not errors:
        return _fail("Le fichier ne contient aucun segment.")
    data = None if errors else pd.DataFrame(records, columns=COLUMNS)
    return Result(data, errors, ignored)
