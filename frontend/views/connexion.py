import streamlit as st

import api_client as api

_, middle, _ = st.columns([1, 2, 1])
with middle:
    st.title("Mini iRAP")
    login_tab, register_tab = st.tabs(["Se connecter", "Créer un compte"])

    with login_tab, st.form("login"):
        email = st.text_input("E-mail", key="login_email")
        password = st.text_input("Mot de passe", type="password", key="login_password")
        if st.form_submit_button("Se connecter", type="primary"):
            try:
                api.login(email.strip(), password)
            except api.ApiError as error:
                st.error(error.message)
            else:
                st.rerun()

    with register_tab, st.form("register"):
        full_name = st.text_input("Nom complet")
        new_email = st.text_input("E-mail")
        new_password = st.text_input("Mot de passe (8 caractères minimum)", type="password")
        confirmation = st.text_input("Confirmer le mot de passe", type="password")
        if st.form_submit_button("Créer le compte"):
            if new_password != confirmation:
                st.error("Les deux mots de passe sont différents.")
            else:
                try:
                    api.register(new_email.strip(), full_name, new_password)
                    api.login(new_email.strip(), new_password)
                except api.ApiError as error:
                    st.error(error.message)
                else:
                    st.rerun()