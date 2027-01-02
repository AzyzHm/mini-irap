import io

import pytest

from core.compare import compare, read_table
from core.schema import CATEGORIES

# a road without any problem
BASE = {"obstacle_distance": "aucun", "obstacle_type": "aucun", "glissiere": "absente",
        "accotement": "revetu", "separation": "tpc_ou_barriere", "marquage": "visible",
        "intersection": "aucune", "courbe": "non", "milieu": "rural", "trottoir": "absent",
        "passage_pieton": "non", "pietons": "non"}


def table(*changes):
    lines = [",".join(("photo", *CATEGORIES))]
    for number, change in enumerate(changes, start=1):
        row = {**BASE, **change}
        lines.append(",".join((f"{number}.jpg", *(row[c] for c in CATEGORIES))))
    return read_table(io.BytesIO("\n".join(lines).encode()))


def attribute(result, name):
    return result["attributs"].set_index("attribut").loc[name]


def test_three_of_four_identical_gives_75_percent():
    result = compare(table({}, {}, {}, {}), table({}, {}, {}, {"marquage": "absent"}))
    assert attribute(result, "marquage")["pourcentage"] == 75
    assert len(result["desaccords"]) == 1


def test_unknown_is_counted_apart():
    result = compare(table({}, {}), table({}, {"marquage": "inconnu"}))
    line = attribute(result, "marquage")
    assert (line["compares"], line["inconnus_gemini"], line["pourcentage"]) == (1, 1, 100)


def test_stars():
    bad = {"obstacle_distance": "moins_5m", "obstacle_type": "arbre",
           "separation": "aucune", "accotement": "absent"}
    result = compare(table({}, {}), table({}, bad))
    assert result["etoiles_identiques"] == 50


def test_missing_photo_is_refused():
    with pytest.raises(ValueError):
        compare(table({}, {}), table({}))


def test_photo_extension_is_ignored():
    with_extension = table({})
    without = read_table(io.BytesIO(
        with_extension.reset_index().replace("1.jpg", "1").to_csv(index=False).encode()))
    assert list(with_extension.index) == list(without.index) == ["1"]