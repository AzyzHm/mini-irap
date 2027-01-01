import pandas as pd
import streamlit as st

from core.schema import CATEGORIES, COLUMNS, UNKNOWN
from core.scoring import score_segments
from core.validation import validate_csv
from ui.road import road_html

MAX_SHOWN = 200
state = st.session_state
state.setdefault("uploader_id", 0)


def read_upload(key):
    """Runs before the page is redrawn, so the sidebar unlocks at once."""
    state.pop("segments", None)
    state.pop("import_result", None)
    if state[key] is not None:
        result = validate_csv(state[key].getvalue())
        state["import_result"] = result
        if not result.errors:
            state["segments"] = result.data


def remove_file():
    state.pop("segments", None)
    state.pop("import_result", None)
    state["uploader_id"] += 1  # a new key empties the uploader


st.title("La sécurité de vos routes, tous les 100 mètres")
st.write("Importez les données de vos tronçons : Mini iRAP les note de 1 à 5 étoiles, "
         "propose des travaux et prépare le rapport.")

segments = state.get("segments")
result = state.get("import_result")
stars = None if segments is None else score_segments(segments)["etoiles"].tolist()
st.html(road_html(stars))

if segments is None:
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
    if result and result.errors:
        st.error(f"Fichier refusé : {len(result.errors)} erreur(s). "
                 "Corrigez le fichier puis importez-le de nouveau.")
        st.dataframe(pd.DataFrame(
            [{"Ligne": e.line, "Colonne": e.column, "Problème": e.message}
             for e in result.errors[:MAX_SHOWN]]), hide_index=True)
else:
    st.success(f"{len(segments)} tronçons chargés sur {segments['route'].nunique()} routes.")
    if result and result.ignored_columns:
        st.warning("Colonnes ignorées : " + ", ".join(result.ignored_columns))
    with st.container(horizontal=True):
        if st.button("Voir les résultats", type="primary"):
            st.switch_page("views/resultats.py")
        st.button("Changer de fichier", on_click=remove_file)
    with st.expander("Aperçu des données"):
        st.dataframe(segments, hide_index=True)

st.caption("Prototype étudiant, ce n’est pas une classification iRAP officielle. "
           "Les résultats sont à valider par un auditeur.")