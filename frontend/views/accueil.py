import pandas as pd
import streamlit as st

import api_client as api
from core.schema import CATEGORIES, COLUMNS, UNKNOWN
from core.scoring import to_results_frame
from state import date_label, open_import, open_import_by_id
from ui.road import road_html

state = st.session_state
state.setdefault("uploader_id", 0)


def read_upload(key):
    """Runs before the page is redrawn, so the sidebar unlocks at once."""
    state.pop("import", None)
    state.pop("import_error", None)
    file = state[key]
    if file is None:
        return
    try:
        open_import(api.post("/imports", files={"file": (file.name, file.getvalue(), "text/csv")}))
    except api.ApiError as error:
        state["import_error"] = (error.message, error.detail)


def remove_file():
    state.pop("import", None)
    state.pop("report", None)
    state.pop("import_error", None)
    state["uploader_id"] += 1  # a new key empties the uploader


st.title("La sécurité de vos routes, tous les 100 mètres")
st.write("Importez les données de vos tronçons : Mini iRAP les note de 1 à 5 étoiles, "
         "propose des travaux et prépare le rapport.")

current = state.get("import")
results = None if current is None else to_results_frame(current["segments"])
st.html(road_html(None if results is None else results["etoiles"].tolist()))

if current is None:
    main, aside = st.columns([2, 1], gap="large")
    with main:
        key = f"csv_{state['uploader_id']}"
        st.file_uploader("Fichier CSV des tronçons (2 Mo maximum)", type="csv",
                         key=key, on_change=read_upload, args=(key,))
    with aside:
        st.markdown("**Vous préparez votre fichier ?**")
        st.write("Partez du modèle : une ligne par tronçon de 100 m.")
        st.download_button("Télécharger le modèle", ",".join(COLUMNS) + "\n",
                           file_name="modele.csv", mime="text/csv")
        with st.expander("Valeurs acceptées"):
            for column, values in CATEGORIES.items():
                st.markdown(f"`{column}` : {', '.join((*values, UNKNOWN))}")

    message, detail = state.get("import_error", (None, None))
    if isinstance(detail, dict):  # rejected CSV: one row per error
        st.error(f"Fichier refusé : {detail['total']} erreur(s). "
                 "Corrigez le fichier puis importez-le de nouveau.")
        st.dataframe(pd.DataFrame(detail["errors"]).rename(
            columns={"line": "Ligne", "column": "Colonne", "message": "Problème"}),
            hide_index=True)
    elif message:
        st.error(message)

    previous = api.get("/imports")
    if previous:
        st.subheader("Reprendre un import")
        choice = st.selectbox(
            "Fichiers déjà importés", previous,
            format_func=lambda row: f"{row['filename']}, {date_label(row['created_at'])}")
        st.button("Ouvrir", on_click=open_import_by_id, args=(choice["id"],))
else:
    st.success(f"{len(results)} tronçons chargés sur {results['route'].nunique()} routes.")
    if current.get("ignored_columns"):
        st.warning("Colonnes ignorées : " + ", ".join(current["ignored_columns"]))
    with st.container(horizontal=True):
        if st.button("Voir les résultats", type="primary"):
            st.switch_page("views/resultats.py")
        st.button("Changer de fichier", on_click=remove_file)
    with st.expander("Aperçu des données"):
        st.dataframe(results[list(COLUMNS)], hide_index=True)

st.caption("Prototype étudiant, ce n’est pas une classification iRAP officielle. "
           "Les résultats sont à valider par un auditeur.")