import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from core.colors import COLORS
from state import require_import
from ui.map import build_map

st.title("Résultats")

results = require_import()

total, good = len(results), (results["etoiles"] >= 3).sum()
left, middle, right = st.columns(3)
left.metric("Tronçons", total)
middle.metric("3 étoiles ou plus", f"{100 * good / total:.0f} %")
right.metric("1 ou 2 étoiles", total - good)

st.subheader("Répartition des étoiles")
counts = results["etoiles"].value_counts().reindex(range(1, 6), fill_value=0)
st.bar_chart(pd.DataFrame({"Étoiles": counts.index, "Tronçons": counts.values}),
             x="Étoiles", y="Tronçons")

st.subheader("Carte")
routes = st.multiselect("Routes", sorted(results["route"].unique()), placeholder="Toutes les routes")
shown = results[results["route"].isin(routes)] if routes else results
# returned_objects=[]: moving the map does not rerun the page
st_folium(build_map(shown), use_container_width=True, height=500, returned_objects=[])
st.markdown(" &nbsp; ".join(
    f"<span style='color:{color}'>&#9632;</span> {stars}★ {text}"
    for stars, (color, text) in COLORS.items()), unsafe_allow_html=True)

st.subheader("Détail par tronçon")
st.dataframe(
    shown[["segment_id", "route", "pk_debut", "etoiles", "score", "vitesse", "plafonne",
           "completude", "problemes", "problemes_pietons"]].sort_values(["etoiles", "score"]),
    hide_index=True,
    column_config={
        "segment_id": "Tronçon", "route": "Route", "pk_debut": "PK (m)",
        "etoiles": "Étoiles", "score": "Score", "vitesse": "Vitesse (km/h)",
        "plafonne": "Plafonné", "completude": st.column_config.NumberColumn("Données", format="%d %%"),
        "problemes": "Problèmes", "problemes_pietons": "Piétons",
    },
)
if st.session_state["import"]["user_id"] != st.session_state["user"]["id"]:
    st.info("Ce fichier appartient à un autre utilisateur : "
            "ses rapports sont dans Administration.")
    st.stop()
st.caption("Estimation inspirée de la méthode iRAP, à valider par un auditeur.")