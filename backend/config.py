import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _required(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing {name} in .env")
    return value


SUPABASE_URL = _required("SUPABASE_URL")
SUPABASE_SECRET_KEY = _required("SUPABASE_SECRET_KEY")
JWT_SECRET = _required("JWT_SECRET")
INTERNAL_API_KEY = _required("INTERNAL_API_KEY")
if len(JWT_SECRET) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 characters")

ACCESS_TTL = timedelta(minutes=10)
REFRESH_TTL = timedelta(days=30)