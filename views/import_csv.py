import pandas as pd
import streamlit as st

from core.schema import COLUMNS
from core.validation import validate_csv

MAX_SHOWN = 200

st.title("Import")
st.download_button("Télécharger un modèle vide", ",".join(COLUMNS) + "\n",
                   file_name="modele.csv", mime="text/csv")
uploaded = st.file_uploader("Fichier CSV des tronçons (2 Mo maximum)", type="csv")

if uploaded:
    result = validate_csv(uploaded.getvalue())
    if result.errors:
        st.session_state.pop("segments", None)
        st.error(f"Fichier refusé : {len(result.errors)} erreur(s). "
                 "Corrigez le fichier puis importez-le de nouveau.")
        st.dataframe(pd.DataFrame(
            [{"Ligne": e.line, "Colonne": e.column, "Problème": e.message}
             for e in result.errors[:MAX_SHOWN]]), hide_index=True)
    else:
        st.session_state["segments"] = result.data
        if result.ignored_columns:
            st.warning("Colonnes ignorées : " + ", ".join(result.ignored_columns))

segments = st.session_state.get("segments")
if segments is not None:
    st.success(f"{len(segments)} tronçons chargés sur {segments['route'].nunique()} routes.")
    st.dataframe(segments, hide_index=True)
