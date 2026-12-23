# Mini iRAP

A web app that helps inspect road safety. You give it road data and it returns a star rating for every 100 m, a coloured map, the problems found, suggested fixes and a report.

It is inspired by the 2022 iRAP inspection of the RN1, RN19 and RL941 in Médenine (ONSR).

> This is a student prototype, **not** an official iRAP rating. Results must be checked by a qualified auditor.

## Why
In the Médenine study, an accredited auditor coded nearly 50 road attributes every 100 m, over about 60 km. We want a lighter tool that does part of this work with fewer attributes.

## The two parts
| Part | Input | Status |
|---|---|---|
| A. CSV | A file with one row per 100 m segment | **Current focus** |
| B. Video | A road video and its GPS track | Later |

Part B will produce the same table as the CSV, so scoring, map and report are built only once.

```
CSV  ──> checks ──────────────────┐
                                  ├─> segments ─> stars ─> map ─> report
Video + GPS ─> AI ─> validation ──┘
```

## Planned tools
Python, Streamlit (interface), Folium with OpenStreetMap (maps), and a Gemini Flash model to write the report text. The code computes every number, the AI only comments on them.

## CSV schema (version 1)
| Column | Meaning | Allowed values |
|---|---|---|
| `segment_id` | Unique row number | integer |
| `route` | Road name | text |
| `pk_debut` | Start, in metres from the start of the road | number |
| `lat1`, `lon1` | Start coordinates | decimal degrees |
| `lat2`, `lon2` | End coordinates | decimal degrees |
| `obstacle_distance` | Closest roadside obstacle | `moins_5m`, `5m_ou_plus`, `aucun` |
| `obstacle_type` | Kind of obstacle | `arbre`, `poteau`, `fosse`, `ouvrage`, `autre`, `aucun` |
| `glissiere` | Guardrail | `absente`, `correcte`, `extremite_dangereuse` |
| `accotement` | Shoulder | `revetu`, `non_revetu`, `absent` |
| `separation` | Between the two directions | `tpc_ou_barriere`, `marquage`, `aucune` |
| `marquage` | Road markings | `visible`, `efface`, `absent` |
| `intersection` | Junction type | `aucune`, `t`, `x`, `giratoire` |
| `courbe` | Curve | `oui`, `non` |
| `milieu` | Area | `urbain`, `rural` |
| `trottoir` | Sidewalk | `present`, `encombre`, `absent` |
| `passage_pieton` | Pedestrian crossing | `oui`, `non` |
| `pietons` | Pedestrians present | `oui`, `non` |
| `limite` | Speed limit (km/h) | number |
| `v85` | Speed that 85 % of vehicles stay under (km/h) | number or empty |

### Rules
- Each column holds the **worst case** within the 100 m.
- Unknown attributes are written `inconnu`.
- Only `v85` may be left empty. The speed used is the higher of `limite` and `v85`.
- If `obstacle_distance` is `aucun`, `obstacle_type` must be `aucun`.
- Use a point for decimals. Separator: `,` or `;`.

### Example (made-up data)
```csv
segment_id,route,pk_debut,lat1,lon1,lat2,lon2,obstacle_distance,obstacle_type,glissiere,accotement,separation,marquage,intersection,courbe,milieu,trottoir,passage_pieton,pietons,limite,v85
1,RN19,0,33.35000,10.50000,33.34910,10.50000,moins_5m,poteau,absente,revetu,aucune,absent,t,non,urbain,encombre,non,oui,50,
2,RN19,100,33.34910,10.50000,33.34820,10.50000,moins_5m,arbre,absente,non_revetu,marquage,efface,aucune,oui,rural,absent,non,non,90,96
```

## Still to decide
- Scoring rules: penalty points and star thresholds (idea: start at 100 and remove points per problem).
- Countermeasure list and costs (from Table 4 of the report).
- Separate left and right sides for obstacles, guardrails and shoulders?
- Add an optional traffic column (`tmja`)?