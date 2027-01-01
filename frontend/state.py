"""The import currently opened by the user, shared by the pages."""
import pandas as pd
import streamlit as st

import api_client as api
from core.schema import COLUMNS


def open_import(row):
    st.session_state["import"] = row
    st.session_state.pop("report", None)


def open_import_by_id(import_id):
    open_import(api.get(f"/imports/{import_id}"))


def results_frame():
    """Scored segments, columns back in the CSV order."""
    frame = pd.DataFrame(st.session_state["import"]["segments"])
    return frame[[*COLUMNS, *(c for c in frame.columns if c not in COLUMNS)]]


def require_import():
    if "import" not in st.session_state:
        st.info("Importez d’abord un fichier CSV.")
        st.page_link("views/accueil.py", label="Aller à l’accueil")
        st.stop()
    return results_frame()


def date_label(value):
    return f"{value[:10]} {value[11:16]} UTC"