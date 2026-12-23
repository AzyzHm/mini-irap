import pandas as pd
import streamlit as st

from core.scoring import score_segments

st.title("Résultats")

segments = st.session_state.get("segments")
if segments is None:
    st.info("Importez d’abord un fichier CSV.")
    st.page_link("views/import_csv.py", label="Aller à l’import")
    st.stop()

results = score_segments(segments)

total, good = len(results), (results["etoiles"] >= 3).sum()
left, middle, right = st.columns(3)
left.metric("Tronçons", total)
middle.metric("3 étoiles ou plus", f"{100 * good / total:.0f} %")
right.metric("1 ou 2 étoiles", total - good)

st.subheader("Répartition des étoiles")
counts = results["etoiles"].value_counts().reindex(range(1, 6), fill_value=0)
st.bar_chart(pd.DataFrame({"Étoiles": counts.index, "Tronçons": counts.values}),
             x="Étoiles", y="Tronçons")

st.subheader("Détail par tronçon")
routes = st.multiselect("Routes", sorted(results["route"].unique()), placeholder="Toutes les routes")
shown = results[results["route"].isin(routes)] if routes else results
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
st.caption("Estimation inspirée de la méthode iRAP, à valider par un auditeur.")