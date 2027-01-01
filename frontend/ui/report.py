"""Report text and downloads, shared by the Rapport and Historique pages."""
import streamlit as st

import api_client as api

SECTIONS = (("resume", "Résumé"), ("analyse", "Analyse"), ("recommandations", "Recommandations"))
MIMES = {
    "pdf": ("PDF", "application/pdf"),
    "docx": ("Word", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
}


def show_report(report):
    text = report["content"]
    if not text:
        st.info("Sans commentaires, le rapport contient seulement les tableaux et la carte.")
        return
    for field, title in SECTIONS:
        st.subheader(title)
        # st.text: the model output is never read as Markdown or HTML
        st.text(text[field], width="stretch")


def download_buttons(report_id):
    files = st.session_state.setdefault("files", {})
    for column, (extension, (label, mime)) in zip(st.columns(2), MIMES.items()):
        key = f"{report_id}.{extension}"
        if key not in files:  # built by the backend once per session
            files[key] = api.request("GET", f"/reports/{report_id}/{extension}").content
        column.download_button(f"Télécharger en {label}", files[key],
                               file_name=f"rapport.{extension}", mime=mime, key=key)