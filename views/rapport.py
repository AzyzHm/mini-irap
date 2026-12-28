import json
import logging


import streamlit as st

from core.countermeasures import build_plan
from core.export import build_blocks, to_docx, to_pdf
from core.report import build_facts, write_text
from core.scoring import score_segments

st.title("Rapport")

segments = st.session_state.get("segments")
if segments is None:
    st.info("Importez d’abord un fichier CSV.")
    st.page_link("views/accueil.py", label="Aller à l’accueil")
    st.stop()

results = score_segments(segments)
facts = build_facts(results, build_plan(results[results["etoiles"] < 3]))
# a text is only valid for the data it was written from
key = json.dumps(facts, ensure_ascii=False)

st.caption("Seuls les résultats résumés (dont les zones dangereuses) sont envoyés à Gemini.")
if st.button("Rédiger les commentaires avec Gemini", type="primary"):
    try:
        with st.spinner("Rédaction en cours…"):
            st.session_state["report_text"] = (key, write_text(facts))
    except RuntimeError as error:
        logging.exception("Report refused")
        st.error(str(error))
    except Exception as error:  # network, quota, invalid key or model
        logging.exception("Gemini call failed")
        st.error(f"Échec de l’appel à Gemini ({type(error).__name__}) : {error}")

saved_key, text = st.session_state.get("report_text", (None, None))
if saved_key != key:
    text = None

if text:
    for field, title in (("resume", "Résumé"), ("analyse", "Analyse"),
                         ("recommandations", "Recommandations")):
        st.subheader(title)
        # st.text: the model output is never read as Markdown or HTML
        st.text(text[field], width="stretch")
else:
    st.info("Sans commentaires, le rapport contient seulement les tableaux et la carte.")

blocks = build_blocks(facts, text, results)
left, right = st.columns(2)
left.download_button("Télécharger en PDF", to_pdf(blocks), file_name="rapport.pdf",
                     mime="application/pdf")
right.download_button(
    "Télécharger en Word", to_docx(blocks), file_name="rapport.docx",
    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")