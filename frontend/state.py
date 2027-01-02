"""The import currently opened by the user, shared by the pages."""
import streamlit as st

import api_client as api
from core.scoring import to_results_frame


def open_import(row):
    st.session_state["import"] = row
    st.session_state.pop("report", None)


def open_import_by_id(import_id):
    open_import(api.get(f"/imports/{import_id}"))


def require_import():
    if "import" not in st.session_state:
        st.info("Importez d’abord un fichier CSV.")
        st.page_link("views/accueil.py", label="Aller à l’accueil")
        st.stop()
    return to_results_frame(st.session_state["import"]["segments"])


def date_label(value):
    return f"{value[:10]} {value[11:16]} UTC"