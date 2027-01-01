import pandas as pd
import streamlit as st

import api_client as api
from state import date_label, open_import_by_id
from ui.report import download_buttons, show_report

ROLES = ["user", "admin"]
state = st.session_state


def done(message):
    """Shows the message after the rerun that reloads the list."""
    state["flash"] = message
    state["admin_version"] = state.get("admin_version", 0) + 1
    st.rerun()


st.title("Administration")
if "flash" in state:
    st.success(state.pop("flash"))

users = api.get("/admin/users")
st.dataframe(pd.DataFrame([{
    "Nom": u["full_name"], "E-mail": u["email"], "Rôle": u["role"],
    "Actif": u["is_active"], "Créé le": date_label(u["created_at"]),
} for u in users]), hide_index=True)

with st.expander("Créer un utilisateur"), st.form("create_user"):
    full_name = st.text_input("Nom complet")
    email = st.text_input("E-mail")
    password = st.text_input("Mot de passe (8 caractères minimum)", type="password")
    role = st.selectbox("Rôle", ROLES)
    if st.form_submit_button("Créer"):
        api.post("/admin/users", json={"full_name": full_name, "email": email.strip(),
                                       "password": password, "role": role})
        done("Utilisateur créé.")

st.divider()
by_id = {u["id"]: u for u in users}
ids = list(by_id)
previous = state.get("admin_selected")
# a new key after each change: the dropdown would otherwise lose a renamed user
user_id = st.selectbox("Utilisateur", ids, ids.index(previous) if previous in by_id else 0,
                       format_func=lambda i: f"{by_id[i]['full_name']} ({by_id[i]['email']})",
                       key=f"admin_user_{state.get('admin_version', 0)}")
state["admin_selected"] = user_id
user = by_id[user_id]
myself = user_id == state["user"]["id"]
# unlike tabs, only the chosen section calls the API
section = st.radio("Section", ["Compte", "Connexions", "Imports", "Rapports"],
                   horizontal=True, label_visibility="collapsed")

if section == "Compte":
    with st.form(f"edit_{user_id}"):
        new_name = st.text_input("Nom complet", user["full_name"], key=f"name_{user_id}")
        new_email = st.text_input("E-mail", user["email"], key=f"email_{user_id}")
        new_password = st.text_input("Nouveau mot de passe (vide : inchangé)",
                                     type="password", key=f"password_{user_id}")
        new_role = st.selectbox("Rôle", ROLES, ROLES.index(user["role"]),
                                disabled=myself, key=f"role_{user_id}")
        active = st.checkbox("Compte actif", user["is_active"],
                             disabled=myself, key=f"active_{user_id}")
        if st.form_submit_button("Enregistrer", type="primary"):
            changes = {"full_name": new_name, "email": new_email.strip(),
                       "role": new_role, "is_active": active}
            if new_password:
                changes["password"] = new_password
            api.patch(f"/admin/users/{user_id}", json=changes)
            done("Utilisateur modifié.")

    if not myself:
        sure = st.checkbox("Je confirme la suppression définitive de ce compte et de ses données",
                           key=f"sure_{user_id}")
        if st.button("Supprimer l’utilisateur", disabled=not sure):
            api.delete(f"/admin/users/{user_id}")
            done("Utilisateur supprimé.")

elif section == "Connexions":
    events = api.get(f"/admin/users/{user_id}/logins")
    if not events:
        st.info("Aucune connexion.")
    else:
        st.dataframe(pd.DataFrame([{
            "Date": date_label(e["created_at"]), "Adresse IP": e["ip"],
            "Résultat": "Réussie" if e["success"] else "Refusée", "Navigateur": e["user_agent"],
        } for e in events]), hide_index=True)

elif section == "Imports":
    imports = api.get(f"/admin/users/{user_id}/imports")
    if not imports:
        st.info("Aucun fichier importé.")
    else:
        names = {i["id"]: f"{i['filename']}, {date_label(i['created_at'])}" for i in imports}
        import_id = st.selectbox("Fichier", list(names), format_func=names.get)
        with st.container(horizontal=True):
            if st.button("Ouvrir les résultats"):
                open_import_by_id(import_id)
                st.switch_page("views/resultats.py")
            st.download_button("Télécharger le CSV",
                               api.request("GET", f"/imports/{import_id}/csv").content,
                               file_name="segments.csv", mime="text/csv")

elif section == "Rapports":
    reports = api.get(f"/admin/users/{user_id}/reports")
    if not reports:
        st.info("Aucun rapport.")
    else:
        names = {r["id"]: f"{r['imports']['filename']}, {date_label(r['created_at'])}, "
                          f"{'enregistré' if r['saved'] else 'non enregistré'}" for r in reports}
        report_id = st.selectbox("Rapport", list(names), format_func=names.get)
        show_report(api.get(f"/reports/{report_id}"))
        download_buttons(report_id)