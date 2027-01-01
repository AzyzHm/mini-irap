"""User queries shared by the auth routes, the admin routes and the scripts."""
from fastapi import HTTPException
from postgrest.exceptions import APIError

from backend.db import get_db
from backend.security import hash_password


def find_user(column, value):
    rows = get_db().table("users").select("*").eq(column, value).execute().data
    return rows[0] if rows else None


def create_user(email, full_name, password, role="user"):
    row = {"email": email.lower(), "full_name": full_name.strip(),
           "password_hash": hash_password(password), "role": role}
    return _write(get_db().table("users").insert(row))


def update_user(user_id, changes):
    return _write(get_db().table("users").update(changes).eq("id", user_id))


def _write(query):
    try:
        return query.execute().data[0]
    except APIError as error:
        if error.code == "23505":  # unique violation
            raise HTTPException(409, "Cette adresse e-mail est déjà utilisée.") from None
        raise