import streamlit as st

st.set_page_config(page_title="Mini iRAP", page_icon="🛣️", layout="wide")

st.navigation([
    st.Page("views/accueil.py", title="Accueil", default=True),
    st.Page("views/import_csv.py", title="Import"),
    st.Page("views/resultats.py", title="Résultats"),
    st.Page("views/travaux.py", title="Travaux"),
    st.Page("views/rapport.py", title="Rapport"),
]).run()
