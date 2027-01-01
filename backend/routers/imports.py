import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile

from backend.analysis import readable_import, to_records
from backend.db import get_db
from backend.deps import current_user
from core.countermeasures import build_plan, load_measures
from core.scoring import load_config, score_segments
from core.validation import MAX_BYTES, validate_csv

router = APIRouter(prefix="/imports", tags=["imports"])
BUCKET = "csv"
MAX_ERRORS = 200


@router.post("", status_code=201)
def create_import(file: UploadFile, user=Depends(current_user)):
    content = file.file.read(MAX_BYTES + 1)  # one extra byte reveals a file too big
    result = validate_csv(content)
    if result.errors:
        raise HTTPException(422, {
            "total": len(result.errors),
            "errors": [{"line": e.line, "column": e.column, "message": e.message}
                       for e in result.errors[:MAX_ERRORS]],
        })

    scoring, measures = load_config(), load_measures()
    results = score_segments(result.data, scoring)
    # the path never contains the name chosen by the user
    path = f"{user['id']}/{uuid.uuid4()}.csv"
    storage = get_db().storage.from_(BUCKET)
    storage.upload(path, content, {"content-type": "text/csv"})
    try:
        row = get_db().table("imports").insert({
            "user_id": user["id"],
            "filename": (file.filename or "fichier.csv")[:200],
            "storage_path": path,
            "segments": to_records(results),
            "works": to_records(build_plan(results, measures)),
            "config": {"scoring": scoring, "countermeasures": measures},
        }).execute().data[0]
    except Exception:
        storage.remove([path])  # no file without its row
        raise
    return {**row, "ignored_columns": result.ignored_columns}


@router.get("")
def list_imports(user=Depends(current_user)):
    return (get_db().table("imports").select("id, filename, created_at")
            .eq("user_id", user["id"]).order("created_at", desc=True).execute().data)


@router.get("/{import_id}")
def get_import(import_id: uuid.UUID, user=Depends(current_user)):
    return readable_import(import_id, user)


@router.get("/{import_id}/csv")
def download_csv(import_id: uuid.UUID, user=Depends(current_user)):
    row = readable_import(import_id, user)
    content = get_db().storage.from_(BUCKET).download(row["storage_path"])
    return Response(content, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="segments.csv"'})