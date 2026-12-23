import streamlit as st

st.title("Résultats")
if "segments" not in st.session_state:
    st.info("Importez d’abord un fichier CSV.")
    st.page_link("views/import_csv.py", label="Aller à l’import")
else:
    st.info("Le calcul des étoiles et la carte arrivent à la prochaine étape.")
