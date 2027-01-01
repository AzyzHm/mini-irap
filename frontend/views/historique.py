import streamlit as st

import api_client as api
from state import date_label, open_import_by_id
from ui.report import download_buttons, show_report

st.title("Historique")

reports = api.get("/reports")
if not reports:
    st.info("Aucun rapport enregistré pour le moment.")
    st.stop()

choice = st.selectbox(
    "Rapports enregistrés", reports,
    format_func=lambda r: f"{r['imports']['filename']}, {date_label(r['created_at'])}, {r['model']}")

with st.container(horizontal=True):
    if st.button("Ouvrir les résultats de ce fichier"):
        open_import_by_id(choice["import_id"])
        st.switch_page("views/resultats.py")
    if st.button("Retirer de l’historique"):
        api.patch(f"/reports/{choice['id']}", json={"saved": False})
        st.session_state.pop("report", None)
        st.rerun()

show_report(api.get(f"/reports/{choice['id']}"))
download_buttons(choice["id"])