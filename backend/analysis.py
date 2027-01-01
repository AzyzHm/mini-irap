"""Turns core/ results into stored JSON and back, and checks who can read what."""
import json

import pandas as pd
from fastapi import HTTPException

from backend.db import get_db
from core.countermeasures import PLAN_COLUMNS


def to_records(frame):
    """JSON-safe rows: empty values become null."""
    return json.loads(frame.to_json(orient="records"))


def results_frame(row):
    return pd.DataFrame(row["segments"])


def plan_frame(row):
    return pd.DataFrame(row["works"], columns=PLAN_COLUMNS).astype({"cout": "float"})


def _one(table, row_id):
    rows = get_db().table(table).select("*").eq("id", str(row_id)).execute().data
    return rows[0] if rows else None


def _can_read(owner_id, user):
    return owner_id == user["id"] or user["role"] == "admin"


def readable_import(import_id, user):
    row = _one("imports", import_id)
    # 404 rather than 403: do not reveal that someone else's data exists
    if row is None or not _can_read(row["user_id"], user):
        raise HTTPException(404, "Import introuvable.")
    return row


def readable_report(report_id, user):
    """Returns the report and the import it was written from."""
    report = _one("reports", report_id)
    source = report and _one("imports", report["import_id"])
    if source is None or not _can_read(source["user_id"], user):
        raise HTTPException(404, "Rapport introuvable.")
    return report, source