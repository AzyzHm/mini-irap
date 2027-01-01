import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from backend.db import get_db
from backend.deps import admin_user
from backend.routers.imports import BUCKET
from backend.schemas import UserCreate, UserOut, UserUpdate
from backend.security import hash_password, now
from backend.users import create_user, find_user, update_user

# every route of this router requires an admin
router = APIRouter(prefix="/admin/users", tags=["admin"], dependencies=[Depends(admin_user)])


def _existing(user_id):
    user = find_user("id", str(user_id))
    if user is None:
        raise HTTPException(404, "Utilisateur introuvable.")
    return user


def _revoke_sessions(user_id):
    (get_db().table("refresh_tokens").update({"revoked_at": now().isoformat()})
     .eq("user_id", user_id).is_("revoked_at", "null").execute())


@router.get("", response_model=list[UserOut])
def list_users():
    return get_db().table("users").select("*").order("created_at").execute().data


@router.post("", response_model=UserOut, status_code=201)
def add_user(body: UserCreate):
    return create_user(body.email, body.full_name, body.password, body.role)


@router.patch("/{user_id}", response_model=UserOut)
def edit_user(user_id: UUID, body: UserUpdate, admin=Depends(admin_user)):
    user = _existing(user_id)
    changes = body.model_dump(exclude_none=True)
    # an admin cannot lock themself out, so there is always at least one admin
    if user["id"] == admin["id"] and (changes.get("role") == "user"
                                      or changes.get("is_active") is False):
        raise HTTPException(400, "Vous ne pouvez pas retirer vos propres accès.")
    if "email" in changes:
        changes["email"] = changes["email"].lower()
    if "full_name" in changes:
        changes["full_name"] = changes["full_name"].strip()
    password = changes.pop("password", None)
    if password:
        changes["password_hash"] = hash_password(password)
    if not changes:
        return user
    updated = update_user(user["id"], changes)
    if password or changes.get("is_active") is False:
        _revoke_sessions(user["id"])
    return updated


@router.delete("/{user_id}", status_code=204)
def delete_user(user_id: UUID, admin=Depends(admin_user)):
    user = _existing(user_id)
    if user["id"] == admin["id"]:
        raise HTTPException(400, "Vous ne pouvez pas supprimer votre propre compte.")
    rows = get_db().table("imports").select("storage_path").eq("user_id", user["id"]).execute().data
    # the database cascades to tokens, logins, imports and reports
    get_db().table("users").delete().eq("id", user["id"]).execute()
    paths = [row["storage_path"] for row in rows]
    if paths:
        try:
            get_db().storage.from_(BUCKET).remove(paths)
        except Exception:
            logging.exception("Files left in storage: %s", paths)


@router.get("/{user_id}/logins")
def user_logins(user_id: UUID):
    return (get_db().table("login_events").select("created_at, ip, user_agent, success")
            .eq("user_id", _existing(user_id)["id"])
            .order("created_at", desc=True).limit(100).execute().data)


@router.get("/{user_id}/imports")
def user_imports(user_id: UUID):
    return (get_db().table("imports").select("id, filename, created_at")
            .eq("user_id", _existing(user_id)["id"])
            .order("created_at", desc=True).execute().data)


@router.get("/{user_id}/reports")
def user_reports(user_id: UUID):
    """All reports, saved or not."""
    return (get_db().table("reports")
            .select("id, import_id, model, saved, created_at, imports!inner(user_id, filename)")
            .eq("imports.user_id", _existing(user_id)["id"])
            .order("created_at", desc=True).execute().data)