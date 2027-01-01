import streamlit as st

import api_client as api
from state import require_import
from ui.report import download_buttons, show_report

st.title("Rapport")

require_import()
import_id = st.session_state["import"]["id"]

st.caption("Seuls les résultats résumés (dont les zones dangereuses) sont envoyés à Gemini.")
with st.container(horizontal=True):
    with_text = st.button("Rédiger le rapport avec Gemini", type="primary")
    without_text = st.button("Rapport sans commentaires")
if with_text or without_text:
    with st.spinner("Rédaction en cours…"):
        st.session_state["report"] = api.post(f"/imports/{import_id}/reports",
                                              json={"with_text": with_text})

report = st.session_state.get("report")
if report is None:
    st.stop()

if report["saved"]:
    st.success("Rapport enregistré dans l’historique.")
elif st.button("Enregistrer"):
    st.session_state["report"] = api.patch(f"/reports/{report['id']}", json={"saved": True})
    st.rerun()

show_report(report)
download_buttons(report["id"])