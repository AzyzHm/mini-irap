"""Crée le tableau de codage à partir de core/schema.py.

Lancer depuis la racine du projet : python -m validation.creer_tableau
(il faut openpyxl : pip install openpyxl)
"""
import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.worksheet.datavalidation import DataValidation

from core.schema import CATEGORIES, UNKNOWN

DOSSIER = Path(__file__).parent
COLONNES = ["photo", "codeur", *CATEGORIES]
LIGNES = 30


def main():
    xlsx = DOSSIER / "tableau_codage.xlsx"
    modele_csv = DOSSIER / "tableau_codage.csv"
    # ne jamais écraser un tableau déjà rempli
    if xlsx.exists() or modele_csv.exists():
        raise SystemExit("Le tableau existe déjà : supprimez-le d'abord s'il est vide.")

    classeur = Workbook()
    feuille = classeur.active
    feuille.title = "codage"
    feuille.append(COLONNES)
    feuille.freeze_panes = "C2"
    for ligne in feuille.iter_rows(min_row=1, max_row=LIGNES + 1, max_col=len(COLONNES)):
        for cellule in ligne:
            cellule.font = Font(name="Arial", bold=cellule.row == 1)

    for numero, nom in enumerate(COLONNES, start=1):
        lettre = feuille.cell(1, numero).column_letter
        feuille.column_dimensions[lettre].width = max(len(nom), 22 if nom in ("photo", "glissiere") else 16) + 2
        if nom not in CATEGORIES:
            continue
        valeurs = ",".join((*CATEGORIES[nom], UNKNOWN))
        liste = DataValidation(type="list", formula1=f'"{valeurs}"', allow_blank=True)
        liste.showErrorMessage = True
        liste.error = f"Valeurs autorisées : {valeurs}"
        feuille.add_data_validation(liste)
        liste.add(f"{lettre}2:{lettre}{LIGNES + 1}")

    aide = classeur.create_sheet("mode_emploi")
    aide.append(["Remplir uniquement la feuille « codage » : une ligne par photo."])
    aide.append(["photo = nom du fichier, codeur = votre nom, le reste = listes déroulantes."])
    aide.append(["Exemple :"])
    aide.append(COLONNES)
    aide.append(["exemple.jpg", "P6", "moins_5m", "arbre", "absente", "non_revetu", "marquage",
                 "efface", "aucune", "non", "rural", "absent", "non", "non"])
    for ligne in aide.iter_rows():
        for cellule in ligne:
            cellule.font = Font(name="Arial")
    aide.column_dimensions["A"].width = 18

    classeur.save(xlsx)
    with open(modele_csv, "w", newline="", encoding="utf-8") as fichier:
        csv.writer(fichier).writerow(COLONNES)
    print("Créé :", xlsx.name, "et", modele_csv.name)


if __name__ == "__main__":
    main()