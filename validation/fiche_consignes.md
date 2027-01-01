# Fiche de consignes pour le codage manuel

Règles générales
- On code ce qu'on voit sur la photo, sans consulter les réponses de Gemini.
- « Côté véhicule » = le côté droit de la route, dans le sens de la photo.
- `inconnu` : si on ne voit pas, ou si on hésite vraiment. Ne jamais laisser une case vide.

| Attribut | Règle |
|---|---|
| obstacle_distance | Côté véhicule, distance entre le bord de la chaussée et l'obstacle fixe le plus proche. Moins de 5 m : `moins_5m`. À 5 m ou plus : `5m_ou_plus`. Aucun obstacle : `aucun`. |
| obstacle_type | Type de cet obstacle : `arbre`, `poteau`, `fosse`, `ouvrage` (mur, pont, bâtiment, buse), `autre` (rocher, talus...). Si la distance est `aucun`, mettre `aucun` (obligatoire). Si la distance est `inconnu`, mettre `inconnu`. |
| glissiere | Côté véhicule. Pas de glissière : `absente`. Glissière avec extrémités protégées ou non visibles : `correcte`. Extrémité nue, coupée ou pointue visible : `extremite_dangereuse`. |
| accotement | Bande au-delà de la ligne de rive, côté véhicule. Goudronnée : `revetu`. Terre ou gravier praticable : `non_revetu`. Bordure, mur ou fossé juste au bord : `absent`. |
| separation | Terre-plein central ou barrière : `tpc_ou_barriere`. Ligne peinte seulement : `marquage`. Rien entre les deux sens : `aucune`. Rue à sens unique : `tpc_ou_barriere`. |
| marquage | Lignes nettes : `visible`. Lignes usées ou interrompues par l'usure : `efface`. Aucune trace de peinture : `absent`. |
| intersection | Carrefour visible à proximité (environ 50 m devant). `t` : 3 branches. `x` : 4 branches. `giratoire` : rond-point. Sinon `aucune`. Une entrée privée ne compte pas. |
| courbe | `oui` si la route tourne nettement devant, sinon `non`. |
| milieu | `urbain` : bâtiments rapprochés, commerces, rues. `rural` : champs, nature, habitations isolées. |
| trottoir | `present` : trottoir praticable d'au moins un côté. `encombre` : trottoir bloqué (voitures, étals, poteaux). `absent` : pas de trottoir. |
| passage_pieton | `oui` si un passage piéton est visible (même usé), sinon `non`. |
| pietons | `oui` si au moins une personne à pied est visible, sinon `non`. |
