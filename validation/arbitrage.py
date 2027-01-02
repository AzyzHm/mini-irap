"""Compare les codages et construit reference.csv.

Depuis la racine du projet : python -m validation.arbitrage
1er lancement : crée arbitrage.xlsx (les désaccords à trancher).
2e lancement, une fois la colonne « decision » remplie : crée reference.csv.
"""
import csv
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

from core.schema import CATEGORIES, UNKNOWN

DOSSIER = Path(__file__).parent


def lire(nom):
    texte = (DOSSIER / nom).read_text(encoding="utf-8-sig")
    separateur = ";" if ";" in texte.splitlines()[0] else ","
    return [l for l in csv.DictReader(texte.splitlines(), delimiter=separateur) if l["photo"]]


def main():
    codes = {}
    for codeur in ("P6", "P2", "P3"):
        for ligne in lire(f"codage_{codeur}.csv"):
            for attribut, valeurs in CATEGORIES.items():
                if ligne[attribut] not in (*valeurs, UNKNOWN):
                    raise SystemExit(f"{codeur} {ligne['photo']} : {attribut} = '{ligne[attribut]}' invalide")
            codes[ligne["photo"], codeur] = ligne

    repartition = lire("repartition.csv")
    reference, desaccords = [], []
    for r in repartition:
        photo, a, b = r["photo"], r["codeur_1"], r["codeur_2"]
        ligne = {"photo": photo}
        for attribut in CATEGORIES:
            va, vb = codes[photo, a][attribut], codes[photo, b][attribut]
            ligne[attribut] = va if va == vb else None
            if va != vb:
                desaccords.append([photo, attribut, a, va, b, vb, r["arbitre"]])
        reference.append(ligne)

    feuille_arbitrage = DOSSIER / "arbitrage.xlsx"
    if not feuille_arbitrage.exists():
        classeur = Workbook()
        f = classeur.active
        f.append(["photo", "attribut", "codeur_1", "valeur_1", "codeur_2", "valeur_2", "arbitre", "decision"])
        listes = {}
        for numero, d in enumerate(desaccords, start=2):
            f.append(d)
            attribut = d[1]
            if attribut not in listes:
                choix = ",".join((*CATEGORIES[attribut], UNKNOWN))
                listes[attribut] = DataValidation(type="list", formula1=f'"{choix}"', allow_blank=True)
                listes[attribut].showErrorMessage = True
                f.add_data_validation(listes[attribut])
            listes[attribut].add(f"H{numero}")
        for lettre, largeur in zip("ABCDEFGH", (26, 20, 10, 20, 10, 20, 10, 22)):
            f.column_dimensions[lettre].width = largeur
        f.freeze_panes = "A2"
        f.auto_filter.ref = f.dimensions
        classeur.save(feuille_arbitrage)
        total = len(repartition) * len(CATEGORIES)
        print(f"{len(desaccords)} désaccords sur {total} valeurs")
        for attribut in CATEGORIES:
            n = sum(d[1] == attribut for d in desaccords)
            print(f"  {attribut} : {len(repartition) - n}/{len(repartition)} identiques")
        return

    decisions = {(l[0], l[1]): l[7] for l in load_workbook(feuille_arbitrage).active.iter_rows(min_row=2, values_only=True)}
    for ligne in reference:
        for attribut in CATEGORIES:
            if ligne[attribut] is None:
                ligne[attribut] = decisions.get((ligne["photo"], attribut))
                if not ligne[attribut]:
                    raise SystemExit(f"Décision manquante : {ligne['photo']} / {attribut}")
        if (ligne["obstacle_distance"] == "aucun") != (ligne["obstacle_type"] == "aucun"):
            raise SystemExit(f"{ligne['photo']} : obstacle_distance et obstacle_type incohérents")
    with open(DOSSIER / "reference.csv", "w", newline="", encoding="utf-8") as sortie:
        ecrivain = csv.DictWriter(sortie, fieldnames=["photo", *CATEGORIES])
        ecrivain.writeheader()
        ecrivain.writerows(reference)
    print("reference.csv créé")


if __name__ == "__main__":
    main()