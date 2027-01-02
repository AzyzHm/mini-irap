import logging
import os
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from backend.analysis import readable_import, readable_report
from backend.db import get_db
from backend.deps import current_user
from core.countermeasures import to_plan_frame
from core.export import build_pages, to_docx, to_pdf
from core.insights import build_facts
from core.report import DEFAULT_MODEL, write_text
from core.scoring import to_results_frame

router = APIRouter(tags=["reports"])

FORMATS = {
    "pdf": (to_pdf, "application/pdf"),
    "docx": (to_docx, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
}


class ReportIn(BaseModel):
    with_text: bool = True  # False: tables and map only, Gemini is not called


class SaveIn(BaseModel):
    saved: bool


def _gemini_text(facts):
    try:
        return write_text(facts)
    except RuntimeError as error:
        logging.exception("Report refused")
        raise HTTPException(502, str(error)) from None
    except Exception:  # network, quota, invalid key or model
        logging.exception("Gemini call failed")
        raise HTTPException(502, "Échec de l’appel à Gemini, réessayez plus tard.") from None


@router.post("/imports/{import_id}/reports", status_code=201)
def create_report(import_id: UUID, body: ReportIn, user=Depends(current_user)):
    source = readable_import(import_id, user)
    if source["user_id"] != user["id"]:
        raise HTTPException(403, "Seul le propriétaire peut créer un rapport.")
    plan = to_plan_frame(source["works"])
    facts = build_facts(to_results_frame(source["segments"]), plan[plan["etoiles"] < 3],
                        scoring=source["config"]["scoring"])
    text = _gemini_text(facts) if body.with_text else {}
    model = os.getenv("GEMINI_MODEL", DEFAULT_MODEL) if body.with_text else "sans IA"
    return get_db().table("reports").insert({
        "import_id": source["id"], "model": model, "content": text, "facts": facts,
    }).execute().data[0]


@router.get("/reports")
def list_reports(user=Depends(current_user)):
    """The user's history: saved reports only."""
    return (get_db().table("reports")
            .select("id, import_id, model, saved, created_at, imports!inner(user_id, filename)")
            .eq("imports.user_id", user["id"]).eq("saved", True)
            .order("created_at", desc=True).execute().data)


@router.get("/reports/{report_id}")
def get_report(report_id: UUID, user=Depends(current_user)):
    return readable_report(report_id, user)[0]


@router.patch("/reports/{report_id}")
def save_report(report_id: UUID, body: SaveIn, user=Depends(current_user)):
    report, source = readable_report(report_id, user)
    if source["user_id"] != user["id"]:
        raise HTTPException(403, "Seul le propriétaire peut modifier ce rapport.")
    return (get_db().table("reports").update({"saved": body.saved})
            .eq("id", report["id"]).execute().data[0])


@router.get("/reports/{report_id}/{extension}")
def download_report(report_id: UUID, extension: str, user=Depends(current_user)):
    if extension not in FORMATS:
        raise HTTPException(404, "Format inconnu : pdf ou docx.")
    report, source = readable_report(report_id, user)
    build, media_type = FORMATS[extension]
    pages = build_pages(report["facts"], report["content"], to_results_frame(source["segments"]))
    return Response(build(pages), media_type=media_type, headers={
        "Content-Disposition": f'attachment; filename="rapport.{extension}"'})