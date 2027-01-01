import threading

from supabase import create_client

from backend import config

_local = threading.local()


def get_db():
    """One client per thread: FastAPI runs sync endpoints in a thread pool."""
    if not hasattr(_local, "client"):
        _local.client = create_client(config.SUPABASE_URL, config.SUPABASE_SECRET_KEY)
    return _local.client