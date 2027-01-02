"""CSV schema, version 1. Shared by the CSV part and the future video part."""
OUI_NON = ("oui", "non")

CATEGORIES = {
    "obstacle_distance": ("moins_5m", "5m_ou_plus", "aucun"),
    "obstacle_type": ("arbre", "poteau", "fosse", "ouvrage", "autre", "aucun"),
    "glissiere": ("absente", "correcte", "extremite_dangereuse"),
    "accotement": ("revetu", "non_revetu", "absent"),
    "separation": ("tpc_ou_barriere", "marquage", "aucune"),
    "marquage": ("visible", "efface", "absent"),
    "intersection": ("aucune", "t", "x", "giratoire"),
    "courbe": OUI_NON,
    "milieu": ("urbain", "rural"),
    "trottoir": ("present", "encombre", "absent"),
    "passage_pieton": OUI_NON,
    "pietons": OUI_NON,
}
UNKNOWN = "inconnu"

# column: (minimum, maximum)
NUMBERS = {
    "segment_id": (1, None),
    "pk_debut": (0, None),
    "lat1": (-90, 90),
    "lon1": (-180, 180),
    "lat2": (-90, 90),
    "lon2": (-180, 180),
    "limite": (1, 130),
    "v85": (1, 250),
}
OPTIONAL = {"v85"}

COLUMNS = ("segment_id route pk_debut lat1 lon1 lat2 lon2 obstacle_distance obstacle_type "
           "glissiere accotement separation marquage intersection courbe milieu trottoir "
           "passage_pieton pietons limite v85").split()

# Gemini comment fields and their titles, on screen and in the exported files
REPORT_SECTIONS = {"resume": "Résumé", "analyse": "Analyse", "recommandations": "Recommandations"}