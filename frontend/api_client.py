"""Every call to the FastAPI backend goes through here, with the session tokens."""
import os
import time

import jwt
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")
REFRESH_MARGIN = 60  # seconds: renew the access token before it expires


class ApiError(Exception):
    def __init__(self, status, detail):
        super().__init__(str(detail))
        self.status, self.detail = status, detail

    @property
    def message(self):
        if isinstance(self.detail, str):
            return self.detail
        if isinstance(self.detail, list):  # FastAPI field errors
            fields = ", ".join(str(error["loc"][-1]) for error in self.detail)
            return f"Champs invalides : {fields}"
        return "La requête a été refusée."


def _send(method, path, headers=None, **kwargs):
    try:
        response = requests.request(method, API_URL + path, headers=headers,
                                    timeout=(5, 180), **kwargs)
    except requests.RequestException:
        raise ApiError(0, "Le serveur est injoignable, réessayez dans un instant.") from None
    if not response.ok:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError):
            detail = f"Erreur du serveur ({response.status_code})."
        raise ApiError(response.status_code, detail)
    return response


def _visitor_headers():
    """Lets the backend log the visitor's address instead of Streamlit's."""
    headers = {"X-Client-Agent": st.context.headers.get("User-Agent", "")}
    if st.context.ip_address:
        headers |= {"X-Client-IP": st.context.ip_address, "X-Internal-Key": INTERNAL_API_KEY}
    return headers


def _store(tokens):
    st.session_state["access_token"] = tokens["access_token"]
    st.session_state["refresh_token"] = tokens["refresh_token"]


def end_session():
    """Forgets everything: the next user of this tab must see nothing."""
    st.session_state.clear()
    st.session_state["logged_out"] = True  # tells cookie.py to erase the cookie


def refresh(token):
    try:
        _store(_send("POST", "/auth/refresh", json={"refresh_token": token}).json())
    except ApiError as error:
        if error.status == 401:
            end_session()
        raise


def ensure_fresh():
    claims = jwt.decode(st.session_state["access_token"], options={"verify_signature": False})
    if claims["exp"] - time.time() < REFRESH_MARGIN:
        refresh(st.session_state["refresh_token"])


def request(method, path, **kwargs):
    """Authenticated call. Returns the response."""
    for attempt in (1, 2):
        token = st.session_state.get("access_token")
        if not token:
            raise ApiError(401, "Session expirée, reconnectez-vous.")
        try:
            return _send(method, path, headers={"Authorization": f"Bearer {token}"}, **kwargs)
        except ApiError as error:
            if error.status != 401 or attempt == 2:
                if error.status == 401:
                    end_session()
                raise
        refresh(st.session_state["refresh_token"])


def get(path):
    return request("GET", path).json()


def post(path, **kwargs):
    return request("POST", path, **kwargs).json()


def patch(path, **kwargs):
    return request("PATCH", path, **kwargs).json()

def delete(path):
    request("DELETE", path)


def login(email, password):
    _store(_send("POST", "/auth/login", headers=_visitor_headers(),
                 json={"email": email, "password": password}).json())
    st.session_state.pop("logged_out", None)


def register(email, full_name, password):
    _send("POST", "/auth/register",
          json={"email": email, "full_name": full_name, "password": password})


def logout():
    token = st.session_state.get("refresh_token")
    if token:
        try:
            _send("POST", "/auth/logout", json={"refresh_token": token})
        except ApiError:
            pass  # the local session is closed anyway
    end_session()