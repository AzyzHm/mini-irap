import hashlib
import secrets
from datetime import datetime, timezone

import jwt
from pwdlib import PasswordHash

from backend import config

_hasher = PasswordHash.recommended()  # Argon2
# compared against when the email is unknown, so both cases take the same time
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


def now():
    return datetime.now(timezone.utc)


def hash_password(password):
    return _hasher.hash(password)


def verify_password(password, password_hash=None):
    valid = _hasher.verify(password, password_hash or _DUMMY_HASH)
    return valid and password_hash is not None


def create_access_token(user_id):
    issued = now()
    payload = {"sub": user_id, "iat": issued, "exp": issued + config.ACCESS_TTL}
    return jwt.encode(payload, config.JWT_SECRET, algorithm="HS256")


def read_access_token(token):
    """Returns the user id. Raises jwt.InvalidTokenError."""
    payload = jwt.decode(token, config.JWT_SECRET, algorithms=["HS256"],
                         options={"require": ["sub", "exp"]})
    return payload["sub"]


def new_refresh_token():
    return secrets.token_urlsafe(48)


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()