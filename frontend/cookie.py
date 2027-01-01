"""Keeps the refresh token in a browser cookie, so a page reload stays logged in."""
import json

import streamlit as st

NAME = "mi_refresh"
MAX_AGE = 30 * 24 * 3600  # same as the refresh token


def read():
    # the cookies sent when the page was opened
    return st.context.cookies.get(NAME)


def sync():
    """Writes the current token to the browser, or erases it after a logout."""
    token = st.session_state.get("refresh_token", "")
    if not token and not st.session_state.get("logged_out"):
        return
    cookie = f"{NAME}={token}; Path=/; SameSite=Strict; Max-Age={MAX_AGE if token else 0}"
    st.html("<script>document.cookie = " + json.dumps(cookie) +
            " + (location.protocol === 'https:' ? '; Secure' : '');</script>",
            unsafe_allow_javascript=True)