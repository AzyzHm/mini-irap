import streamlit as st

st.set_page_config(page_title="Mini iRAP", page_icon="🛣️", layout="wide")

home = st.Page("views/accueil.py", title="Accueil", default=True)
data_pages = [
    st.Page("views/resultats.py", title="Résultats"),
    st.Page("views/travaux.py", title="Travaux"),
    st.Page("views/rapport.py", title="Rapport"),
]
# the built-in menu cannot grey out a page, so the links are drawn by hand
page = st.navigation([home, *data_pages], position="hidden")

loaded = "segments" in st.session_state
with st.sidebar:
    st.page_link(home, label="Accueil")
    for data_page in data_pages:
        st.page_link(data_page, label=data_page.title, disabled=not loaded)
    if not loaded:
        st.caption("Importez un fichier CSV pour ouvrir les autres pages.")

page.run()