import streamlit as st

st.title("Mini iRAP")
st.write("Notez la sécurité d’une route, tronçon par tronçon de 100 m, à partir d’un fichier CSV.")
st.info("Prototype étudiant. Ce n’est pas une classification iRAP officielle : "
        "les résultats sont à valider par un auditeur.")
st.page_link("views/import_csv.py", label="Importer un fichier CSV")
