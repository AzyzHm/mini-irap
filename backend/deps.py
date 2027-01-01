import hmac

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend import config
from backend.security import read_access_token
from backend.users import find_user

bearer = HTTPBearer(auto_error=False)


def _unauthorized():
    return HTTPException(401, "Session invalide ou expirée.",
                         headers={"WWW-Authenticate": "Bearer"})


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if credentials is None:
        raise _unauthorized()
    try:
        user_id = read_access_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise _unauthorized() from None
    # read on every request: deactivation and deletion apply at once
    user = find_user("id", user_id)
    if user is None or not user["is_active"]:
        raise _unauthorized()
    return user


def admin_user(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Réservé aux administrateurs.")
    return user


def client_ip(request: Request):
    """X-Client-IP is believed only when it comes with the Streamlit server's key."""
    key = request.headers.get("x-internal-key", "")
    forwarded = request.headers.get("x-client-ip")
    if forwarded and hmac.compare_digest(key.encode(), config.INTERNAL_API_KEY.encode()):
        return forwarded[:45]
    return request.client.host if request.client else None