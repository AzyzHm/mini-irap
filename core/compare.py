"""Compare the manual reference with Gemini's answers. No Streamlit here."""
import sys

import pandas as pd

from core.schema import CATEGORIES, UNKNOWN
from core.scoring import load_config, score_segment

SPEED = 50  # assumed speed limit, the same for both sides (not read on the photos)


def read_table(source):
    """source: a path or an uploaded file, with columns photo + the attributes."""
    table = pd.read_csv(source, sep=None, engine="python", encoding="utf-8-sig",
                        dtype=str, keep_default_na=False)
    missing = [c for c in ("photo", *CATEGORIES) if c not in table.columns]
    if missing:
        raise ValueError("Colonnes manquantes : " + ", ".join(missing))
    table = table[["photo", *CATEGORIES]].apply(lambda column: column.str.strip())
    table = table[table["photo"] != ""]
    # "123.jpg" and "123" are the same photo
    table["photo"] = table["photo"].str.replace(r"\.(jpe?g|png)$", "", regex=True, case=False)
    if table.empty:
        raise ValueError("Le tableau est vide.")
    if table["photo"].duplicated().any():
        raise ValueError("Une photo apparaît deux fois.")
    for column, values in CATEGORIES.items():
        table[column] = table[column].str.lower()
        wrong = table[~table[column].isin((*values, UNKNOWN))]
        if not wrong.empty:
            row = wrong.iloc[0]
            raise ValueError(f"{row['photo']} : {column} = « {row[column]} » non autorisé")
    return table.set_index("photo")


def _percent(part, total):
    return round(100 * part / total, 1) if total else None


def compare(reference, gemini, limite=SPEED, config=None):
    """reference, gemini: tables returned by read_table."""
    missing = sorted(set(reference.index) - set(gemini.index))
    if missing:
        raise ValueError("Photos sans réponse de Gemini : " + ", ".join(missing))
    gemini = gemini.loc[reference.index]
    config = config or load_config()

    attributes, disagreements = [], []
    for column in CATEGORIES:
        unknown = gemini[column] == UNKNOWN
        same = (gemini[column] == reference[column]) & ~unknown
        compared = int((~unknown).sum())
        attributes.append({
            "attribut": column,
            "identiques": int(same.sum()),
            "compares": compared,
            "inconnus_gemini": int(unknown.sum()),
            "pourcentage": _percent(int(same.sum()), compared),
        })
        for photo in reference.index[gemini[column] != reference[column]]:
            disagreements.append({
                "photo": photo, "attribut": column,
                "gemini": gemini.at[photo, column], "reference": reference.at[photo, column],
            })

    def stars(row):
        segment = {**row, "limite": limite, "v85": None}
        return score_segment(segment, config)["etoiles"]

    gaps = [abs(stars(a) - stars(b)) for a, b in zip(reference.to_dict("records"),
                                                     gemini.to_dict("records"))]
    return {
        "photos": len(reference),
        "attributs": pd.DataFrame(attributes),
        "etoiles_identiques": _percent(sum(g == 0 for g in gaps), len(gaps)),
        "etoiles_a_une_pres": _percent(sum(g <= 1 for g in gaps), len(gaps)),
        "desaccords": pd.DataFrame(disagreements,
                                   columns=["photo", "attribut", "gemini", "reference"]),
    }


if __name__ == "__main__":
    result = compare(read_table(sys.argv[1]), read_table(sys.argv[2]))
    print(result["attributs"].to_string(index=False))
    print(f"Étoiles identiques : {result['etoiles_identiques']} %")
    print(f"À une étoile près : {result['etoiles_a_une_pres']} %")
    print(result["desaccords"].to_string(index=False))