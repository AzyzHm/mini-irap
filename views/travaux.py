import streamlit as st

from core.countermeasures import build_plan, summarize
from core.scoring import score_segments

st.title("Travaux proposés")

segments = st.session_state.get("segments")
if segments is None:
    st.info("Importez d’abord un fichier CSV.")
    st.page_link("views/import_csv.py", label="Aller à l’import")
    st.stop()

results = score_segments(segments)

only_bad = st.radio("Tronçons à traiter", ["1 et 2 étoiles", "Tous"], horizontal=True) != "Tous"
if only_bad:
    results = results[results["etoiles"] < 3]

plan = build_plan(results)
if plan.empty:
    st.success("Aucune contre-mesure à proposer pour cette sélection.")
    st.stop()

left, middle, right = st.columns(3)
left.metric("Tronçons concernés", plan["segment_id"].nunique())
middle.metric("Coût indicatif (TND)", f"{plan['cout'].sum():,.0f}".replace(",", " "))
right.metric("Mesures sans prix", int(plan["cout"].isna().sum()))

labels = {
    "segment_id": "Tronçon", "route": "Route", "pk_debut": "PK (m)", "etoiles": "Étoiles",
    "mesure": "Mesure", "unite": "Unité", "troncons": "Tronçons",
    "quantite": st.column_config.NumberColumn("Quantité", format="%.1f"),
    "cout": st.column_config.NumberColumn("Coût (TND)", format="%.0f"),
}

st.subheader("Résumé par mesure")
st.dataframe(summarize(plan), hide_index=True, column_config=labels)

st.subheader("Détail par tronçon")
st.dataframe(plan, hide_index=True, column_config=labels)

# a route name starting with = + - @ would run as a formula in a spreadsheet
export = plan.assign(route=plan["route"].astype(str).str.replace(r"^([=+\-@])", r"'\1", regex=True))
st.download_button("Télécharger le plan (CSV)", export.to_csv(index=False).encode("utf-8-sig"),
                   file_name="plan_travaux.csv", mime="text/csv")

st.caption("Prix du tableau 4 du rapport de Médenine. Quantités estimées, à valider par un auditeur.")