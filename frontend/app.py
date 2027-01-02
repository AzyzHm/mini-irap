import sys
from pathlib import Path

# core/ lives at the repository root, one level above this folder
sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st

import api_client as api
import cookie

st.set_page_config(page_title="Mini iRAP", page_icon="🛣️", layout="wide")

try:
    if "access_token" in st.session_state:
        api.ensure_fresh()
    elif not st.session_state.get("logged_out") and cookie.read():
        api.refresh(cookie.read())  # the page was reloaded
    user = api.get("/auth/me") if "access_token" in st.session_state else None
except api.ApiError as error:
    if error.status != 401:
        st.error(error.message)
        st.stop()
    user = None

if user is None:
    page = st.navigation([st.Page("views/connexion.py", title="Connexion")], position="hidden")
    with st.sidebar:
        cookie.sync()
else:
    home = st.Page("views/accueil.py", title="Accueil", default=True)
    history = st.Page("views/historique.py", title="Historique")
    validation = st.Page("views/validation.py", title="Validation")
    data_pages = [
        st.Page("views/resultats.py", title="Résultats"),
        st.Page("views/travaux.py", title="Travaux"),
        st.Page("views/rapport.py", title="Rapport"),
    ]
    
    pages = [home, *data_pages, history, validation]
    admin = None
    if user["role"] == "admin":
        admin = st.Page("views/admin.py", title="Administration")
        pages.append(admin)
    page = st.navigation(pages, position="hidden")
    st.session_state["user"] = user

    loaded = "import" in st.session_state
    with st.sidebar:
        st.page_link(home, label="Accueil")
        for data_page in data_pages:
            st.page_link(data_page, label=data_page.title, disabled=not loaded)
        if not loaded:
            st.caption("Importez un fichier CSV pour ouvrir les autres pages.")
        st.page_link(history, label="Historique")
        st.page_link(validation, label="Validation")
        if admin:
            st.page_link(admin, label="Administration")
        st.divider()
        st.caption(f"Connecté : {user['full_name']}")
        st.button("Se déconnecter", on_click=api.logout)
        cookie.sync()

try:
    page.run()
except api.ApiError as error:
    if error.status == 401:
        st.rerun()
    st.error(error.message)