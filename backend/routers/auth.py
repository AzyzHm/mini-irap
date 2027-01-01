from fastapi import APIRouter, Depends, HTTPException, Request

from backend import config
from backend.db import get_db
from backend.deps import client_ip, current_user
from backend.schemas import LoginIn, RefreshIn, RegisterIn, TokensOut, UserOut
from backend.security import (create_access_token, hash_token, new_refresh_token,
                              now, verify_password)
from backend.users import create_user, find_user

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_tokens(user_id):
    refresh = new_refresh_token()
    get_db().table("refresh_tokens").insert({
        "user_id": user_id, "token_hash": hash_token(refresh),
        "expires_at": (now() + config.REFRESH_TTL).isoformat(),
    }).execute()
    return TokensOut(access_token=create_access_token(user_id), refresh_token=refresh)


def _revoke(refresh_token):
    """Revokes the token if still valid and returns its row, in a single query."""
    rows = (get_db().table("refresh_tokens")
            .update({"revoked_at": now().isoformat()})
            .eq("token_hash", hash_token(refresh_token))
            .is_("revoked_at", "null")
            .gt("expires_at", now().isoformat())
            .execute().data)
    return rows[0] if rows else None


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn):
    return create_user(body.email, body.full_name, body.password)


@router.post("/login", response_model=TokensOut)
def login(body: LoginIn, request: Request):
    user = find_user("email", body.email.lower())
    valid = verify_password(body.password, user and user["password_hash"])
    success = valid and user["is_active"]
    if user:
        get_db().table("login_events").insert({
            "user_id": user["id"], "ip": client_ip(request), "success": success,
            "user_agent": request.headers.get("x-client-agent", "")[:300],
        }).execute()
    if not success:
        raise HTTPException(401, "E-mail ou mot de passe incorrect.")
    return _issue_tokens(user["id"])


@router.post("/refresh", response_model=TokensOut)
def refresh(body: RefreshIn):
    row = _revoke(body.refresh_token)
    user = row and find_user("id", row["user_id"])
    if not user or not user["is_active"]:
        raise HTTPException(401, "Session expirée, reconnectez-vous.")
    return _issue_tokens(user["id"])


@router.post("/logout", status_code=204)
def logout(body: RefreshIn):
    _revoke(body.refresh_token)


@router.get("/me", response_model=UserOut)
def me(user=Depends(current_user)):
    return user