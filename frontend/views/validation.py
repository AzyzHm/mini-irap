from pathlib import Path

import streamlit as st

from core.compare import SPEED, compare, read_table

FOLDER = Path(__file__).resolve().parents[2] / "validation"

st.title("Concordance avec Gemini")

try:
    result = compare(read_table(FOLDER / "reference.csv"), read_table(FOLDER / "reponses_gemini.csv"))
except (OSError, ValueError) as error:
    st.error(str(error))
    st.stop()

attributes = result["attributs"]
values = 100 * attributes["identiques"].sum() / attributes["compares"].sum()
first, second, third = st.columns(3)
first.metric("Étoiles identiques", f"{result['etoiles_identiques']} %")
second.metric("À une étoile près", f"{result['etoiles_a_une_pres']} %")
third.metric("Valeurs identiques", f"{values:.1f} %")
st.caption(f"{result['photos']} photos, vitesse limite supposée : {SPEED} km/h.")

st.subheader("Par attribut")
st.dataframe(attributes, hide_index=True)

st.subheader("Désaccords")
st.dataframe(result["desaccords"], hide_index=True)